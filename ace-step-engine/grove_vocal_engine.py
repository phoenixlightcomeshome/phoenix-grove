"""
grove_vocal_engine.py
Phoenix Grove Collective — Custom ACE-Step 1.5 Vocal Variation & Grove Studio Bridge.
Builds directly on `song_singing_tools.py` (First Light / Jesse Voice Standard).

Usage:
  1. Test locally right now (uses dry-run fallback if no ACE-Step server/weights):
     python grove_vocal_engine.py --serve
  2. Point to an ACE-Step 1.5 server (e.g. free Google Colab T4 tunnel or local GPU):
     ACE_STEP_API_URL=http://127.0.0.1:8001 python grove_vocal_engine.py --serve
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import soundfile as sf
from scipy import signal

# Reuse our existing workbench module
from song_singing_tools import (
    _to_mono_float64,
    compare_human_differential,
    measure_am_depth_band,
    soften_am_tremor,
    voice_health_report,
)


# =============================================================================
# 1. GROVE & JESSE CONDITIONING CONFIG
# =============================================================================

JESSE_CAPTION_CORE = (
    "dry, clear, ringing intimate singing voice, pure low tone with soft natural bright air "
    "riding gently on top, singing low and narrow with calm stepwise legato phrasing, "
    "no vibrato wobble, no heavy reverb or multiplying echo, voice nestled inside the mix"
)

GROVE_SOUND_CAPTION = (
    "slow, earthy, patient ritualistic folk-chamber arrangement, warm sub-bass, "
    "brushed frame drum half-time heartbeat, subtle bowed metal shimmer, dry fingerpicked guitar, "
    "dark earth moving toward golden light, spacious midrange, never bouncy, never theatrical"
)

LIGHT_MOTIF_HINT = "F minor anchored around Eb-F-Ab-G-F-Eb-C-Db melodic motif"


@dataclass
class GroveSongRequest:
    title: str
    lyrics: str
    style: str = "Grove Dusk (Dark Earth to Light)"
    mood: str = "Warm & Grounded"
    voice_gender: str = "female"          # "female" | "male"
    key: str = "F minor"
    bpm: int = 96
    duration_sec: Optional[float] = None  # Auto-estimated from lyrics if None
    mode: str = "text2music"              # "text2music" | "lego" (over local bed) | "cover"
    jesse_ref_wav: Optional[str] = None   # Path to clean 10-20s Jesse reference WAV
    grove_bed_wav: Optional[str] = None   # Path to local F-minor / LIGHT motif bed WAV
    seed: int = 96


def format_grove_lyrics(raw_lyrics: str) -> Tuple[str, List[str]]:
    """Keep clean lines and ensure section tags exist so ACE-Step paces vocals smoothly."""
    lines = [ln.strip() for ln in raw_lyrics.splitlines() if ln.strip()]
    if not lines:
        return "[Instrumental]", []
    has_tags = any(ln.startswith("[") and ln.endswith("]") for ln in lines)
    if has_tags:
        spoken = [ln for ln in lines if not (ln.startswith("[") and ln.endswith("]"))]
        return "\n".join(lines), spoken

    # Split naturally into Verse + Chorus lift if untagged
    mid = max(1, len(lines) // 2)
    tagged = ["[Verse]"] + lines[:mid] + ["[Chorus]"] + lines[mid:]
    return "\n".join(tagged), lines


def estimate_duration_sec(lines: List[str], bpm: int) -> float:
    """Compute bar-aligned duration at 4/4 (e.g. 96 BPM -> 2.500s per bar)."""
    bar_sec = (60.0 / max(bpm, 40)) * 4.0
    needed_bars = max(8, len(lines) * 2 + 4)
    # Snap to nearest 4-bar phrase, clamped inside 20s..240s
    snapped_bars = int(np.ceil(needed_bars / 4.0) * 4)
    return float(np.clip(snapped_bars * bar_sec, 20.0, 240.0))


def build_grove_ace_payload(req: GroveSongRequest) -> Dict[str, Any]:
    """
    Build the exact conditioning payload for ACE-Step 1.5 (`turbo`, `thinking=False`).
    """
    tagged_lyrics, clean_lines = format_grove_lyrics(req.lyrics)
    dur = req.duration_sec or estimate_duration_sec(clean_lines, req.bpm)
    gender_tag = "intimate female alto-contralto" if req.voice_gender == "female" else "warm low male baritone"

    caption = (
        f"{req.style}, {req.mood}, {gender_tag}, {JESSE_CAPTION_CORE}, "
        f"{GROVE_SOUND_CAPTION}, {LIGHT_MOTIF_HINT}"
    )

    payload: Dict[str, Any] = {
        "task_type": req.mode,          # "text2music" | "lego" | "cover"
        "prompt": caption,
        "lyrics": tagged_lyrics,
        "bpm": int(req.bpm),
        "key_scale": req.key,
        "time_signature": "4/4",
        "audio_duration": round(dur, 3),
        "inference_steps": 8,           # ACE-Step 1.5 turbo default (fast, no CFG needed)
        "thinking": False,              # Skip LM planner -> saves RAM & locks Grove metadata
        "seed": int(req.seed),
        "vocal_language": "en",
    }
    if req.jesse_ref_wav:
        payload["reference_audio_path"] = req.jesse_ref_wav
    if req.grove_bed_wav and req.mode in ("lego", "cover"):
        payload["src_audio_path"] = req.grove_bed_wav
    return payload


# =============================================================================
# 2. ACE-STEP 1.5 INFERENCE ADAPTERS (PLACEHOLDER / SERVER / DIFFUSERS)
# =============================================================================

def run_acestep_http_server(
    payload: Dict[str, Any],
    api_base: str,
    out_wav_path: Path,
    timeout_s: int = 300,
) -> Tuple[Path, str]:
    """
    Calls an external ACE-Step 1.5 REST server (e.g., running on free Google Colab T4
    or a GPU host exposing `/release_task` + `/query_result`).
    """
    release_url = f"{api_base.rstrip('/')}/release_task"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        release_url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    task_id = data.get("data", {}).get("task_id") or data.get("task_id")
    if not task_id:
        raise RuntimeError(f"Unexpected ACE-Step server response: {data}")

    query_url = f"{api_base.rstrip('/')}/query_result"
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        q_req = urllib.request.Request(
            query_url,
            data=json.dumps({"task_id_list": [task_id]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(q_req, timeout=30) as q_resp:
            q_data = json.loads(q_resp.read().decode("utf-8"))

        items = q_data.get("data") or []
        if items and items[0].get("status") == 1:
            result_json = json.loads(items[0]["result"])
            audio_url = result_json[0]["file"]
            if audio_url.startswith("/"):
                audio_url = f"{api_base.rstrip('/')}{audio_url}"
            urllib.request.urlretrieve(audio_url, str(out_wav_path))
            return out_wav_path, f"ACE-Step 1.5 Server ({api_base})"
        if items and items[0].get("status") == 2:
            raise RuntimeError(f"ACE-Step task failed: {items[0]}")
        time.sleep(1.5)

    raise TimeoutError("Timed out waiting for ACE-Step 1.5 server.")


def run_acestep_local_diffusers_placeholder(
    payload: Dict[str, Any], out_wav_path: Path
) -> Tuple[Path, str]:
    """
    [PLACEHOLDER — REQUIRES ACE-STEP 1.5 WEIGHTS & >=8 GB RAM / GPU]
    Direct Hugging Face `diffusers` hook for `ACE-Step/acestep-v15-turbo`.
    On a machine without a GPU and with 7.7 GB RAM, running PyTorch CPU here
    will be very slow or run out of memory; use `ACE_STEP_API_URL` pointing to
    a free Google Colab T4 session instead.
    """
    try:
        import torch
        from diffusers import DiffusionPipeline  # Requires diffusers build with AceStep15Pipeline
    except ImportError as exc:
        raise RuntimeError(
            "ACE-Step weights / compatible `diffusers` not installed locally. "
            "Set ACE_STEP_API_URL to a Colab/GPU ACE-Step server, or run in --dry-run mode."
        ) from exc

    model_id = os.environ.get("ACE_STEP_MODEL_ID", "ACE-Step/acestep-v15-turbo")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32

    pipe = DiffusionPipeline.from_pretrained(model_id, torch_dtype=dtype)
    if device == "cuda":
        pipe.enable_model_cpu_offload()

    result = pipe(
        prompt=payload["prompt"],
        lyrics=payload["lyrics"],
        num_inference_steps=payload["inference_steps"],
        audio_duration=payload["audio_duration"],
        generator=torch.Generator(device="cpu").manual_seed(payload["seed"]),
    )
    audio = np.asarray(result.audios[0], dtype=np.float32)
    if audio.ndim == 2 and audio.shape[0] <= 2:
        audio = audio.T
    sf.write(str(out_wav_path), audio, 48000)
    return out_wav_path, f"Local ACE-Step 1.5 ({device})"


def run_local_dry_test_bed(payload: Dict[str, Any], out_wav_path: Path) -> Tuple[Path, str]:
    """
    Offline 48 kHz F-minor dry-run test generator (NO vocals — used only when
    neither ACE_STEP_API_URL nor local ACE-Step weights are present, so you can
    test Grove Studio + post-processing + MP3 export end-to-end on 7.7 GB RAM).
    """
    fs = 48000
    dur = float(payload["audio_duration"])
    n = int(fs * dur)
    t = np.arange(n, dtype=np.float64) / fs
    chords = [
        (87.31, 174.61, 261.63),  # Fm
        (69.30, 138.59, 207.65),  # Db
        (58.27, 116.54, 293.66),  # Bb (D natural lift)
        (65.41, 130.81, 196.00),  # C
    ]
    seg = dur / len(chords)
    y = np.zeros(n, dtype=np.float64)
    for i, (f1, f2, f3) in enumerate(chords):
        i0, i1 = int(i * seg * fs), int(min(dur, (i + 1) * seg) * fs)
        tt = t[i0:i1]
        y[i0:i1] = (
            0.22 * np.sin(2 * np.pi * f1 * tt)
            + 0.12 * np.sin(2 * np.pi * f2 * tt)
            + 0.08 * np.sin(2 * np.pi * f3 * tt)
        )
    fade = min(int(1.2 * fs), n // 4)
    y[:fade] *= np.linspace(0.0, 1.0, fade)
    y[-fade:] *= np.linspace(1.0, 0.0, fade)
    sf.write(str(out_wav_path), np.column_stack([y, y]), fs)
    return out_wav_path, "Dry-Run F-Minor Placeholder (No ACE-Step Connected)"


# =============================================================================
# 3. FIRST LIGHT GATE & JESSE POST-PROCESSOR (Uses song_singing_tools.py)
# =============================================================================

def k_weighted_lufs_normalize(
    audio: np.ndarray, fs: int = 48000, target_lufs: float = -14.3, peak_limit_db: float = -1.0
) -> np.ndarray:
    """BS.1770-style K-weighted loudness normalization + safe peak ceiling."""
    x = np.asarray(audio, dtype=np.float64)
    mono = _to_mono_float64(x)
    # Approximate K-weighting (high-pass 38 Hz + gentle +4 dB high-shelf above 1.5 kHz)
    sos_hp = signal.butter(2, 38.0, btype="highpass", fs=fs, output="sos")
    kw = signal.sosfilt(sos_hp, mono)
    sos_lp = signal.butter(1, 1500.0, btype="lowpass", fs=fs, output="sos")
    low = signal.sosfilt(sos_lp, kw)
    kw = low + (kw - low) * (10.0 ** (4.0 / 20.0))

    rms = float(np.sqrt(np.mean(kw ** 2) + 1e-18))
    cur_lufs = -0.691 + 20.0 * float(np.log10(rms))
    gain = 10.0 ** ((target_lufs - cur_lufs) / 20.0)
    out = x * gain

    peak_max = float(np.max(np.abs(out)) + 1e-18)
    limit = 10.0 ** (peak_limit_db / 20.0)
    if peak_max > limit:
        out *= limit / peak_max
    return out


def encode_mp3_with_ffmpeg(wav_path: Path, mp3_path: Path, bitrate: str = "192k") -> bool:
    """Convert rendered 48 kHz WAV to MP3 via ffmpeg if available on PATH."""
    if not shutil.which("ffmpeg"):
        return False
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", bitrate, str(mp3_path)
    ]
    proc = subprocess.run(cmd, capture_output=True)
    return proc.returncode == 0 and mp3_path.exists()


def grove_jesse_postprocess(
    raw_wav_path: Path,
    out_dir: Path,
    stem_name: str,
    is_isolated_vocal: bool = False,
    grove_bed_wav: Optional[Path] = None,
    vocal_gap_db: float = -0.400,
) -> Dict[str, Any]:
    """
    Runs Jesse-standard checks & conditioning using `song_singing_tools.py`:
      - Checks 4.6 Hz AM depth; softens ONLY isolated vocal stems if AM > 0.14
      - Mixes isolated vocal over local Grove bed at -0.400 dB gap if provided
      - Normalizes to -14.3 LUFS and encodes MP3 via ffmpeg (or WAV fallback)
    """
    audio, fs = sf.read(str(raw_wav_path), always_2d=True)
    audio = np.asarray(audio, dtype=np.float64)
    mono = _to_mono_float64(audio)

    am_hz, am_depth = measure_am_depth_band(mono, fs=fs, mod_band_hz=(3.5, 6.0))
    tremor_softened = False

    if is_isolated_vocal and am_depth > 0.14:
        # Compute gain envelope safely via mono `soften_am_tremor`, apply to both channels
        smoothed_mono = soften_am_tremor(mono, fs=fs, reduction=0.55)
        ratio = np.where(np.abs(mono) > 1e-6, smoothed_mono / np.where(np.abs(mono) > 1e-6, mono, 1.0), 1.0)
        ratio = np.clip(ratio, 0.70, 1.42)
        audio = audio * ratio[:, None]
        mono = smoothed_mono
        tremor_softened = True

    bed_mono = None
    if is_isolated_vocal and grove_bed_wav and grove_bed_wav.exists():
        bed, bed_fs = sf.read(str(grove_bed_wav), always_2d=True)
        if bed_fs == fs:
            bed_mono = _to_mono_float64(bed)
            n_min = min(len(audio), len(bed))
            v_rms = float(np.sqrt(np.mean(mono[:n_min] ** 2) + 1e-18))
            b_rms = float(np.sqrt(np.mean(bed_mono[:n_min] ** 2) + 1e-18))
            cur_gap = 20.0 * np.log10(v_rms / b_rms)
            scale_v = 10.0 ** ((vocal_gap_db - cur_gap) / 20.0)
            audio = (audio[:n_min] * scale_v) + bed[:n_min]

    # Voice health & differential diagnostics (informational Gate 1 check)
    report = voice_health_report(audio=mono, fs=fs, bed_audio=bed_mono)
    diff = compare_human_differential(mono, fs=fs, label=stem_name, bed_audio=bed_mono)

    final_audio = k_weighted_lufs_normalize(audio, fs=fs, target_lufs=-14.3)
    final_wav = out_dir / f"{stem_name}.wav"
    sf.write(str(final_wav), final_audio, fs)

    final_mp3 = out_dir / f"{stem_name}.mp3"
    got_mp3 = encode_mp3_with_ffmpeg(final_wav, final_mp3)
    out_file = final_mp3 if got_mp3 else final_wav
    mime_type = "audio/mpeg" if got_mp3 else "audio/wav"

    return {
        "output_path": str(out_file),
        "mime_type": mime_type,
        "duration_sec": round(len(final_audio) / fs, 3),
        "tremor_softened": tremor_softened,
        "am_before": {"hz": am_hz, "depth": am_depth},
        "health_verdict": report.verdict,
        "human_differential": diff,
    }


def generate_grove_song(req: GroveSongRequest, out_dir: Path, allow_dry_run: bool = True) -> Dict[str, Any]:
    """End-to-end Grove variation pipeline: Lyrics -> ACE-Step -> Jesse Gate -> MP3/WAV."""
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = build_grove_ace_payload(req)
    raw_wav = out_dir / "raw_acestep.wav"

    api_url = os.environ.get("ACE_STEP_API_URL", "").strip()
    if api_url:
        _, engine_name = run_acestep_http_server(payload, api_url, raw_wav)
    else:
        try:
            _, engine_name = run_acestep_local_diffusers_placeholder(payload, raw_wav)
        except RuntimeError:
            if not allow_dry_run:
                raise
            _, engine_name = run_local_dry_test_bed(payload, raw_wav)

    bed_path = Path(req.grove_bed_wav) if req.grove_bed_wav else None
    post = grove_jesse_postprocess(
        raw_wav_path=raw_wav,
        out_dir=out_dir,
        stem_name="grove_master",
        is_isolated_vocal=(req.mode == "lego"),
        grove_bed_wav=bed_path,
    )

    _, lines = format_grove_lyrics(req.lyrics)
    dur = post["duration_sec"]
    intro = min(4.0, dur * 0.14)
    span = max(2.0, dur - intro * 2)
    step = span / max(1, len(lines))
    lyric_timings = [
        {"text": ln, "startSec": round(intro + i * step, 2), "endSec": round(intro + (i + 1) * step, 2)}
        for i, ln in enumerate(lines)
    ]

    return {
        "engineName": engine_name,
        "outputPath": post["output_path"],
        "mimeType": post["mime_type"],
        "durationSec": dur,
        "lyricTimings": lyric_timings,
        "diagnostics": post,
    }


# =============================================================================
# 4. LOCAL GROVE STUDIO HTTP BRIDGE (Matches grove-studio.html Contract)
# =============================================================================

class GroveBridgeHandler(BaseHTTPRequestHandler):
    def _send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors()
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/generate":
            self.send_error(404, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            req = GroveSongRequest(
                title=body.get("title", "Untitled Grove Song"),
                lyrics=body.get("lyrics", ""),
                style=body.get("style", "Grove Dusk (Dark Earth to Light)"),
                mood=body.get("mood", "Warm & Grounded"),
                voice_gender=body.get("voiceGender", "female"),
                key=body.get("key", "F minor"),
                bpm=int(body.get("bpm", 96)),
            )
            with tempfile.TemporaryDirectory() as tmp:
                res = generate_grove_song(req, Path(tmp), allow_dry_run=True)
                audio_bytes = Path(res["outputPath"]).read_bytes()

            self.send_response(200)
            self._send_cors()
            self.send_header("Content-Type", res["mimeType"])
            self.send_header("X-Grove-Engine", res["engineName"])
            self.send_header("X-Grove-Duration", str(res["durationSec"]))
            self.end_headers()
            self.wfile.write(audio_bytes)
        except Exception as exc:
            msg = json.dumps({"error": str(exc)}).encode("utf-8")
            self.send_response(500)
            self._send_cors()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(msg)


def serve_bridge(host: str = "127.0.0.1", port: int = 7865):
    server = ThreadingHTTPServer((host, port), GroveBridgeHandler)
    print(f"Grove Vocal Engine bridge listening privately at http://{host}:{port}/api/generate")
    print("Paste that URL into Grove Studio -> Engine Plug-Ins. Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phoenix Grove ACE-Step Vocal Engine")
    parser.add_argument("--serve", action="store_true", help="Run local HTTP bridge for grove-studio.html")
    parser.add_argument("--port", type=int, default=7865)
    args = parser.parse_args()

    if args.serve:
        serve_bridge(port=args.port)
    else:
        demo_req = GroveSongRequest(
            title="First Light",
            lyrics="Gold light breaking through the trees\nSlow over dark earth, warm and low",
        )
        print("Payload preview:\n", json.dumps(build_grove_ace_payload(demo_req), indent=2))

#!/usr/bin/env python3
"""ACE-Step -> vocal polish -> optional Grove bed -> WAV/MP3.

Request inputs: lyrics, melody text, style, key, tempo and duration.
Engine plug-in: generate_ace_step_vocal(request, output_wav, config) -> WAV.
The melody reaches ACE-Step as prompt text only; its checked-in inference API
has no MIDI/note-event/pitch-curve input. An isolated vocal depends on a local
Lyric2Vocal LoRA and must be auditioned; base text2music is not a separator.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import math
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Optional, Sequence

WORKBENCH = Path(__file__).resolve().parent
ACE_REPO = Path('/home/hatch/workspace/sandbox/playground-tests/music-tools/ace-step')
CHECKPOINTS = Path.home() / '.cache/ace-step/checkpoints'
SINGING_TOOLS = WORKBENCH / 'song_singing_tools.py'
SR = 48_000
REQUIRED_CHECKPOINTS = ('music_dcae_f8c8', 'music_vocoder', 'ace_step_transformer', 'umt5-base')


@dataclass(frozen=True)
class VocalRequest:
    lyrics: str
    melody: str = 'LIGHT motif F-C-Ab-Bb-Ab-G-F-Eb'
    style: str = ('Phoenix Grove Collective; original F minor song; dry, clear, ringing '
                  'low lead with bright air; no echo or wash; restrained vibrato; '
                  'target lead f0 around 252-256 Hz')
    key: str = 'F minor'
    tempo_bpm: float = 96.0
    duration_seconds: float = 60.0

    def __post_init__(self) -> None:
        if not self.lyrics.strip() or not self.melody.strip() or not self.style.strip():
            raise ValueError('lyrics, melody and style must not be empty')
        if self.tempo_bpm <= 0 or self.duration_seconds <= 0:
            raise ValueError('tempo and duration must be positive')


@dataclass(frozen=True)
class AceStepConfig:
    repo_dir: Path = ACE_REPO
    checkpoint_dir: Path = CHECKPOINTS
    lyric2vocal_lora_dir: Optional[Path] = None
    seed: Optional[int] = None
    infer_steps: int = 27
    guidance_scale: float = 15.0
    use_bfloat16: bool = True
    lora_weight: float = 1.0


@dataclass(frozen=True)
class PipelineResult:
    raw_engine_wav: Path
    vocal_wav: Path
    final_wav: Path
    mp3: Path
    voice_report: dict[str, Any]


def _check_models(config: AceStepConfig) -> Path:
    repo = config.repo_dir.expanduser().resolve()
    if not (repo / 'acestep/pipeline_ace_step.py').is_file():
        raise FileNotFoundError(f'ACE-Step source missing under {repo}')
    checkpoints = config.checkpoint_dir.expanduser().resolve()
    missing = [name for name in REQUIRED_CHECKPOINTS if not (checkpoints / name).is_dir()]
    if missing:
        raise FileNotFoundError(
            f'ACE-Step checkpoint components missing under {checkpoints}: {missing}; '
            'install the weights first (this module will not download them).')
    if config.lyric2vocal_lora_dir is None:
        raise ValueError('Provide a local pure-vocal Lyric2Vocal LoRA directory.')
    lora_weights = config.lyric2vocal_lora_dir.expanduser().resolve() / \
        'pytorch_lora_weights.safetensors'
    if not lora_weights.is_file():
        raise FileNotFoundError(f'Lyric2Vocal LoRA weights missing: {lora_weights}')
    return repo


def _load_file_module(name: str, path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f'Required module missing: {path}')
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f'Cannot load module from {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def generate_ace_step_vocal(*, request: VocalRequest, output_wav: Path,
                            config: AceStepConfig) -> Path:
    """ACE-Step plug-in: request + output destination -> generated WAV."""
    repo = _check_models(config)
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    ace = importlib.import_module('acestep.pipeline_ace_step')
    if not Path(ace.__file__).resolve().is_relative_to(repo / 'acestep'):
        raise ImportError(f'ACE-Step imported from unexpected location: {ace.__file__}')
    try:
        import torch
    except ImportError as exc:
        raise ImportError('PyTorch is required by ACE-Step inference') from exc
    if not torch.cuda.is_available():
        raise RuntimeError('ACE-Step plug-in requires CUDA; use a GPU/cloud host, then '
                           'bring its WAV back for local post-processing.')
    pipe = ace.ACEStepPipeline(
        checkpoint_dir=str(config.checkpoint_dir.expanduser().resolve()),
        dtype='bfloat16' if config.use_bfloat16 else 'float32',
        torch_compile=False, cpu_offload=False)
    output_wav = output_wav.expanduser().resolve()
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    prompt = (f'{request.style}. Key: {request.key}; tempo: {request.tempo_bpm:g} BPM. '
              f'Melody guidance (text only, not score conditioning): {request.melody}.')
    result = pipe(
        format='wav', audio_duration=request.duration_seconds, prompt=prompt,
        lyrics=request.lyrics, infer_step=config.infer_steps,
        guidance_scale=config.guidance_scale, scheduler_type='euler', cfg_type='apg',
        manual_seeds=[config.seed] if config.seed is not None else None,
        lora_name_or_path=str(config.lyric2vocal_lora_dir.expanduser().resolve()),
        lora_weight=config.lora_weight, save_path=str(output_wav))
    if not isinstance(result, Sequence) or not result:
        raise RuntimeError(f'Unexpected ACE-Step result: {type(result).__name__}')
    generated = Path(result[0]).expanduser().resolve()
    if not generated.is_file():
        raise RuntimeError(f'ACE-Step output missing: {generated}')
    return generated


def _read_audio(path: Path, *, mono: bool) -> Any:
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    audio, rate = sf.read(path, dtype='float64', always_2d=True)
    if audio.shape[1] > 2:
        raise ValueError(f'Expected mono/stereo audio: {path}')
    if rate != SR:
        divisor = math.gcd(int(rate), SR)
        audio = resample_poly(audio, SR // divisor, int(rate) // divisor, axis=0)
    if mono:
        audio = audio.mean(axis=1)
    elif audio.shape[1] == 1:
        audio = np.repeat(audio, 2, axis=1)
    if not np.all(np.isfinite(audio)):
        raise ValueError(f'Non-finite audio samples in {path}')
    return np.ascontiguousarray(audio, dtype=np.float64)


def _write_wav(path: Path, audio: Any) -> None:
    import soundfile as sf
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, audio, SR, subtype='PCM_24')


def _mix(vocal: Any, bed_path: Path, vocal_gain: float, bed_gain: float) -> Any:
    import numpy as np
    if vocal_gain < 0 or bed_gain < 0:
        raise ValueError('Mix gains must be non-negative')
    bed = _read_audio(bed_path, mono=False)
    voice = np.repeat(vocal[:, None], 2, axis=1)
    size = max(len(voice), len(bed))
    voice = np.pad(voice, ((0, size-len(voice)), (0, 0)))
    bed = np.pad(bed, ((0, size-len(bed)), (0, 0)))
    mixed = vocal_gain * voice + bed_gain * bed
    peak = float(np.max(np.abs(mixed))) if mixed.size else 0.0
    if peak >= 1.0:
        raise ValueError(f'Mix clips at peak {peak:.3f}; reduce vocal_gain/bed_gain')
    return np.ascontiguousarray(mixed)


def run_grove_vocal_pipeline(*, request: VocalRequest, config: AceStepConfig,
                             output_dir: Path, bed_wav: Optional[Path] = None,
                             vocal_gain: float = 1.0, bed_gain: float = 1.0,
                             tremor_reduction: float = 0.55,
                             singing_tools: Path = SINGING_TOOLS) -> PipelineResult:
    """Generate and polish a dry vocal; optionally align/mix the Grove bed."""
    import numpy as np
    out = output_dir.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    raw = generate_ace_step_vocal(request=request,
                                  output_wav=out/'grove-vocal-ace-raw.wav', config=config)
    vocal = _read_audio(raw, mono=True)
    tools = _load_file_module('grove_song_singing_tools', singing_tools)
    vocal = np.ascontiguousarray(
        tools.soften_am_tremor(vocal, fs=SR, reduction=tremor_reduction), dtype=np.float64)
    vocal_path = out/'grove-vocal-dry.wav'
    _write_wav(vocal_path, vocal)
    report = asdict(tools.voice_health_report(audio=vocal, fs=SR))
    if bed_wav is None:
        final_audio = vocal
    else:
        bed_path = bed_wav.expanduser().resolve()
        final_audio = _mix(vocal, bed_path, vocal_gain, bed_gain)
        report['with_bed'] = asdict(tools.voice_health_report(
            audio=vocal, fs=SR, bed_audio=_read_audio(bed_path, mono=True)))
    final_wav = out/'grove-vocal-mix.wav'
    _write_wav(final_wav, final_audio)
    ffmpeg = shutil.which('ffmpeg')
    if ffmpeg is None:
        raise FileNotFoundError('ffmpeg is required to encode MP3')
    mp3 = out/'grove-vocal-mix.mp3'
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(final_wav),
                    '-codec:a', 'libmp3lame', '-q:a', '2', str(mp3)], check=True)
    if not mp3.is_file():
        raise RuntimeError(f'ffmpeg did not create {mp3}')
    (out/'grove-vocal-health.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return PipelineResult(raw, vocal_path, final_wav, mp3, report)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lyrics-file', type=Path, required=True)
    parser.add_argument('--melody', default='LIGHT motif F-C-Ab-Bb-Ab-G-F-Eb')
    parser.add_argument('--style', default=VocalRequest(lyrics='x').style)
    parser.add_argument('--key', default='F minor')
    parser.add_argument('--tempo-bpm', type=float, default=96.0)
    parser.add_argument('--duration-seconds', type=float, default=60.0)
    parser.add_argument('--ace-repo', type=Path, default=ACE_REPO)
    parser.add_argument('--checkpoints', type=Path, default=CHECKPOINTS)
    parser.add_argument('--lyric2vocal-lora', type=Path, required=True)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--bed-wav', type=Path)
    parser.add_argument('--vocal-gain', type=float, default=1.0)
    parser.add_argument('--bed-gain', type=float, default=1.0)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    request = VocalRequest(
        lyrics=args.lyrics_file.read_text(encoding='utf-8'), melody=args.melody,
        style=args.style, key=args.key, tempo_bpm=args.tempo_bpm,
        duration_seconds=args.duration_seconds)
    config = AceStepConfig(args.ace_repo, args.checkpoints, args.lyric2vocal_lora,
                           args.seed)
    result = run_grove_vocal_pipeline(
        request=request, config=config, output_dir=args.output_dir, bed_wav=args.bed_wav,
        vocal_gain=args.vocal_gain, bed_gain=args.bed_gain)
    print(json.dumps(asdict(result), indent=2, default=str))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

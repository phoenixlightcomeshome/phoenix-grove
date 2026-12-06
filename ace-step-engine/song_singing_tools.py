"""
song_singing_tools.py
Grove Band Local Workbench — Human Voice Map, WORLD Aperiodicity Clamping,
RE-201 Echo-Send Filter, Voice-Health Diagnostics, and Living Seam Morph Prototype.

Dependencies: numpy, scipy, pyworld, librosa, soundfile
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

import librosa
import numpy as np
import pyworld as pw
import soundfile as sf
from scipy import signal


# =============================================================================
# 1. THE HUMAN VOICE FREQUENCY MAP
# =============================================================================

VOICE_FREQUENCY_MAP: Dict[str, Any] = {
    "fundamental_hz": {
        "speech_overall": (85.0, 255.0),
        "speech_male_avg": 112.0,
        "speech_female_avg": (161.0, 168.0),
        "singing_overall": (55.0, 1050.0),
        "registers": {
            "bass_baritone": (55.0, 330.0),       # ~A1–E4 (low duet anchor)
            "tenor": (130.0, 523.25),             # ~C3–C5
            "alto_contralto": (174.61, 698.46),   # ~F3–F5 (warm chest/mix)
            "mezzo_soprano": (220.0, 880.0),      # ~A3–A5
            "soprano": (261.63, 1046.50),         # ~C4–C6+
        },
    },
    "formants_hz": {
        "F1": (250.0, 1000.0),
        "F2": (1000.0, 2500.0),
        "F2_round_vowels": (800.0, 1500.0),       # /u/, /o/
        "F2_non_round_vowels": (1400.0, 2500.0),  # /i/, /e/, /a/
        "singers_formant_core": (2500.0, 3000.0),
        "singers_formant_ring_band": (2000.0, 4000.0),
        "speech_clearing": (1000.0, 4000.0),      # Grove 1–4 kHz presence pocket
    },
    "sibilance_and_consonants_hz": {
        "sibilance_spikes": (5000.0, 10000.0),    # "s", "z", "sh" spike above 5 kHz
        "fricatives_full_span": (200.0, 22000.0),
        "plosives_full_span": (50.0, 8000.0),
        "world_re201_roughness_band": (4000.0, 8000.0),  # 0.83 AP danger zone
    },
}


@dataclass(frozen=True)
class NoteVoiceProfile:
    note_name: str
    fundamental_hz: float
    likely_registers: List[str]
    harmonics_hz: List[float]
    harmonics_in_F1: List[Tuple[int, float]]
    harmonics_in_F2: List[Tuple[int, float]]
    harmonics_in_singers_formant: List[Tuple[int, float]]
    harmonics_in_world_roughness_4_8k: List[Tuple[int, float]]
    formant_bands: Dict[str, Tuple[float, float]]
    sibilance_bands: Dict[str, Tuple[float, float]]
    watch_notes: List[str] = field(default_factory=list)


def resolve_pitch_hz(note_or_hz: Union[str, float, int]) -> Tuple[str, float]:
    """Convert a note string (e.g. 'C4', 'Ab4') or Hz float into (note_name, hz)."""
    if isinstance(note_or_hz, (int, float)):
        hz = float(note_or_hz)
        if hz <= 0.0:
            raise ValueError(f"Frequency must be positive, got {hz}")
        note_name = str(librosa.hz_to_note(hz, unicode=False))
        return note_name, hz

    note_str = str(note_or_hz).strip()
    hz = float(librosa.note_to_hz(note_str))
    return note_str, hz


def inspect_note_voice_map(
    note_or_hz: Union[str, float, int], max_harmonics: int = 32
) -> NoteVoiceProfile:
    """
    Given a musical note (e.g. 'C4' or 261.63), return its fundamental,
    active vocal registers, harmonic placement across F1/F2/singer's formant,
    and the sibilance / 4–8 kHz WORLD roughness bands to watch.
    """
    note_name, f0 = resolve_pitch_hz(note_or_hz)
    regs = VOICE_FREQUENCY_MAP["fundamental_hz"]["registers"]
    formants = VOICE_FREQUENCY_MAP["formants_hz"]
    sibs = VOICE_FREQUENCY_MAP["sibilance_and_consonants_hz"]

    likely_regs = [
        name for name, (lo, hi) in regs.items() if lo <= f0 <= hi
    ] or ["outside_standard_singing_range"]

    harmonics = [round(f0 * k, 2) for k in range(1, max_harmonics + 1)]
    in_f1 = [
        (k, h) for k, h in enumerate(harmonics, 1)
        if formants["F1"][0] <= h <= formants["F1"][1]
    ]
    in_f2 = [
        (k, h) for k, h in enumerate(harmonics, 1)
        if formants["F2"][0] <= h <= formants["F2"][1]
    ]
    in_sf = [
        (k, h) for k, h in enumerate(harmonics, 1)
        if formants["singers_formant_core"][0] <= h <= formants["singers_formant_core"][1]
    ]
    in_rough = [
        (k, h) for k, h in enumerate(harmonics, 1)
        if sibs["world_re201_roughness_band"][0] <= h <= sibs["world_re201_roughness_band"][1]
    ]

    watch = [
        f"Fundamental {note_name} = {f0:.2f} Hz ({', '.join(likely_regs)}).",
        f"F1 (250–1000 Hz) holds harmonics {[k for k, _ in in_f1] or 'none (fundamental above F1)'}.",
        f"F2 (1000–2500 Hz) holds harmonics {[k for k, _ in in_f2]}.",
        f"Singer's formant (2.5–3.0 kHz) hits harmonics {[k for k, _ in in_sf]}.",
        f"4–8 kHz WORLD/RE-201 danger band holds harmonics {[k for k, _ in in_rough]} — keep AP <= 0.35 here.",
        "Sibilance spikes (>5 kHz) and RE-201 input should be ducked/low-passed below 2.8 kHz on the echo send.",
    ]

    return NoteVoiceProfile(
        note_name=note_name,
        fundamental_hz=round(f0, 3),
        likely_registers=likely_regs,
        harmonics_hz=harmonics,
        harmonics_in_F1=in_f1,
        harmonics_in_F2=in_f2,
        harmonics_in_singers_formant=in_sf,
        harmonics_in_world_roughness_4_8k=in_rough,
        formant_bands=dict(formants),
        sibilance_bands=dict(sibs),
        watch_notes=watch,
    )


# =============================================================================
# INTERNAL AUDIO & WORLD HELPERS
# =============================================================================

def _to_mono_float64(audio: np.ndarray) -> np.ndarray:
    arr = np.asarray(audio, dtype=np.float64)
    if arr.ndim == 2:
        arr = np.mean(arr, axis=1)
    elif arr.ndim != 1:
        raise ValueError(f"Expected 1D mono or 2D stereo audio, got shape {arr.shape}")
    return np.ascontiguousarray(arr, dtype=np.float64)


def _analyze_world(
    audio: np.ndarray, fs: int, frame_period: float = 5.0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    x = _to_mono_float64(audio)
    f0, t = pw.harvest(x, fs, frame_period=frame_period)
    sp = pw.cheaptrick(x, f0, t, fs)
    ap = pw.d4c(x, f0, t, fs)
    return f0, sp, ap, t


def _band_rms_db(audio: np.ndarray, fs: int, lo_hz: float, hi_hz: float) -> float:
    x = _to_mono_float64(audio)
    nyq = 0.5 * fs
    hi = min(hi_hz, nyq * 0.96)
    lo = max(lo_hz, 5.0)
    if hi <= lo:
        return -120.0
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=fs, output="sos")
    y = signal.sosfilt(sos, x)
    rms = float(np.sqrt(np.mean(y ** 2) + 1e-18))
    return 20.0 * float(np.log10(rms))


# =============================================================================
# 2. BAND-SELECTIVE WORLD APERIODICITY CLAMPING (Fix B)
# =============================================================================

def clamp_world_aperiodicity(
    f0: np.ndarray,
    sp: np.ndarray,
    ap: np.ndarray,
    fs: int = 48000,
    high_ap_ceiling: float = 0.35,
    high_band_hz: Tuple[float, float] = (4000.0, 8000.0),
    transition_start_hz: float = 3000.0,
    low_band_ceiling: Optional[float] = None,
    sp_dip_db: float = -3.0,
    sp_dip_band_hz: Tuple[float, float] = (5000.0, 7500.0),
    voiced_only: bool = True,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
    """
    Band-selective WORLD aperiodicity clamping (Fix B):
      - Clamps ONLY the 4–8 kHz aperiodicity down to `high_ap_ceiling` (~0.30–0.40),
        with a smooth cosine taper across 3–4 kHz so there is no harsh brick-wall step.
      - Leaves 0–3 kHz natural (~0.2–0.4) unless `low_band_ceiling` is explicitly set.
      - Gently dips `sp` by `sp_dip_db` (-3 dB default) across 5–7.5 kHz.
      - Guard: warns if any aperiodicity ceiling goes below 0.20 (the buzzy/synthetic
        flip point on 'ee' and 'ah' vowels).

    Returns:
      (sp_out, ap_out, stats) — `sp_out` and `ap_out` are contiguous float64 arrays
      ready for `pw.synthesize(f0, sp_out, ap_out, fs)`.
    """
    f0_arr = np.ascontiguousarray(f0, dtype=np.float64)
    sp_out = np.array(sp, dtype=np.float64, copy=True, order="C")
    ap_out = np.array(ap, dtype=np.float64, copy=True, order="C")

    if sp_out.shape != ap_out.shape or sp_out.shape[0] != f0_arr.shape[0]:
        raise ValueError(
            f"Shape mismatch: f0={f0_arr.shape}, sp={sp_out.shape}, ap={ap_out.shape}"
        )

    # Buzzy/synthetic guard (< 0.20)
    guard_triggered = False
    if high_ap_ceiling < 0.20:
        guard_triggered = True
        warnings.warn(
            f"high_ap_ceiling={high_ap_ceiling:.3f} is below 0.20: WORLD vowels "
            f"('ee' and 'ah') often flip buzzy/synthetic below 0.20. Recommended: 0.30–0.40.",
            UserWarning,
            stacklevel=2,
        )
    if low_band_ceiling is not None and low_band_ceiling < 0.20:
        guard_triggered = True
        warnings.warn(
            f"low_band_ceiling={low_band_ceiling:.3f} is below 0.20: clamping 0–3 kHz "
            f"below 0.20 strips natural vocal breath and causes synthetic vocoder buzz.",
            UserWarning,
            stacklevel=2,
        )

    n_bins = sp_out.shape[1]
    freqs = np.linspace(0.0, 0.5 * fs, n_bins)

    # Select frames to process (default: voiced vowels/notes only, f0 > 0)
    frame_mask = (f0_arr > 0.0) if voiced_only else np.ones(len(f0_arr), dtype=bool)

    # 1) Build frequency-wise aperiodicity ceiling curve:
    #    - 0..3000 Hz: untouched (1.0 ceiling unless low_band_ceiling is given)
    #    - 3000..4000 Hz: smooth cosine blend down to high_ap_ceiling
    #    - 4000..8000 Hz: high_ap_ceiling (~0.35)
    #    - >8000 Hz: gently ease back up over 8–10 kHz or keep controlled if desired
    hi_lo, hi_hi = high_band_hz
    ceiling_curve = np.ones(n_bins, dtype=np.float64)

    if low_band_ceiling is not None:
        low_mask = freqs <= transition_start_hz
        ceiling_curve[low_mask] = float(low_band_ceiling)

    trans_mask = (freqs > transition_start_hz) & (freqs < hi_lo)
    if np.any(trans_mask):
        start_val = float(low_band_ceiling) if low_band_ceiling is not None else 1.0
        phase = (freqs[trans_mask] - transition_start_hz) / max(hi_lo - transition_start_hz, 1.0)
        blend = 0.5 * (1.0 - np.cos(np.pi * phase))
        ceiling_curve[trans_mask] = start_val + blend * (high_ap_ceiling - start_val)

    clamp_mask = (freqs >= hi_lo) & (freqs <= hi_hi)
    ceiling_curve[clamp_mask] = high_ap_ceiling

    # Smooth release above hi_hi (e.g. 8–10 kHz) so 8 kHz doesn't step abruptly
    release_hi = min(hi_hi + 2000.0, 0.5 * fs)
    rel_mask = (freqs > hi_hi) & (freqs <= release_hi)
    if np.any(rel_mask):
        phase = (freqs[rel_mask] - hi_hi) / max(release_hi - hi_hi, 1.0)
        blend = 0.5 * (1.0 - np.cos(np.pi * phase))
        ceiling_curve[rel_mask] = high_ap_ceiling + blend * (0.65 - high_ap_ceiling)
    above_mask = freqs > release_hi
    ceiling_curve[above_mask] = 0.65

    # Measure before/after in 0–3 kHz and 4–8 kHz on voiced frames
    b0_3 = (freqs >= 0.0) & (freqs <= 3000.0)
    b4_8 = (freqs >= 4000.0) & (freqs <= 8000.0)
    ap_before_0_3 = float(np.mean(ap_out[frame_mask][:, b0_3])) if np.any(frame_mask) else 0.0
    ap_before_4_8 = float(np.mean(ap_out[frame_mask][:, b4_8])) if np.any(frame_mask) else 0.0

    # Apply ceiling only where ap exceeds ceiling_curve
    ap_out[frame_mask] = np.minimum(ap_out[frame_mask], ceiling_curve[None, :])
    ap_out = np.ascontiguousarray(np.clip(ap_out, 1e-6, 1.0), dtype=np.float64)

    # 2) Gently dip spectral envelope `sp` by `sp_dip_db` (-3 dB) across 5–7.5 kHz
    #    Note: WORLD `sp` is power spectrum, so dB scaling is 10**(dB / 10).
    dip_lo, dip_hi = sp_dip_band_hz
    edge_hz = 350.0
    gain_db_curve = np.zeros(n_bins, dtype=np.float64)

    core_dip = (freqs >= dip_lo) & (freqs <= dip_hi)
    gain_db_curve[core_dip] = sp_dip_db

    ramp_in = (freqs >= max(0.0, dip_lo - edge_hz)) & (freqs < dip_lo)
    if np.any(ramp_in):
        p = (freqs[ramp_in] - (dip_lo - edge_hz)) / edge_hz
        gain_db_curve[ramp_in] = sp_dip_db * 0.5 * (1.0 - np.cos(np.pi * p))

    ramp_out = (freqs > dip_hi) & (freqs <= min(0.5 * fs, dip_hi + edge_hz))
    if np.any(ramp_out):
        p = (freqs[ramp_out] - dip_hi) / edge_hz
        gain_db_curve[ramp_out] = sp_dip_db * 0.5 * (1.0 + np.cos(np.pi * p))

    sp_scale = np.power(10.0, gain_db_curve / 10.0)
    sp_out[frame_mask] *= sp_scale[None, :]
    sp_out = np.ascontiguousarray(np.maximum(sp_out, 1e-16), dtype=np.float64)

    ap_after_0_3 = float(np.mean(ap_out[frame_mask][:, b0_3])) if np.any(frame_mask) else 0.0
    ap_after_4_8 = float(np.mean(ap_out[frame_mask][:, b4_8])) if np.any(frame_mask) else 0.0

    stats = {
        "voiced_frames_modified": int(np.sum(frame_mask)),
        "total_frames": int(len(f0_arr)),
        "high_ap_ceiling": float(high_ap_ceiling),
        "sp_dip_db": float(sp_dip_db),
        "buzzy_guard_triggered": guard_triggered,
        "mean_ap_0_3k_before": round(ap_before_0_3, 4),
        "mean_ap_0_3k_after": round(ap_after_0_3, 4),
        "mean_ap_4_8k_before": round(ap_before_4_8, 4),
        "mean_ap_4_8k_after": round(ap_after_4_8, 4),
    }
    return sp_out, ap_out, stats


# =============================================================================
# 3. THE ECHO-SEND FILTER (Fix A)
# =============================================================================

def build_echo_send(
    dry_vocal: np.ndarray,
    fs: int = 48000,
    lowpass_hz: float = 2800.0,
    highpass_hz: float = 250.0,
    lowpass_order: int = 4,      # 4th-order Butterworth = 24 dB/octave
    deess_split_hz: float = 2000.0,
    deess_detect_band_hz: Tuple[float, float] = (4000.0, 10000.0),
    deess_rel_thresh_db: float = -22.0,
    deess_ratio: float = 8.0,
    max_deess_reduction_db: float = 15.0,
) -> np.ndarray:
    """
    The Echo-Send Filter (Fix A):
      Takes `dry_vocal` (leaving it completely untouched!) and returns a clean
      parallel send tailored for the RE-201 Space Echo:
        1. Aggressive split-band dynamic de-esser before the filter (tucking 's'/'sh'
           energy above 2 kHz so sibilance splashes never hit the spring/tape circuit).
        2. Warm high-pass at 250 Hz (12 dB/oct) so sub-mud doesn't stack in repeats.
        3. Steep low-pass at 2.6–3.0 kHz (24 dB/oct default) so the RE-201 only
           ever repeats warm vocal body (250 Hz – 2.8 kHz).
    """
    dry_arr = np.asarray(dry_vocal, dtype=np.float64)
    if dry_arr.ndim == 1:
        channels = [dry_arr]
        was_1d = True
    elif dry_arr.ndim == 2:
        channels = [dry_arr[:, ch] for ch in range(dry_arr.shape[1])]
        was_1d = False
    else:
        raise ValueError(f"Expected 1D or 2D vocal array, got shape {dry_arr.shape}")

    nyq = 0.5 * fs
    lp_cut = min(lowpass_hz, nyq * 0.90)
    hp_cut = max(min(highpass_hz, lp_cut * 0.5), 20.0)
    split_cut = min(deess_split_hz, lp_cut * 0.85)
    det_lo = min(deess_detect_band_hz[0], nyq * 0.85)
    det_hi = min(deess_detect_band_hz[1], nyq * 0.95)

    # Filter designs
    sos_split_lp = signal.butter(2, split_cut, btype="lowpass", fs=fs, output="sos")
    sos_det_bp = signal.butter(3, [det_lo, det_hi], btype="bandpass", fs=fs, output="sos")
    sos_env_lp = signal.butter(2, 35.0, btype="lowpass", fs=fs, output="sos")  # ~10 ms RMS smoothing
    sos_hp = signal.butter(2, hp_cut, btype="highpass", fs=fs, output="sos")   # 12 dB/oct
    sos_lp = signal.butter(lowpass_order, lp_cut, btype="lowpass", fs=fs, output="sos")  # 24 dB/oct

    processed_channels: List[np.ndarray] = []
    min_gain = 10.0 ** (-abs(max_deess_reduction_db) / 20.0)

    for ch_in in channels:
        x = np.array(ch_in, dtype=np.float64, copy=True)

        # Zero-phase split so (low + high) == x identically without crossover phase dip
        low_band = signal.sosfiltfilt(sos_split_lp, x)
        high_band = x - low_band

        # Sibilance detector in 4–10 kHz
        sib_sig = signal.sosfilt(sos_det_bp, x)
        sib_env = np.sqrt(np.maximum(signal.sosfilt(sos_env_lp, sib_sig ** 2), 1e-18))

        vocal_rms = float(np.sqrt(np.mean(x ** 2) + 1e-18))
        thresh = vocal_rms * (10.0 ** (deess_rel_thresh_db / 20.0))

        gain = np.ones_like(sib_env)
        over = sib_env > thresh
        if np.any(over):
            slope = 1.0 - (1.0 / max(deess_ratio, 1.0))
            gain[over] = np.power(thresh / sib_env[over], slope)
            gain = np.maximum(gain, min_gain)

        deessed = low_band + (high_band * gain)

        # Warm body shaping strictly for the RE-201 input (250 Hz – 2.8 kHz)
        send = signal.sosfilt(sos_hp, deessed)
        send = signal.sosfilt(sos_lp, send)
        processed_channels.append(send)

    if was_1d:
        return np.ascontiguousarray(processed_channels[0], dtype=np.float64)
    return np.ascontiguousarray(np.column_stack(processed_channels), dtype=np.float64)


# =============================================================================
# 4. VOICE-HEALTH REPORT
# =============================================================================

@dataclass
class VoiceHealthReport:
    aperiodicity_by_band: Dict[str, float]
    sibilance_4_9k_dbfs: float
    sibilance_vs_1_4k_db: float
    sibilance_vs_total_db: float
    voice_1_4k_dbfs: float
    bed_1_4k_dbfs: Optional[float]
    band_gap_1_4k_db: Optional[float]      # voice - bed inside 1–4 kHz (+8 to +10 dB target)
    fullband_gap_db: Optional[float]       # voice - bed overall (-0.400 dB target)
    notes_detected: int
    pitch_drift_max_cents: float
    pitch_drift_median_cents: float
    pitch_stability_median_cents: float
    verdict: str                           # clean / hissy / buzzy / muffled (+ combinations)
    verdict_reasons: List[str]


def _segment_note_drift_cents(
    f0: np.ndarray, frame_period: float = 5.0, min_note_ms: float = 80.0
) -> Tuple[int, float, float, float]:
    """
    Segment voiced frames into note regions and compute pitch drift in cents
    against nearest 12-TET semitone (and intra-note median stability).
    """
    min_frames = max(2, int(round(min_note_ms / frame_period)))
    voiced = f0 > 0.0
    if not np.any(voiced):
        return 0, 0.0, 0.0, 0.0

    # Split when voicing drops OR adjacent frame jumps > 80 cents (new note)
    segments: List[np.ndarray] = []
    current: List[float] = []
    for val in f0:
        if val <= 0.0:
            if len(current) >= min_frames:
                segments.append(np.array(current, dtype=np.float64))
            current = []
        else:
            if current:
                step_cents = abs(1200.0 * np.log2(val / current[-1]))
                if step_cents > 80.0:
                    if len(current) >= min_frames:
                        segments.append(np.array(current, dtype=np.float64))
                    current = [float(val)]
                    continue
            current.append(float(val))
    if len(current) >= min_frames:
        segments.append(np.array(current, dtype=np.float64))

    if not segments:
        return 0, 0.0, 0.0, 0.0

    per_note_max: List[float] = []
    per_note_med: List[float] = []
    per_note_stab: List[float] = []

    for seg in segments:
        med_hz = float(np.median(seg))
        nearest_midi = float(np.round(librosa.hz_to_midi(med_hz)))
        target_hz = float(librosa.midi_to_hz(nearest_midi))

        semitone_err = np.abs(1200.0 * np.log2(seg / target_hz))
        intra_err = np.abs(1200.0 * np.log2(seg / med_hz))

        per_note_max.append(float(np.max(semitone_err)))
        per_note_med.append(float(np.median(semitone_err)))
        per_note_stab.append(float(np.median(intra_err)))

    return (
        len(segments),
        float(np.max(per_note_max)),
        float(np.median(per_note_med)),
        float(np.median(per_note_stab)),
    )


def voice_health_report(
    audio: Optional[np.ndarray] = None,
    fs: int = 48000,
    f0: Optional[np.ndarray] = None,
    sp: Optional[np.ndarray] = None,
    ap: Optional[np.ndarray] = None,
    bed_audio: Optional[np.ndarray] = None,
    frame_period: float = 5.0,
) -> VoiceHealthReport:
    """
    Analyze a rendered vocal (and/or its WORLD parameters) and report:
      - Mean voiced aperiodicity in 0–3 kHz, 3–4 kHz, 4–8 kHz, and 8+ kHz
      - Sibilance energy in 4–9 kHz (dBFS and relative to vocal core)
      - 1–4 kHz band gap & full-band vocal gap (when `bed_audio` is provided)
      - Pitch drift in cents (max and median per note)
      - Plain-words verdict: clean / hissy / buzzy / muffled
    """
    if audio is None and (f0 is None or sp is None or ap is None):
        raise ValueError("Provide either `audio` or all three WORLD arrays (`f0`, `sp`, `ap`).")

    x: Optional[np.ndarray] = None
    if audio is not None:
        x = _to_mono_float64(audio)
        if f0 is None or sp is None or ap is None:
            f0_ext, sp_ext, ap_ext, _ = _analyze_world(x, fs, frame_period=frame_period)
            f0 = f0_ext if f0 is None else np.ascontiguousarray(f0, dtype=np.float64)
            sp = sp_ext if sp is None else np.ascontiguousarray(sp, dtype=np.float64)
            ap = ap_ext if ap is None else np.ascontiguousarray(ap, dtype=np.float64)
    else:
        f0 = np.ascontiguousarray(f0, dtype=np.float64)
        sp = np.ascontiguousarray(sp, dtype=np.float64)
        ap = np.ascontiguousarray(ap, dtype=np.float64)
        x = pw.synthesize(f0, sp, ap, fs, frame_period=frame_period)

    n_bins = ap.shape[1]
    freqs = np.linspace(0.0, 0.5 * fs, n_bins)
    voiced = f0 > 0.0

    def _mean_ap(lo: float, hi: float) -> float:
        mask = (freqs >= lo) & (freqs < hi)
        if not np.any(mask) or not np.any(voiced):
            return 0.0
        return round(float(np.mean(ap[voiced][:, mask])), 4)

    ap_bands = {
        "0-3 kHz": _mean_ap(0.0, 3000.0),
        "3-4 kHz": _mean_ap(3000.0, 4000.0),
        "4-8 kHz": _mean_ap(4000.0, 8000.0),
        "8+ kHz": _mean_ap(8000.0, 0.5 * fs + 1.0),
    }

    # Active vocal mask so silence gaps don't distort RMS band energy
    rms_all = float(np.sqrt(np.mean(x ** 2) + 1e-18))
    active_x = x
    if np.any(voiced):
        hop = max(1, int(round(fs * (frame_period / 1000.0))))
        sample_mask = np.repeat(voiced, hop)[: len(x)]
        if len(sample_mask) < len(x):
            sample_mask = np.pad(sample_mask, (0, len(x) - len(sample_mask)), constant_values=False)
        if np.sum(sample_mask) > int(0.05 * fs):
            active_x = x[sample_mask]
    else:
        sample_mask = np.ones(len(x), dtype=bool)

    sib_4_9 = _band_rms_db(active_x, fs, 4000.0, 9000.0)
    core_1_4 = _band_rms_db(active_x, fs, 1000.0, 4000.0)
    low_body = _band_rms_db(active_x, fs, 150.0, 800.0)
    active_total_db = 20.0 * float(np.log10(np.sqrt(np.mean(active_x ** 2) + 1e-18)))

    sib_vs_1_4 = round(sib_4_9 - core_1_4, 2)
    sib_vs_total = round(sib_4_9 - active_total_db, 2)

    # Bed comparison (1–4 kHz clearing check & overall -0.400 dB vocal gap check)
    bed_1_4_db: Optional[float] = None
    gap_1_4_db: Optional[float] = None
    gap_full_db: Optional[float] = None
    if bed_audio is not None:
        bed = _to_mono_float64(bed_audio)
        n_common = min(len(x), len(bed))
        x_c = x[:n_common]
        bed_c = bed[:n_common]
        mask_c = sample_mask[:n_common] if len(sample_mask) >= n_common else np.ones(n_common, dtype=bool)
        if np.sum(mask_c) < int(0.05 * fs):
            mask_c = np.ones(n_common, dtype=bool)

        v_1_4_c = _band_rms_db(x_c[mask_c], fs, 1000.0, 4000.0)
        b_1_4_c = _band_rms_db(bed_c[mask_c], fs, 1000.0, 4000.0)
        v_tot_c = 20.0 * float(np.log10(np.sqrt(np.mean(x_c[mask_c] ** 2) + 1e-18)))
        b_tot_c = 20.0 * float(np.log10(np.sqrt(np.mean(bed_c[mask_c] ** 2) + 1e-18)))

        bed_1_4_db = round(b_1_4_c, 2)
        gap_1_4_db = round(v_1_4_c - b_1_4_c, 2)
        gap_full_db = round(v_tot_c - b_tot_c, 3)

    # Pitch drift per note
    n_notes, max_cents, med_cents, stab_cents = _segment_note_drift_cents(
        f0, frame_period=frame_period
    )

    # Plain-words verdict
    flags: List[str] = []
    reasons: List[str] = []

    # Calibrated Dec 5, 2026 (Gemini, Jesse round): the old thresholds called
    # Jesse himself "hissy / buzzy" — a clean 0-3 kHz (0.01-0.15) is healthy
    # human vocal-fold closure, NOT vocoder buzz, and 0.56-0.62 ap in 4-8 kHz
    # is open air, not sandpaper hiss. 'Buzzy' now fires only on synthetic
    # over-clamped high harmonics; 'hissy' is calibrated around Jesse's
    # open-air human reference (0.56-0.62, sib -15 dB).
    if ap_bands["4-8 kHz"] > 0.65 or (ap_bands["4-8 kHz"] > 0.58 and sib_vs_1_4 > -12.0):
        flags.append("hissy")
        reasons.append(
            f"4–8 kHz voiced aperiodicity is {ap_bands['4-8 kHz']:.2f} "
            f"(Jesse's open-air human reference is 0.56–0.62) and 4–9 kHz sibilance sits {sib_vs_1_4:+.1f} dB vs 1–4 kHz."
        )
    if ap_bands["4-8 kHz"] < 0.22:
        flags.append("buzzy")
        reasons.append(
            f"4–8 kHz aperiodicity dropped below 0.22 (4–8k={ap_bands['4-8 kHz']:.2f}) — risks synthetic vocoder buzz on 'ee'/'ah'."
        )
    if (core_1_4 - low_body) < -14.0 or (gap_1_4_db is not None and gap_1_4_db < 4.0):
        flags.append("muffled")
        reasons.append(
            f"1–4 kHz presence is weak relative to low body ({core_1_4 - low_body:+.1f} dB)"
            + (f" or buried in bed ({gap_1_4_db:+.1f} dB in 1–4 kHz)." if gap_1_4_db is not None else ".")
        )
    if max_cents > 20.0:
        reasons.append(f"Pitch drift max is {max_cents:.1f} cents (Gate 1 limit: <= 20 cents).")

    if not flags:
        verdict = "clean"
        if not reasons:
            reasons.append("Balanced breathiness across bands, controlled sibilance, clear 1–4 kHz core.")
    else:
        verdict = " / ".join(flags)

    return VoiceHealthReport(
        aperiodicity_by_band=ap_bands,
        sibilance_4_9k_dbfs=round(sib_4_9, 2),
        sibilance_vs_1_4k_db=sib_vs_1_4,
        sibilance_vs_total_db=sib_vs_total,
        voice_1_4k_dbfs=round(core_1_4, 2),
        bed_1_4k_dbfs=bed_1_4_db,
        band_gap_1_4k_db=gap_1_4_db,
        fullband_gap_db=gap_full_db,
        notes_detected=n_notes,
        pitch_drift_max_cents=round(max_cents, 2),
        pitch_drift_median_cents=round(med_cents, 2),
        pitch_stability_median_cents=round(stab_cents, 2),
        verdict=verdict,
        verdict_reasons=reasons,
    )


def format_voice_health_report(r: VoiceHealthReport) -> str:
    lines = [
        "=== VOICE-HEALTH REPORT ===",
        f"Verdict: {r.verdict.upper()}",
        f"Aperiodicity by band: {r.aperiodicity_by_band}",
        f"Sibilance (4–9 kHz):  {r.sibilance_4_9k_dbfs:.2f} dBFS "
        f"({r.sibilance_vs_1_4k_db:+.2f} dB vs 1–4 kHz | {r.sibilance_vs_total_db:+.2f} dB vs total)",
        f"1–4 kHz Voice Core:   {r.voice_1_4k_dbfs:.2f} dBFS",
    ]
    if r.band_gap_1_4k_db is not None:
        lines.append(
            f"Voice vs Bed Gap:     1–4 kHz = {r.band_gap_1_4k_db:+.2f} dB | "
            f"Full-band = {r.fullband_gap_db:+.3f} dB"
        )
    else:
        lines.append("Voice vs Bed Gap:     (pass `bed_audio` to measure 1–4 kHz & -0.400 dB gap)")
    lines.append(
        f"Pitch Drift ({r.notes_detected} notes): max = {r.pitch_drift_max_cents:.2f} cents | "
        f"median = {r.pitch_drift_median_cents:.2f} cents | "
        f"intra-note wobble = {r.pitch_stability_median_cents:.2f} cents"
    )
    for reason in r.verdict_reasons:
        lines.append(f"  - {reason}")
    return "\n".join(lines)


# =============================================================================
# 5. PROTOTYPE OF THE LIVING SEAM (Voice -> Forest Morph)
# =============================================================================

def living_seam_morph(
    voice_audio: np.ndarray,
    inst_audio: np.ndarray,
    fs: int = 48000,
    morph_duration_s: float = 1.5,
    target_pitch: Optional[Union[str, float]] = None,
    frame_period: float = 5.0,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    [PROTOTYPE] The Living Seam — Voice -> Forest Morph:
      Given a sustained vocal vowel ending (e.g. 'ah' on C4) and a flute or
      bowed-metal tone at the same pitch, cross-interpolates the log spectral
      envelope (`sp`) and aperiodicity (`ap`) from the voice timbre to the
      instrument timbre over `morph_duration_s` (1.5s), holding F0 locked at the
      exact same frequency (0.00 cents drift).

    Note: Analyzing the instrument with a locked F0 array allows WORLD's CheapTrick
    to extract clean harmonic envelopes even from breathy flutes or bowed metal.
    """
    v = _to_mono_float64(voice_audio)
    inst = _to_mono_float64(inst_audio)

    # 1) Analyze voice to find pitch and steady vowel-tail frames
    f0_v, sp_v, ap_v, _ = _analyze_world(v, fs, frame_period=frame_period)
    voiced_idx = np.where(f0_v > 0.0)[0]
    if len(voiced_idx) == 0:
        raise ValueError("No voiced pitch detected in `voice_audio` for Living Seam morph.")

    if target_pitch is not None:
        note_name, lock_hz = resolve_pitch_hz(target_pitch)
    else:
        # Lock to the steady tail pitch of the voice vowel
        tail_slice = voiced_idx[-min(20, len(voiced_idx)) :]
        lock_hz = float(np.median(f0_v[tail_slice]))
        note_name = str(librosa.hz_to_note(lock_hz, unicode=False))

    # Take the last steady voiced frames of the voice (averaged into a clean steady vowel target,
    # or cycled smoothly across the tail so natural vowel micro-life remains)
    tail_count = min(24, len(voiced_idx))
    v_tail_frames = voiced_idx[-tail_count:]
    sp_v_tail = np.maximum(sp_v[v_tail_frames], 1e-16)
    ap_v_tail = np.clip(ap_v[v_tail_frames], 0.02, 0.95)

    # 2) Analyze instrument forcing F0 = lock_hz so bowed metal/flute harmonics stay tracked cleanly
    t_inst = np.arange(0, len(inst) / fs, frame_period / 1000.0, dtype=np.float64)
    n_inst_frames = len(t_inst)
    f0_inst_locked = np.full(n_inst_frames, lock_hz, dtype=np.float64)
    sp_i = pw.cheaptrick(inst, f0_inst_locked, t_inst, fs)
    ap_i = pw.d4c(inst, f0_inst_locked, t_inst, fs)

    # Pick the middle 50% (steadiest sustain) of the instrument sample
    i_start = max(0, int(0.20 * n_inst_frames))
    i_end = max(i_start + 1, int(0.80 * n_inst_frames))
    sp_i_core = np.maximum(sp_i[i_start:i_end], 1e-16)
    ap_i_core = np.clip(ap_i[i_start:i_end], 0.02, 0.95)

    # 3) Build 1.5s morph grid with F0 strictly locked (0.00 cents drift)
    n_morph = max(4, int(round((morph_duration_s * 1000.0) / frame_period)))
    f0_morph = np.full(n_morph, lock_hz, dtype=np.float64)
    sp_morph = np.empty((n_morph, sp_v.shape[1]), dtype=np.float64)
    ap_morph = np.empty((n_morph, ap_v.shape[1]), dtype=np.float64)

    # Ping-pong indexing into voice tail and instrument core avoids loop clicks
    def _pingpong_index(step: int, length: int) -> int:
        if length <= 1:
            return 0
        period = 2 * (length - 1)
        m = step % period
        return m if m < length else period - m

    # Smooth cosine morph curve alpha: 0.0 (pure voice) -> 1.0 (pure instrument)
    alpha_curve = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, n_morph)))

    for k in range(n_morph):
        a = float(alpha_curve[k])
        vi = _pingpong_index(k, len(sp_v_tail))
        ii = _pingpong_index(k, len(sp_i_core))

        # Log-spectral interpolation moves formants smoothly into flute/steel resonances
        log_sp = (1.0 - a) * np.log(sp_v_tail[vi]) + a * np.log(sp_i_core[ii])
        sp_morph[k] = np.exp(log_sp)
        ap_morph[k] = (1.0 - a) * ap_v_tail[vi] + a * ap_i_core[ii]

    sp_morph = np.ascontiguousarray(np.maximum(sp_morph, 1e-16), dtype=np.float64)
    ap_morph = np.ascontiguousarray(np.clip(ap_morph, 1e-6, 1.0), dtype=np.float64)

    # 4) Synthesize the seamless morph
    seam_audio = pw.synthesize(f0_morph, sp_morph, ap_morph, fs, frame_period=frame_period)

    # Match peak/RMS gently to the input voice tail so there's no sudden jump
    v_tail_rms = float(np.sqrt(np.mean(v[-min(len(v), int(0.25 * fs)) :] ** 2) + 1e-18))
    seam_rms = float(np.sqrt(np.mean(seam_audio ** 2) + 1e-18))
    if seam_rms > 0.0:
        seam_audio = seam_audio * (v_tail_rms / seam_rms)
    seam_audio = np.clip(seam_audio, -0.98, 0.98)

    meta = {
        "prototype": True,
        "locked_note": note_name,
        "locked_f0_hz": round(lock_hz, 3),
        "pitch_drift_cents": 0.0,
        "morph_duration_s": round(len(seam_audio) / fs, 3),
        "morph_frames": n_morph,
    }
    return np.ascontiguousarray(seam_audio, dtype=np.float64), meta


# =============================================================================
# RUNNABLE SMOKE TEST (Synthetic C4 Vowel + Flute Tone + Sparse Bed)
# =============================================================================

# =============================================================================
# 6. HUMAN DIFFERENTIAL & v5c TILT + FOREST-AIR MASK (Append to song_singing_tools.py)
# =============================================================================

HUMAN_SINGING_BENCHMARKS: Dict[str, Any] = {
    "ap_0_3k": (0.01, 0.22),      # Modal: 0.01-0.08 | Breathy Grove: 0.08-0.22
    "ap_3_4k": (0.05, 0.38),      # Modal: 0.05-0.20 | Breathy Grove: 0.18-0.38
    "ap_4_8k": (0.10, 0.48),      # Modal: 0.10-0.28 | Breathy Grove: 0.25-0.48
    "ap_8plus_k": (0.45, 0.85),   # Natural glottal tilt leaves air above 8 kHz
    "spectral_flatness": (0.005, 0.075),  # Modal: 0.005-0.03 | Breathy: 0.025-0.075
    "hnr_world_db": (10.0, 22.0), # Full-band WORLD periodic/aperiodic dB on sustained vowel
    "sib_4_9_vs_1_4k_db": (-35.0, -20.0), # On open sustained vowels
}


def measure_am_depth_band(
    audio: np.ndarray, fs: int = 48000, mod_band_hz: Tuple[float, float] = (3.5, 6.0)
) -> Tuple[float, float]:
    """Measure peak modulation frequency (Hz) and normalized AM depth in 3.5–6.0 Hz."""
    x = _to_mono_float64(audio)
    hop = max(1, int(round(fs / 200.0)))  # 200 Hz envelope rate
    env_fs = fs / hop
    n_frames = len(x) // hop
    if n_frames < 32:
        return 0.0, 0.0
    frames = x[: n_frames * hop].reshape(n_frames, hop)
    env = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-18)
    mean_env = float(np.mean(env) + 1e-12)
    ac = env - mean_env
    freqs = np.fft.rfftfreq(len(ac), d=1.0 / env_fs)
    mag = (2.0 / len(ac)) * np.abs(np.fft.rfft(ac * np.hanning(len(ac)))) * 2.0
    mask = (freqs >= mod_band_hz[0]) & (freqs <= mod_band_hz[1])
    if not np.any(mask):
        return 0.0, 0.0
    sub_idx = int(np.argmax(mag[mask]))
    peak_hz = float(freqs[mask][sub_idx])
    depth = float(mag[mask][sub_idx] / mean_env)
    return round(peak_hz, 2), round(depth, 4)


def compare_human_differential(
    audio: np.ndarray, fs: int = 48000, label: str = "v5c", bed_audio: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Compare any stem against real human singing benchmarks across bands, HNR, flatness, and AM."""
    x = _to_mono_float64(audio)
    f0, sp, ap, _ = _analyze_world(x, fs)
    r = voice_health_report(audio=x, fs=fs, f0=f0, sp=sp, ap=ap, bed_audio=bed_audio)

    voiced = f0 > 0.0
    if np.any(voiced):
        per_e = float(np.sum((1.0 - np.clip(ap[voiced], 0.0, 0.9999) ** 2) * sp[voiced]))
        noi_e = float(np.sum((np.clip(ap[voiced], 1e-6, 1.0) ** 2) * sp[voiced]))
        world_hnr_db = round(10.0 * np.log10(max(per_e, 1e-18) / max(noi_e, 1e-18)), 2)
    else:
        world_hnr_db = 0.0

    flatness = round(float(np.median(librosa.feature.spectral_flatness(y=x))), 4)
    am_hz, am_depth = measure_am_depth_band(x, fs=fs, mod_band_hz=(3.5, 6.0))

    diff = {
        "variant": label,
        "ap_by_band": r.aperiodicity_by_band,
        "ap_4_8k_vs_breathy_human_max(0.48)": round(r.aperiodicity_by_band["4-8 kHz"] - 0.48, 4),
        "world_hnr_db": world_hnr_db,
        "spectral_flatness": flatness,
        "flatness_vs_breathy_human_max(0.075)": round(flatness - 0.075, 4),
        "sib_4_9_vs_1_4k_db": r.sibilance_vs_1_4k_db,
        "am_peak_hz": am_hz,
        "am_depth_3_5_6hz": am_depth,
        "verdict": r.verdict,
    }
    return diff


def apply_vocal_tilt_and_forest_air(
    v5c_vocal: np.ndarray,
    fs: int = 48000,
    tilt_cutoff_hz: float = 3600.0,
    tilt_attenuation_db: float = -4.0,
    air_band_hz: Tuple[float, float] = (4800.0, 9200.0),
    air_offset_below_vocal_5_9k_db: float = -3.0,
    seed: int = 96,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Non-electric alternative to more AP stripping (for v5c):
      1. Applies a gentle vocal-tract spectral tilt above 3.6 kHz (reduces BOTH
         4-8 kHz hiss and electric harmonic buzz together without shifting AP).
      2. Generates a continuous stereo 5-9 kHz Forest-Air mask calibrated below
         v5c's own 5-9 kHz floor, leaving 1-4 kHz 100% open.
    Returns: (tilted_dry_vocal_1d, stereo_forest_air_2d)
    """
    x = _to_mono_float64(v5c_vocal)
    # 1) Gentle shelf-like rolloff above 3.6 kHz (zero-phase split to avoid comb artifacts)
    sos_split = signal.butter(2, tilt_cutoff_hz, btype="lowpass", fs=fs, output="sos")
    low = signal.sosfiltfilt(sos_split, x)
    high = x - low
    tilted_vocal = np.ascontiguousarray(low + high * (10.0 ** (tilt_attenuation_db / 20.0)), dtype=np.float64)

    # Measure tilted vocal's 5-9 kHz active floor for calibration
    v_5_9_db = _band_rms_db(tilted_vocal, fs, 5000.0, 9000.0)
    target_air_db = v_5_9_db + air_offset_below_vocal_5_9k_db

    # 2) Stereo decorrelated pink-ish 5-9 kHz forest-air bed with slow 0.15 Hz breeze
    rng = np.random.default_rng(seed)
    n = len(x)
    t_sec = np.arange(n, dtype=np.float64) / fs
    sos_pink = signal.butter(1, 1500.0, btype="lowpass", fs=fs, output="sos")  # ~ -3 to -6 dB/oct tilt
    sos_bp = signal.butter(4, [air_band_hz[0], min(air_band_hz[1], 0.45 * fs)], btype="bandpass", fs=fs, output="sos")

    channels = []
    for ch in range(2):
        w = rng.normal(0.0, 1.0, size=n)
        pink = signal.sosfilt(sos_pink, w)
        air = signal.sosfilt(sos_bp, pink)
        # Slow organic breeze (0.15 Hz, different phase per ear)
        breeze = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.15 * t_sec + ch * 1.7)
        air *= breeze
        cur_db = _band_rms_db(air, fs, 5000.0, 9000.0)
        air *= 10.0 ** ((target_air_db - cur_db) / 20.0)
        channels.append(air)

    stereo_air = np.column_stack(channels)
    # 1.5s smooth fade-in / fade-out so air breathes naturally
    fade_n = min(int(1.5 * fs), n // 4)
    if fade_n > 1:
        ramp = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fade_n)))
        stereo_air[:fade_n] *= ramp[:, None]
        stereo_air[-fade_n:] *= ramp[::-1, None]

    return tilted_vocal, np.ascontiguousarray(stereo_air, dtype=np.float64)


# ---------------------------------------------------------------------------
# Section 7 — Surgical 4.6 Hz tremor softener (Gemini, Jesse round, Dec 5, 2026)
#
# Gemini heard the Jesse files herself and confirmed our diagnosis dead-on:
# v6 over-darkened 4-8 kHz by 6-9 dB and crushed flatness to 0.061 (3x
# narrower/flatter than Jesse), while the 4.6 Hz tremor (0.214) stayed
# behind — and stood out even clearer without upper air around it.
# Her fix: soften ONLY the 3.5-6.0 Hz tremor ripple in log-envelope space,
# leaving 0-2.5 Hz word/phrase dynamics and >6 Hz consonant attacks 100%
# untouched. Zero timing shift, zero top-end darkening. AM 0.214 settles
# down toward Jesse's 0.11. Use INSTEAD of a general optical leveler for
# the tremor — the leveler is a blunt dynamics tool; this is surgical.
# Her bet: ap 0.55-0.60 + tilt -2 dB + soften_am_tremor(reduction=0.55)
# lands in Jesse's pocket (HF -17 dB, flatness ~0.16-0.20, AM ~0.11).
# ---------------------------------------------------------------------------
def soften_am_tremor(
    vocal_audio: np.ndarray,
    fs: int = 48000,
    tremor_band_hz: Tuple[float, float] = (3.5, 6.0),
    reduction: float = 0.55,          # 0.55 trims ~0.214 AM depth down toward ~0.11
    max_gain_db: float = 3.0,
    active_thresh_db: float = -38.0,
) -> np.ndarray:
    """
    Softens a 4.6 Hz syllable/tremor AM peak WITHOUT shifting word timing
    and WITHOUT darkening or flattening 4-8 kHz top end.
    Works in log-envelope space at a numerically stable 200 Hz control rate.
    """
    x = _to_mono_float64(vocal_audio)
    n = len(x)
    env_fs = 200.0
    hop = max(1, int(round(fs / env_fs)))
    n_blocks = n // hop
    if n_blocks < 32:
        return x.copy()

    # 1) Block RMS envelope at 200 Hz, lightly smoothed (<14 Hz)
    trimmed = x[: n_blocks * hop].reshape(n_blocks, hop)
    env = np.sqrt(np.mean(trimmed ** 2, axis=1) + 1e-18)
    sos_smooth = signal.butter(2, 14.0, btype='lowpass', fs=env_fs, output='sos')
    env_smooth = np.maximum(signal.sosfiltfilt(sos_smooth, env), 1e-9)

    # 2) Active vocal gate so silences / breaths aren't pumped
    peak_env = float(np.max(env_smooth))
    thresh_amp = peak_env * (10.0 ** (active_thresh_db / 20.0))
    active = (env_smooth > thresh_amp).astype(np.float64)
    sos_gate = signal.butter(1, 5.0, btype='lowpass', fs=env_fs, output='sos')
    gate = np.clip(signal.sosfiltfilt(sos_gate, active), 0.0, 1.0)

    # 3) Isolate ONLY the 3.5-6.0 Hz tremor ripple in log-amplitude space
    log_env = np.log(env_smooth)
    sos_bp = signal.butter(
        2, [tremor_band_hz[0], tremor_band_hz[1]], btype='bandpass', fs=env_fs, output='sos'
    )
    ripple = signal.sosfiltfilt(sos_bp, log_env)

    # 4) Cancel `reduction` fraction of the tremor ripple, bounded to +/- max_gain_db
    max_log = max_gain_db * np.log(10.0) / 20.0
    corr_log = np.clip(-reduction * ripple * gate, -max_log, max_log)
    gain_blocks = np.exp(corr_log)

    # 5) Interpolate smooth gain curve back to 48 kHz sample grid
    t_blocks = (np.arange(n_blocks, dtype=np.float64) + 0.5) * hop
    t_samples = np.arange(n, dtype=np.float64)
    gain_full = np.interp(t_samples, t_blocks, gain_blocks)
    return np.ascontiguousarray(x * gain_full, dtype=np.float64)


if __name__ == "__main__":
    FS = 48000
    print("--- 1. Human Voice Frequency Map (C4) ---")
    profile = inspect_note_voice_map("C4")
    for line in profile.watch_notes:
        print(" ", line)

    # Build a 2.0s synthetic C4 vowel with simulated 4–8 kHz 0.83 hiss
    rng = np.random.default_rng(42)
    t = np.arange(int(2.0 * FS)) / FS
    c4_hz = profile.fundamental_hz
    voice_clean = (
        0.35 * np.sin(2 * np.pi * c4_hz * t)
        + 0.25 * np.sin(2 * np.pi * 2 * c4_hz * t)
        + 0.18 * np.sin(2 * np.pi * 3 * c4_hz * t)  # ~785 Hz (F1)
        + 0.12 * np.sin(2 * np.pi * 5 * c4_hz * t)  # ~1308 Hz (F2)
        + 0.08 * np.sin(2 * np.pi * 10 * c4_hz * t) # ~2616 Hz (singer's formant)
    )
    # Inject 4–8 kHz continuous noise to mimic WORLD 0.83 aperiodicity
    raw_noise = rng.normal(0.0, 1.0, size=len(t))
    sos_hiss = signal.butter(4, [4000.0, 8000.0], btype="bandpass", fs=FS, output="sos")
    hiss_4_8k = signal.sosfilt(sos_hiss, raw_noise) * 0.14
    voice_hissy = 0.35 * (voice_clean + hiss_4_8k)

    # Sparse F-minor sub + warm air bed (with 1–4 kHz open)
    bed_sig = 0.32 * np.sin(2 * np.pi * 87.31 * t) + 0.08 * np.sin(2 * np.pi * 174.61 * t)

    print("\n--- 4a. Voice-Health Report (BEFORE Fix B) ---")
    f0_raw, sp_raw, ap_raw, _ = _analyze_world(voice_hissy, FS)
    r_before = voice_health_report(audio=voice_hissy, fs=FS, f0=f0_raw, sp=sp_raw, ap=ap_raw, bed_audio=bed_sig)
    print(format_voice_health_report(r_before))

    print("\n--- 2. Band-Selective WORLD Clamping (Fix B) ---")
    sp_fixed, ap_fixed, clamp_stats = clamp_world_aperiodicity(
        f0_raw, sp_raw, ap_raw, fs=FS, high_ap_ceiling=0.35, sp_dip_db=-3.0
    )
    print("  Clamp stats:", clamp_stats)
    voice_fixed = pw.synthesize(f0_raw, sp_fixed, ap_fixed, FS, frame_period=5.0)

    print("\n--- 4b. Voice-Health Report (AFTER Fix B) ---")
    r_after = voice_health_report(audio=voice_fixed, fs=FS, f0=f0_raw, sp=sp_fixed, ap=ap_fixed, bed_audio=bed_sig)
    print(format_voice_health_report(r_after))

    print("\n--- 3. RE-201 Echo-Send Filter (Fix A) ---")
    echo_send = build_echo_send(voice_fixed, fs=FS, lowpass_hz=2800.0)
    print(
        f"  Dry 4–9 kHz: {_band_rms_db(voice_fixed, FS, 4000, 9000):.2f} dBFS | "
        f"Echo Send 4–9 kHz: {_band_rms_db(echo_send, FS, 4000, 9000):.2f} dBFS"
    )

    print("\n--- 5. Living Seam Prototype (C4 Voice -> C4 Flute Morph) ---")
    flute_c4 = 0.35 * (
        np.sin(2 * np.pi * c4_hz * t)
        + 0.14 * np.sin(2 * np.pi * 2 * c4_hz * t)
        + 0.04 * np.sin(2 * np.pi * 3 * c4_hz * t)
    )
    seam_wav, seam_meta = living_seam_morph(
        voice_fixed, flute_c4, fs=FS, morph_duration_s=1.5, target_pitch="C4"
    )
    print("  Living Seam meta:", seam_meta)
    # Optional quick export check (uncomment locally when ready):
    # sf.write("living_seam_c4_test.wav", seam_wav, FS)

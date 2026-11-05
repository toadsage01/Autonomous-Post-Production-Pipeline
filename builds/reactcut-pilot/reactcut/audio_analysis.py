"""
Tier 1a — Audio analysis (deterministic, GPU-free).

Extracts speech activity from the raw file's audio track using:
  * ffmpeg -> 16 kHz mono PCM -> numpy
  * RMS energy per window (default 50 ms)
  * adaptive noise-floor estimation (low percentile of RMS)
  * speech mask with hysteresis + minimum speech/silence durations

Optional Tier-2 hook: if WhisperX (or another word-timestamp ASR) is
available on the rig, `word_boundaries()` snaps cut edges to words.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass, field

import numpy as np


@dataclass
class AudioConfig:
    sample_rate: int = 16_000
    window_ms: int = 50            # RMS window
    floor_percentile: float = 10.0 # noise floor = low percentile of RMS
    floor_multiplier: float = 4.0  # speech threshold = floor * multiplier
    min_snr_db: float = 10.0       # absolute floor: 10 dB above noise floor
    min_speech_ms: int = 220       # ignore blips shorter than this
    min_silence_ms: int = 700      # silences shorter than this are not "dead"
    edge_guard_ms: int = 60        # ignore edge windows at file start/end


@dataclass
class AudioResult:
    duration: float                       # seconds
    times: np.ndarray                     # window center times (s)
    rms_db: np.ndarray                    # RMS in dBFS per window
    speech_mask: np.ndarray               # bool per window
    speech_ratio: float                   # fraction of file with speech
    noise_floor_db: float
    threshold_db: float
    speech_segments: list = field(default_factory=list)  # [(start,end)] seconds


def decode_pcm(path: str, cfg: AudioConfig) -> np.ndarray:
    """Decode any media file's first audio track to mono float32 PCM."""
    cmd = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        "-i", path, "-map", "0:a:0",
        "-ac", "1", "-ar", str(cfg.sample_rate),
        "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def analyze_audio(path: str, cfg: AudioConfig | None = None) -> AudioResult:
    cfg = cfg or AudioConfig()
    pcm = decode_pcm(path, cfg)
    if pcm.size == 0:
        raise RuntimeError(f"No audio stream found in {path}")

    hop = max(1, int(cfg.sample_rate * cfg.window_ms / 1000))
    n_win = pcm.size // hop
    if n_win < 4:
        raise RuntimeError("Audio too short to analyze")
    frames = pcm[: n_win * hop].reshape(n_win, hop)
    rms = np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1)) + 1e-12

    eps = 1e-12
    rms_db = 20.0 * np.log10(rms + eps)

    # --- adaptive noise floor & speech threshold -------------------------
    floor_db = float(np.percentile(rms_db, cfg.floor_percentile))
    # Cap the floor at -60 dBFS so pure-digital-silence files don't collapse
    floor_db = max(floor_db, -60.0)
    threshold_db = max(floor_db + cfg.min_snr_db,
                       floor_db + 20.0 * np.log10(cfg.floor_multiplier))
    threshold_db = min(threshold_db, -25.0)  # never call loud room "speech"

    speech = rms_db > threshold_db

    # --- hysteresis-ish cleanup: enforce min durations -------------------
    w = cfg.window_ms / 1000.0
    speech = _enforce_min_true(speech, cfg.min_speech_ms / 1000.0 / w)
    speech = _enforce_min_false(speech, cfg.min_silence_ms / 1000.0 / w)

    # drop tiny islands near file edges (codec padding)
    guard = int(cfg.edge_guard_ms / cfg.window_ms)
    if guard:
        speech[:guard] = speech[guard] if speech.size else False
        speech[-guard:] = speech[-guard - 1] if speech.size > guard else False

    times = (np.arange(n_win) + 0.5) * w
    duration = pcm.size / cfg.sample_rate

    segments = _mask_to_segments(speech, times, w)

    return AudioResult(
        duration=duration,
        times=times,
        rms_db=rms_db,
        speech_mask=speech,
        speech_ratio=float(speech.mean()) if speech.size else 0.0,
        noise_floor_db=floor_db,
        threshold_db=threshold_db,
        speech_segments=segments,
    )


def _enforce_min_true(mask: np.ndarray, min_windows: float) -> np.ndarray:
    """Remove True islands shorter than min_windows."""
    out = mask.copy()
    i = 0
    while i < out.size:
        if out[i]:
            j = i
            while j < out.size and out[j]:
                j += 1
            if (j - i) < min_windows:
                out[i:j] = False
            i = j
        else:
            i += 1
    return out


def _enforce_min_false(mask: np.ndarray, min_windows: float) -> np.ndarray:
    """Fill False gaps shorter than min_windows (bridges)."""
    out = mask.copy()
    i = 0
    while i < out.size:
        if not out[i]:
            j = i
            while j < out.size and not out[j]:
                j += 1
            if (j - i) < min_windows:
                out[i:j] = True
            i = j
        else:
            i += 1
    return out


def _mask_to_segments(mask: np.ndarray, times: np.ndarray, w: float):
    segs = []
    i = 0
    while i < mask.size:
        if mask[i]:
            j = i
            while j < mask.size and mask[j]:
                j += 1
            segs.append((float(times[i] - w / 2), float(times[j - 1] + w / 2)))
            i = j
        else:
            i += 1
    return segs


# --------------------------------------------------------------------------
# Tier-2 hook: word-level timestamps (activates when WhisperX is installed
# on the automation rig; silently skipped otherwise).
# --------------------------------------------------------------------------

def word_boundaries(path: str) -> list | None:
    """Return [(word, start, end), ...] via WhisperX if available."""
    try:
        import whisperx  # noqa: F401
    except Exception:
        return None
    try:
        import whisperx  # real import path on rig
        device = "cuda"
        batch_size = 16
        compute_type = "float16"
        model = whisperx.load_model("large-v3", device, compute_type=compute_type)
        audio = whisperx.load_audio(path)
        trans = model.transcribe(audio, batch_size=batch_size)
        align_model, meta = whisperx.load_align_model(trans["language"], device)
        aligned = whisperx.align(trans["segments"], align_model, meta, audio, device)
        return [
            {"word": w["word"], "start": w["start"], "end": w["end"]}
            for w in aligned.get("word_segments", [])
        ]
    except Exception as exc:  # pragma: no cover
        print(f"[reactcut] whisperx hook failed: {exc}")
        return None

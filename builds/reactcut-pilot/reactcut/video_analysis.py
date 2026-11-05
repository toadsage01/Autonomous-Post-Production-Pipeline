"""
Tier 1b — Video analysis (deterministic, CPU / OpenCV).

Samples the raw video at a low rate (default 4 fps) and small width
(default 320 px) — full-resolution frames are unnecessary for motion /
freeze / black detection, which keeps a 4-hour raw scannable in minutes
on CPU alone (GPU tiers plug in later via llm_hooks).

Layout-aware: reaction raws are typically a movie pane + reactor facecam
(PiP / split screen). Motion is scored per region so the fusion layer can
apply editorial rules:
    * cinema pane moving  + reactor silent  -> KEEP (watching action)
    * facecam moving      + reactor silent  -> KEEP (silent visual reaction)
    * both static / black + reactor silent  -> TRIM (dead stretch)
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class Layout:
    """Regions as fractions (x, y, w, h) of frame size."""
    movie: tuple = (0.0, 0.0, 0.70, 1.0)   # left 70% pane
    face: tuple = (0.70, 0.15, 0.30, 0.70) # right PiP box


@dataclass
class VideoConfig:
    sample_fps: float = 4.0     # analysis sampling rate
    width: int = 320            # analysis resolution
    black_level: int = 16       # pixel value below which = "black"
    black_ratio_thresh: float = 0.90


@dataclass
class VideoResult:
    duration: float
    fps: float
    times: np.ndarray           # sampled frame times (s)
    movie_motion: np.ndarray    # normalized motion score per sample
    face_motion: np.ndarray
    full_motion: np.ndarray
    black_ratio: np.ndarray     # fraction of near-black pixels per sample
    frame_w: int
    frame_h: int


def analyze_video(path: str, layout: Layout | None = None,
                  cfg: VideoConfig | None = None) -> VideoResult:
    layout = layout or Layout()
    cfg = cfg or VideoConfig()

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {path}")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = (n_frames / src_fps) if (n_frames and src_fps) else 0.0

    step = max(1, int(round(src_fps / cfg.sample_fps)))
    times, movie_m, face_m, full_m, blacks = [], [], [], [], []

    prev_movie = prev_face = prev_full = None

    idx = 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if idx % step == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            t = idx / src_fps

            h, w = frame.shape[:2]
            scale = cfg.width / float(w)
            small = cv2.resize(frame, (cfg.width, max(1, int(round(h * scale)))))
            # blur suppresses sensor noise so 'static' stays static
            gray = cv2.GaussianBlur(
                cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
            gh, gw = gray.shape

            def crop(rect):
                x = int(rect[0] * gw); y = int(rect[1] * gh)
                cw = max(2, int(rect[2] * gw)); ch = max(2, int(rect[3] * gh))
                return gray[y:y + ch, x:x + cw]

            m_patch, f_patch, full = crop(layout.movie), crop(layout.face), gray

            # black detection scoped to the movie pane (the dominant content
            # region) — PiP letterboxing around the facecam must not read as
            # 'black screen'
            black = float((m_patch < cfg.black_level).mean())

            def diff(cur, prev):
                if prev is None or cur.shape != prev.shape:
                    return 0.0
                d = cv2.absdiff(cur, prev).mean() / 255.0
                # normalize by area so region size doesn't bias the score
                return float(min(1.0, d * 12.0))

            movie_m.append(diff(m_patch, prev_movie))
            face_m.append(diff(f_patch, prev_face))
            full_m.append(diff(full, prev_full))
            blacks.append(black)
            times.append(t)

            prev_movie, prev_face, prev_full = m_patch, f_patch, full
        idx += 1

    cap.release()

    if not times:
        raise RuntimeError("No frames sampled — is this a valid video file?")
    if duration <= 0:
        duration = times[-1] + 1.0 / src_fps

    return VideoResult(
        duration=float(duration),
        fps=float(src_fps),
        times=np.asarray(times, dtype=float),
        movie_motion=np.asarray(movie_m),
        face_motion=np.asarray(face_m),
        full_motion=np.asarray(full_m),
        black_ratio=np.asarray(blacks),
        frame_w=int(w),
        frame_h=int(h),
    )


def resample_to_seconds(vr: VideoResult, bin_sec: float = 1.0):
    """Aggregate sampled scores into uniform per-second bins (max pooling
    inside each bin — a single strong motion spike protects the second)."""
    n_bins = max(1, int(np.ceil(vr.duration / bin_sec)))
    out_t = (np.arange(n_bins) + 0.5) * bin_sec

    def pool(arr):
        binned = np.zeros(n_bins)
        idx = np.clip((vr.times / bin_sec).astype(int), 0, n_bins - 1)
        for t_i, v in zip(idx, arr):
            binned[t_i] = max(binned[t_i], v)
        return binned

    return (
        out_t,
        pool(vr.movie_motion),
        pool(vr.face_motion),
        pool(vr.full_motion),
        pool(vr.black_ratio),
    )

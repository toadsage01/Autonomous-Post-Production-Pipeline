"""
Synthetic reaction-video generator for pipeline validation.

Builds a 60s "reaction raw" that mimics real client footage structure:
  * left 70%  — movie pane (animated content / frozen / black)
  * right 30% — facecam PiP (jiggling circle "reactor" / static)
  * audio     — speech-like bursts with silence gaps + noise floor

Ground truth (what the pipeline SHOULD find):
   0-8s   talking + motion           -> KEEP
   8-14s  silent + all static        -> TRIM (dead stretch)
  14-20s  silent + movie action      -> KEEP (cinema protection)
  20-26s  talking + low motion       -> KEEP
  26-32s  silent + all static        -> TRIM (dead stretch)
  32-38s  black screen + silent      -> TRIM (dead filler)
  38-48s  talking + motion           -> KEEP
  48-54s  silent + facecam moving    -> KEEP (silent visual reaction)
  54-60s  talking                    -> KEEP
"""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 640, 360, 25
SR = 44_100
DUR = 60

MOVIE = (0, 0, int(W * 0.70), H)                       # x,y,w,h
FACE = (int(W * 0.72), int(H * 0.18), int(W * 0.26), int(H * 0.64))


def speech_envelope(t: float) -> float:
    """Syllable-like amplitude bursts; 1 while 'talking' phases active."""
    talking = (0 <= t < 8) or (20 <= t < 26) or (38 <= t < 48) or (54 <= t < 60)
    if not talking:
        return 0.0
    # syllables ~4 Hz
    s = 0.5 + 0.5 * np.sin(2 * np.pi * 4.0 * t)
    return 0.35 + 0.65 * s


def make_audio(path: str):
    n = int(SR * DUR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, n)

    # band-limit the "voice" to 300-3400 Hz-ish via simple filtering
    voice = noise.copy()
    for _ in range(2):
        voice = np.convolve(voice, np.ones(9) / 9, mode="same") * 3.2
    env = np.array([speech_envelope(x) for x in t])
    sig = voice * env

    # ambient noise floor everywhere (room tone) at ~ -52 dBFS
    floor = rng.normal(0, 0.0022, n)
    mix = sig + floor
    mix = np.clip(mix, -0.98, 0.98)
    pcm = (mix * 32767).astype(np.int16)

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def make_video(path: str):
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    vw = cv2.VideoWriter(str(path), fourcc, FPS, (W, H))
    rng = np.random.default_rng(11)

    mx, my, mw, mh = MOVIE
    fx, fy, fw, fh = FACE
    movie_frame = rng.uniform(20, 200, (mh, mw, 3)).astype(np.float64)
    face_cx, face_cy = fx + fw / 2, fy + fh / 2

    n = DUR * FPS
    for i in range(n):
        t = i / FPS
        frame = np.zeros((H, W, 3), np.uint8)

        # ---- movie pane (schedule == documented ground truth) ----------
        # active: 0-8, 14-20, 38-48 | frozen: 8-14, 20-32 | black: 32-38
        movie_active = (0 <= t < 8) or (14 <= t < 20) or (38 <= t < 48)
        black = 32 <= t < 38
        if black:
            patch = np.zeros((mh, mw, 3), np.uint8)
        elif movie_active:
            # shifting colored bands = "action"
            offs = (t * 90) % mw
            grad = np.linspace(0, 1, mw)
            band = 0.5 + 0.5 * np.sin(2 * np.pi * (grad - offs / mw) * 3)
            col = np.stack([band * 200 + 30,
                            (1 - band) * 160 + 40,
                            band * 90 + 60], axis=-1)
            patch = np.repeat(col[None, :, :], mh, axis=0).astype(np.uint8)
            patch = cv2.GaussianBlur(patch, (5, 5), 0)
        else:
            # frozen / paused playback
            patch = movie_frame.astype(np.uint8).copy()

        frame[my:my + mh, mx:mx + mw] = patch

        # ---- facecam PiP --------------------------------------------
        face_active = (38 <= t < 54) or (0 <= t < 8)
        cx = face_cx + (np.sin(t * 6.1) * 14 if face_active else 0)
        cy = face_cy + (np.cos(t * 4.7) * 10 if face_active else 0)
        cv2.rectangle(frame, (fx - 4, fy - 4), (fx + fw + 4, fy + fh + 4),
                      (200, 200, 210), 2)
        cv2.circle(frame, (int(cx), int(cy)), 26, (90, 170, 240), -1)
        cv2.circle(frame, (int(cx - 9), int(cy - 6)), 5, (255, 255, 255), -1)
        cv2.circle(frame, (int(cx + 9), int(cy - 6)), 5, (255, 255, 255), -1)
        cv2.circle(frame, (int(cx), int(cy + 8)), 7, (60, 60, 200), -1)

        # subtle camera noise so "static" isn't bit-identical
        noise = rng.integers(0, 6, (H, W)).astype(np.int16)
        frame = np.clip(frame.astype(np.int16) + noise[:, :, None], 0, 255
                        ).astype(np.uint8)
        vw.write(frame)
    vw.release()


def main(out_dir: str = "test_output"):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    vid = out / "reaction_test_silent.mp4"
    aud = out / "reaction_test_audio.wav"
    final = out / "reaction_test_raw.mp4"

    print("[demo] rendering synthetic reaction raw ...")
    make_video(str(vid))
    make_audio(str(aud))

    print("[demo] muxing video + audio ...")
    subprocess.run(
        ["ffmpeg", "-y", "-nostdin", "-loglevel", "error",
         "-i", str(vid), "-i", str(aud),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
         "-c:a", "aac", "-b:a", "128k", "-shortest", str(final)],
        check=True)
    vid.unlink()
    aud.unlink()
    print(f"[demo] wrote {final}")
    return str(final)


if __name__ == "__main__":
    main()

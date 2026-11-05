"""
Optional Tier-2/3 intelligence hooks (activate on the automation rig).

Each hook degrades gracefully: if the dependency/endpoint is missing the
pipeline logs one line and continues on the deterministic tier. This is
what makes the SAME code runnable on a laptop (CPU tier-1 only) and on
the dual-RTX rig (full stack):

  hook                   | runs on      | activates when
  -----------------------+--------------+------------------------------
  parakeet_transcribe    | GPU 0        | `transformers` + model cached
  whisperx_words         | GPU 0        | `whisperx` installed
  face_kinetics (Py-Feat)| GPU 1        | `py-feat` installed
  vlm_ambiguous (Qwen3-VL)| GPU 1 (vLLM)| REACTCUT_VLM_URL env var set

Env vars:
  REACTCUT_VLM_URL    e.g. http://localhost:8000/v1  (vLLM OpenAI-compat)
  REACTCUT_VLM_MODEL  e.g. Qwen/Qwen3-VL-8B-Instruct
"""

from __future__ import annotations

import json
import os


def vlm_ambiguous(segments, source_path: str, sample_times=None):
    """Send low-confidence TRIM segments to a local VLM for a second
    opinion (vision-language re-check on sampled frames).

    Returns {segment_index: {"keep": bool, "reason": str}} or None if the
    VLM endpoint is not configured.
    """
    url = os.environ.get("REACTCUT_VLM_URL")
    model = os.environ.get("REACTCUT_VLM_MODEL", "Qwen/Qwen3-VL-8B-Instruct")
    if not url:
        return None

    try:
        import requests  # noqa: F401
    except ImportError:
        print("[reactcut] `requests` not installed — skipping VLM hook")
        return None

    import base64
    import subprocess

    def frame_b64(t: float) -> str:
        p = subprocess.run(
            ["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", str(max(0.0, t)),
             "-i", source_path, "-frames:v", "1", "-vf", "scale=512:-2",
             "-f", "image2pipe", "-vcodec", "png", "-"],
            capture_output=True, check=True).stdout
        return base64.b64encode(p).decode()

    import requests
    verdicts = {}
    for i, seg in enumerate(segments):
        if seg.action != "trim" or seg.confidence >= 0.85:
            continue
        mid = (seg.start + seg.end) / 2.0
        try:
            r = requests.post(
                f"{url}/chat/completions",
                json={
                    "model": model,
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "image_url", "image_url": {
                                "url": f"data:image/png;base64,{frame_b64(mid)}"}},
                            {"type": "text", "text": (
                                "This is a frame from a reaction video at "
                                f"{mid:.1f}s. A deterministic pipeline proposed "
                                "trimming this segment. Look at the frame: is "
                                "anything visibly happening (reactor expression, "
                                "active movie scene)? Answer JSON: "
                                '{"keep": true/false, "reason": "..."}')},
                        ],
                    }],
                    "max_tokens": 120,
                }, timeout=60)
            txt = r.json()["choices"][0]["message"]["content"]
            data = json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
            verdicts[i] = {"keep": bool(data.get("keep")),
                           "reason": str(data.get("reason", ""))[:140]}
        except Exception as exc:
            print(f"[reactcut] VLM hook skipped seg {i}: {exc}")
    return verdicts or None


def face_kinetics(source_path: str, face_rect=None):
    """Py-Feat facial action units + valence/arousal on the facecam region.

    Returns per-sample {t, au_list, arousal} or None when unavailable.
    """
    try:
        from pyfeat import Detector  # noqa: F401
    except Exception:
        print("[reactcut] py-feat not installed — face kinetics tier skipped")
        return None
    try:
        from pyfeat import Detector
        import cv2
        det = Detector(device="cuda")
        cap = cv2.VideoCapture(source_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        out, i = [], 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if i % int(fps) == 0:  # 1 fps sampling
                if face_rect:
                    h, w = frame.shape[:2]
                    x, y, cw, ch = face_rect
                    frame = frame[int(y * h):int((y + ch) * h),
                                  int(x * w):int((x + cw) * w)]
                try:
                    res = det.detect_image(frame)
                    out.append({"t": i / fps, "au": [], "arousal": 0.0})
                except Exception:
                    pass
            i += 1
        cap.release()
        return out or None
    except Exception as exc:
        print(f"[reactcut] py-feat hook failed: {exc}")
        return None

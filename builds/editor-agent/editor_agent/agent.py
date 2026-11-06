"""Arbitration tier: a Claude agent decides the segments reactcut is unsure about.

The agent sees reactcut's segments (text) and, when frames are allowed, a
low-res contact sheet per reviewed segment. It returns keep/trim decisions;
a deterministic guard rejects any decision that would cut detected speech.
Segments above the review threshold never reach the model.
"""
from __future__ import annotations

import base64
import json
import subprocess

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    create_sdk_mcp_server,
    query,
    tool,
)

SYSTEM = """You review proposals from a deterministic dead-stretch detector for a raw reaction video.
Editors remove silence, dead air and featureless stretches before real editing begins.
Cutting a genuine reaction moment costs far more than leaving a dull stretch in, so when unsure, keep.
Segments with review=true need your decision; all others are fixed.
Frame layout: movie pane on the left, reactor facecam on the right.
Use view_segment to look before deciding when it is available.
If a Style Card for the editor is given, follow its preferences.
Send every reviewed decision in one submit_decisions call and fix any rejections it returns.
Finish with at most three sentences on what you changed and why."""

DECISIONS_SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "action": {"type": "string", "enum": ["keep", "trim"]},
                    "reason": {"type": "string"},
                },
                "required": ["index", "action", "reason"],
            },
        }
    },
    "required": ["decisions"],
}


def contact_sheet(source: str, start: float, end: float, n: int = 6) -> tuple[str, list[float]]:
    """n evenly spaced frames tiled 3 x 2 at 320 px wide, as base64 PNG."""
    dur = max(end - start, 0.2)
    png = subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", source,
         "-vf", f"fps={n / dur:.6f},scale=320:-2,tile=3x2", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True, check=True,
    ).stdout
    times = [round(start + (k + 0.5) * dur / n, 2) for k in range(n)]
    return base64.b64encode(png).decode(), times


def guard(rows: list[dict], decisions: list[dict]) -> tuple[dict[int, dict], list[str]]:
    """Accept only decisions on reviewed segments that never trim detected speech."""
    by_index = {r["index"]: r for r in rows}
    ok, errors = {}, []
    for d in decisions:
        r = by_index.get(d["index"])
        if r is None or not r["review"]:
            errors.append(f"segment {d['index']} is not under review")
        elif d["action"] == "trim" and r["signals"].get("speech"):
            errors.append(f"segment {d['index']} contains reactor speech and cannot be trimmed")
        else:
            ok[d["index"]] = d
    return ok, errors


async def arbitrate(source: str, rows: list[dict], *, style_card: str | None = None,
                    frames: bool = True, max_turns: int = 16) -> dict:
    review = [r for r in rows if r["review"]]
    if not review:
        return {"decisions": {}, "skipped": "no segments under review", "log": [], "result": None}

    state: dict = {"decisions": {}, "rejections": []}

    @tool("list_segments", "Detector segments with confidence, reasons, signals and review flag.", {})
    async def list_segments(_args):
        return {"content": [{"type": "text", "text": json.dumps(rows)}]}

    @tool("view_segment", "Contact sheet of 6 frames across a segment. Arg: index.",
          {"type": "object", "properties": {"index": {"type": "integer"}}, "required": ["index"]})
    async def view_segment(args):
        r = next((x for x in rows if x["index"] == args["index"]), None)
        if r is None:
            return {"content": [{"type": "text", "text": "no such segment"}], "is_error": True}
        b64, times = contact_sheet(source, r["start"], r["end"])
        return {"content": [
            {"type": "text", "text": f"segment {r['index']} frames at {times} s, left to right, top to bottom"},
            {"type": "image", "data": b64, "mimeType": "image/png"},
        ]}

    @tool("submit_decisions", "Submit keep/trim for every reviewed segment.", DECISIONS_SCHEMA)
    async def submit_decisions(args):
        ok, errors = guard(rows, args["decisions"])
        state["decisions"].update(ok)
        state["rejections"].extend(errors)
        missing = [r["index"] for r in review if r["index"] not in state["decisions"]]
        text = {"accepted": sorted(ok), "rejected": errors, "still_missing": missing}
        return {"content": [{"type": "text", "text": json.dumps(text)}], "is_error": bool(errors)}

    tools = [list_segments, submit_decisions] + ([view_segment] if frames else [])
    server = create_sdk_mcp_server("arbiter", tools=tools)
    prompt = "Decide every segment under review."
    if style_card:
        prompt += "\n\nStyle Card for this editor:\n" + style_card
    opts = ClaudeAgentOptions(
        system_prompt=SYSTEM,
        mcp_servers={"arbiter": server},
        tools=[],
        allowed_tools=[f"mcp__arbiter__{t.name}" for t in tools],
        max_turns=max_turns,
        setting_sources=[],
    )
    log, result = [], None
    async for msg in query(prompt=prompt, options=opts):
        if isinstance(msg, AssistantMessage):
            for b in msg.content:
                if isinstance(b, TextBlock):
                    log.append({"text": b.text})
                elif isinstance(b, ToolUseBlock):
                    log.append({"tool": b.name, "input": b.input})
        elif isinstance(msg, ResultMessage):
            result = {"turns": msg.num_turns, "cost_usd": msg.total_cost_usd, "is_error": msg.is_error}
    return {"decisions": state["decisions"], "rejections": state["rejections"], "log": log, "result": result}

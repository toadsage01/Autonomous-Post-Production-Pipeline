# ADR-0003: Claude arbitration tier over reactcut, measured against editor cuts

- Date: 2026-11-05 (UTC)
- Status: proposed

## Context

Owner intent of 2026-11-05 (`scratchpad/scratchpad1.txt`): build toward an autonomous
editor agent that performs at no less than 75% of an in-house editor, with Claude's
agent harness as the build path, a web status page for management, and a shareable
MCP tool marketplace.

`builds/reactcut-pilot` already detects dead stretches deterministically and leaves
low-confidence segments for an optional arbitration hook (local Qwen3-VL). Nothing in
the repo yet measures any output against what an editor actually removed, so "75%" has
no number behind it. NON_GOALS §5 makes the local box the default and cloud a fallback.

## Decision

1. **`builds/editor-agent`** consumes reactcut read-only and adds an arbitration tier:
   a Claude Agent SDK loop that decides only the segments below a review threshold
   (default 0.95). It receives per-segment signals and, unless `--no-frames`, a 6-frame
   low-res contact sheet per reviewed segment. Raw media never leaves the box.
2. **Deterministic guard:** the agent may not trim a segment with detected reactor
   speech. Rejections are returned to the agent and logged.
3. **Editor parity is the metric** for the trimming pass: dead-time recall ≥ 0.75 with
   false cuts ≤ 1% of editor-kept time, scored from the editor's Premiere FCP7 XML.
   Every run reports detector-only and detector+agent side by side.
4. **Environment as code:** a root `.claude/hooks/session-start.sh` rebuilds the root
   `.venv` in Claude Code cloud sessions, reinstalling only when requirements change.
5. **Status page** at `builds/editor-agent/site/`, deployed by Vercel from the branch.
6. **Plugin marketplace** at `builds/editor-agent/marketplace/` (`reaction-trim`).

## Consequences

- Cloud use is bounded to the uncertain fraction of segments and is cheap to measure
  (about $0.04 for a 60 s synthetic raw). Cost on 2 h raws scales with how many segments
  fall under the threshold, not with duration.
- Sending frames needs client-privacy sign-off; `--no-frames` keeps the tier text-only.
- The agent tier must justify itself on real footage against the detector-only arm, or
  it gets switched off. That comparison is now one command.
- reactcut remains the single detector; its thresholds stay owned by lane 02.

## Alternatives considered

- **Local Qwen3-VL via reactcut's `vlm_ambiguous` hook only:** stays fully local but has
  no agent loop, guard or measurement. Kept as a future third arm to compare against.
- **Agent driving Premiere directly through premiere-pro-mcp:** slower and harder to
  measure. Premiere stays the review surface via XML import; MCP integration follows
  once parity is measured.
- **Duplicating detection inside editor-agent:** rejected; one detector, one owner.

## Follow-ups

- First real raw + editor XML through `editor_agent.run`; record both arms in `results/`.
- Owner decision on frames (privacy) and acceptance of this ADR.
- Feed Style Cards from `builds/behavior-capture` into the agent prompt per editor.
- Word-level boundary snapping once ASR is available (network or local GPU).

# inputs/ — Owner intent lane (source of truth)

This folder is **Manas Ranjan's voice** in the workspace. He commits thoughts, updates, corrections, and goals here as plain text files. Agents read; the owner writes.

## Protocol

1. **File naming:** `YYYY-MM-DD-<short-slug>.md` (or `.txt` — plain text is fine). Example: `2026-10-16-editor-workflow-notes.md`.
2. **One file = one intent update.** Small and frequent beats large and rare.
3. **No required format.** Bullet fragments, half-sentences, raw thinking — all valid. Agents are responsible for interpreting intent, not the owner for formatting it.
4. **Newest file wins.** Where a new input conflicts with older material (including this repo's docs), the newest input is authoritative — agents must reconcile the docs via PR when that happens.
5. **Appended, not edited.** Corrections come as new files; agents never rewrite the owner's input files (formatting/typos included).

## Agent duties

- At session start, scan for files newer than your last session's HANDOFF entry.
- Extract intent: goal, constraints, priorities, taste.
- Reflect understood intent in your lane's `notes.md` and, when it changes architecture, in `DECISIONS/`.
- Questions that block understanding go to `common/questions-for-manas.md` — never answer them by guessing.

## Current contents

| File | Date | Intent (one line) |
|---|---|---|
| `2026-10-13-initial-brief.md` | 2026-10-13 | Mission, constraints, repo operating model, 4-agent structure (distilled from scratchpad0 by Agent 1) |

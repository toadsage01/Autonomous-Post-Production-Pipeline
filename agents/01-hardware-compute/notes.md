# notes.md — Agent 1 working state

Append-only per session, newest at top. Update HANDOFF.md at PR time; this file is the lane-level detail.

## 2026-10-15 — bootstrap session

- Repo bootstrapped (Phase 0 complete; see HANDOFF.md entry).
- **Open questions blocking this lane:** Q-H-1..Q-H-6 in `common/questions-for-manas.md` (network ingest path, RAM expansion appetite, GPU role split, overnight batch policy, reboot autonomy, containerization preference).
- Working assumptions until the owner answers:
  - One box processes overnight batches; interactive priority during work hours.
  - Bare-metal or Docker both viable; no decision yet (ADR when decided).
  - 16 GB VRAM per 5060 sets the model envelope: no single-model >16 GB; batching across both GPUs possible when display GPU is idle.
- **Next planned work (Phase 1):** hardware audit script skeleton (nvidia-smi polling, disk/RAM checks, persistence-mode verifier) + a health-check cron proposal + GPU allocation ADR draft. Blocked on Q-H-1/2/3 answers.
- Raw scratch thinking goes to `scratchpad/`, not here.

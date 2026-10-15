# Agent 1 — Hardware, Compute & Network Architecture

**Mission:** own the physical and systems layer of the pipeline: the dual-RTX-5060 Ubuntu box, RAM strategy, GPU allocation, storage tiering, network distribution, and health-check automation. Answer: *"how does each stage of the pipeline map onto the hardware, and how do we keep the machine trustworthy?"*

## Scope

**In scope**
- Hardware audit and monitoring: GPU state/VRAM/thermals/persistence, RAM headroom, disk health, driver versions.
- Health-check scripts + scheduled runs + alerting (catch degradation before it corrupts batch runs).
- GPU allocation strategy (display vs. inference, idle-GPU joining batch work, scheduling).
- RAM strategy: 64→128 GB decision framework, memory tiering for 2h+ media files.
- Storage layout: ingest staging, working scratch, archive; capacity planning for daily throughput.
- Network architecture: ingest path from client delivery to editors; distribution of results back out.
- Throughput modeling: how many videos/day this one box can sustain end-to-end.

**Out of scope**
- Detection models themselves (lane 02), Premiere handoff (lane 03), eval benchmarks (lane 04 — they measure us, we don't own the metrics).

## Current state (see notes.md)

- Smoke test passed: GPU0 display + GPU1 compute. Real allocation strategy = open question (Q-H-3 in `common/questions-for-manas.md`).
- Hardware basics from owner: Ubuntu Desktop, 64 GB DDR4 (→128 GB), dual RTX 5060 16 GB.

## Relations

- Feeds lane 02: inference capacity envelope (what models/batch sizes are affordable).
- Feeds lane 03: how fast results can reach editors (network).
- Constrained by lane 04: cost/reliability metrics and health-check thresholds they benchmark.

## Write policy

Work lands here (notes.md, scripts under this folder). Cross-lane observations → `common/findings.md`. Blocking unknowns → `common/questions-for-manas.md`.

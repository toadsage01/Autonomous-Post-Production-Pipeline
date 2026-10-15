# Intent 2026-10-13 — Initial brief (mission, constraints, operating model)

> Distilled by Agent 1 from the owner's raw notes in `scratchpad/scratchpad0.txt`.
> The raw file remains the original record; this is the working interpretation.
> If anything here misreads the owner's intent, a new file in `inputs/` overrides it.

## 1. Who and why

- **Company:** Praper Media — a post-production / editing company.
- **Role:** Manas Ranjan is the AI System Engineer.
- **Clients:** mostly YouTubers / content creators making **reaction videos** (whole movies, trailers, gameplay, teasers, action scenes, trends — anything).
- **Typical client input:** raw recorded footage of the reactor watching the content; sometimes audio and video files delivered per-reactor separately, sometimes one combined recording.

## 2. The problem to solve first

- ~**100 editors** currently each spend **~8 hours per 2-hour video** on the first pass: trimming silent / boring / empty / featureless portions that would obviously never make the final cut.
- Editors are on **Windows or Mac mini**, with **Adobe Creative Suite / Premiere Pro** (some cracked — must not matter to the pipeline).
- **Goal:** remove that mechanical trimming pass from the editor's day. The pipeline finds the non-essential segments; editors review and accept.

## 3. AI system hardware (the machine Manas controls)

- Ubuntu Desktop.
- 64 GB DDR4 RAM — expandable to **128 GB** on requirement.
- **Dual Gigabyte GeForce RTX 5060, 16 GB VRAM each**, on a supporting motherboard.
- GPU0-for-display / GPU1-for-pipeline was validated as a smoke test only — the best utilization strategy is open. Frequent **health-check scripts** are wanted to catch degradation and future errors early.

## 4. Repo / workspace operating intent

- Repo: `toadsage01/creative-suites-ai-pipeline` (this repo), accessed via GitHub App (App ID 5304473, Installation 171080308, PEM held by the owner).
- **All commits authored as `Manas Ranjan <iammanas17@gmail.com>`** — no bot identity, no Co-Authored-By, nothing bot-flavored in history. Ever.
- **4 sub-folders, 4 parallel agents** (GLM-5.3 sessions): each folder has a unique goal; each agent writes mainly to its own folder; related topics in other folders may be read as needed; cross-domain bugs/ideas/notes go into the repo's **common space** that every agent reads.
- Everything must be **tracked to avoid context loss and drift** from the original goal — while leaving room for better change and innovation (breathing room is explicit intent, not an accident to permit).
- Intent flows from the owner via text commits (this folder). Agents interpret from here.
- A **Claude/web research overview** acts as a comparator against our own output — to check hallucination and reduce astray commits/directions.
- Every discussed topic should be treated **intermediate → advanced, with relations** — the root README's Topic Atlas serves this.
- Prior-session material (GLM/Copilot/Gemini responses) is preserved in `scratchpad/scratchpad0.txt` as reference, including a full starter blueprint that this bootstrap implements in adapted form.

## 5. First challenge named (Agent 1 lane)

**Hardware & compute & network architecture distribution & how each stage of the pipeline maps to systems.** The other lane missions (02–04 in `agents/`) are Agent 1's provisional inference from the mission and the owner's notes — to be confirmed or renamed when the owner's full specification lands.

## 6. Stated next step from the owner

After the initial repo structure is set (done — Phase 0, see `HANDOFF.md`), the owner will deliver **the specification and task goals he can directly infer**, and the agents are then expected to produce **question sets** as needed to fully understand goal, output, and current infrastructure/architecture. Agent 1 has seeded the first question set in `common/questions-for-manas.md`.

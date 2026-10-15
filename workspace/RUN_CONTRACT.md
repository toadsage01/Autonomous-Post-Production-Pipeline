# RUN_CONTRACT — required contract for every working session

Every agent session that intends to produce a commit must first fill a run contract (mentally for exploratory work; as a real JSON record for any task that produces a PR). The JSON schema: `run_contract.schema.json`. Contracts may be stored under the working lane's folder or attached to the session-task issue.

## Fields and intent

| Field | Meaning | Example |
|---|---|---|
| `task_id` | Stable id for the task | `T-0007-health-check-scripts` |
| `issue_ref` | GitHub issue or "direct" | `toadsage01/creative-suites-ai-pipeline#12` |
| `lane` | Owning agent sub-tree | `agents/01-hardware-compute` |
| `objective` | One sentence, verifiable | "Add GPU health-check script with cron wrapper" |
| `budget.max_cost_usd` | Hard cost ceiling (0 for pure-local work) | `0` |
| `budget.max_runtime_minutes` | Wall-clock ceiling for the session's compute | `45` |
| `permissions.filesystem` | Paths the session may write | `["agents/01-hardware-compute/**", "scripts/health/**"]` |
| `permissions.network` | Network access needed | `false` |
| `permissions.git` | May the session commit/push? | `true` |
| `risk_level` | `low` / `medium` / `high` — blast radius if the agent is wrong | `low` |
| `rollback_plan` | How to undo the session's effects | `git revert <sha>; remove cron entry` |
| `evidence_links` | Logs, benchmark outputs, comparator entries backing the work | `["research/review-log.md#R-003"]` |

## Rules

1. **Bounded context is part of the contract.** A session's working context = README map + own lane + task-local files + top-K references named in the contract. Never full-repo dumps.
2. **Budget is real.** If a session would exceed its budget, it stops and writes a finding instead of pushing through.
3. **High risk requires a comparator entry** (`research/review-log.md`) before merge.
4. **Rollback must actually work.** If you cannot state the rollback, the change is not ready.
5. **One contract = one session = one PR.** Mixed-scope work splits into multiple contracts.

## Example (minimal)

```json
{
  "task_id": "T-0001-bootstrap-architecture",
  "issue_ref": "direct",
  "lane": "agents/01-hardware-compute",
  "objective": "Bootstrap repo operating model per owner initial brief",
  "budget": { "max_cost_usd": 0, "max_runtime_minutes": 60 },
  "permissions": { "filesystem": ["**"], "network": true, "git": true },
  "risk_level": "medium",
  "rollback_plan": "git revert of bootstrap commit; repo returns to scratchpad0.txt state",
  "evidence_links": ["scratchpad/scratchpad0.txt", "research/review-log.md#R-001"]
}
```

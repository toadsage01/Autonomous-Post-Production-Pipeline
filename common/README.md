# common/ — cross-agent shared space

Every agent reads this space at session start. It is the only place where an agent legitimately writes about **another lane's domain**.

## Files

- `findings.md` — cross-domain bugs, ideas, and important notes (append-only, one entry per finding).
- `questions-for-manas.md` — consolidated question sets for the owner, grouped by lane. The owner answers via new files in `inputs/`.

## Rules

1. **Append-only.** Never edit or delete another agent's entry. Correct yourself with a follow-up entry.
2. **No answers here, only findings and questions.** Answers and decisions live in `inputs/` and `DECISIONS/`.
3. **Entry format** (findings):
   ```markdown
   ## F-NNN — <title> (YYYY-MM-DD, agent N, targets lane M)
   - What: <observation>
   - Why it matters: <impact>
   - Suggested action for owning lane: <one concrete step>
   ```
4. Keep entries small and factual; investigation happens in the owning lane's folder.

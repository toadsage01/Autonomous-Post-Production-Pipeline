# DECISIONS — Architecture Decision Records

Every architecture-impacting change (paths under `agents/`, `workspace/`, `docs/`, `scripts/ci/`, `.github/`) must update or add an ADR in the same PR, unless the PR carries the `decision-exempt` label.

## ADR format

```markdown
# ADR-NNNN: <title>

- Date: YYYY-MM-DD (UTC)
- Status: proposed | accepted | superseded (by ADR-NNNN)

## Context
What forces are in play; what problem demands a decision.

## Decision
The choice, stated plainly.

## Consequences
What becomes easier, what becomes harder or costs more.

## Alternatives considered
The options rejected, and why.

## Follow-ups
Concrete next actions the decision creates.
```

## Index

| ADR | Title | Status |
|---|---|---|
| [ADR-0001](ADR-0001-workspace-operating-model.md) | Four-plane workspace operating model with 4 agent sub-trees | accepted |
| [ADR-0002](ADR-0002-november-engineering-builds.md) | Owner-commissioned engineering builds under `builds/` | accepted |
| [ADR-0003](ADR-0003-claude-arbitration-spike.md) | Claude arbitration tier over reactcut, measured against editor cuts | proposed |
| [ADR-0004](ADR-0004-staged-pathway-ai-editor-copy.md) | Staged pathway to the AI editor-copy application (gates + degradation ladder) | proposed |

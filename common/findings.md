# findings.md — cross-agent findings log (append-only)

## F-000 — No issues open (2026-10-15, agent 1, targets: all lanes)

- What: Bootstrap day; no cross-domain findings yet.
- Why it matters: keeps the log honest from day one.
- Suggested action for owning lane: none.

<!-- Append new findings below using the README entry format. Never edit existing entries. -->

## F-001 — Premiere MCP bridges are real and usable; invideo validates agentic editing (2026-11-05, owner-directed session, targets: 02, 03, 04)

- What: Verified two MIT-licensed MCP servers that drive a real Premiere install: `premiere-pro-mcp` (v1.28.0, 446 core tools, CEP/ES3 ExtendScript bridge + UXP connector for Premiere 25.6+, Windows/macOS, `execute_extendscript`) and `AdobePremiereProMCP` (1,066 tool schemas, CEP WebSocket on loopback). No official Adobe MCP server exists yet. Separately, invideo.io shipped an agentic video editor plus **Remote Agents**, a public MCP server (`https://mcp.invideo.io/mcp`, streamable HTTP) letting external agents rough-cut, caption, color, duck audio, generate b-roll, and export to Premiere/FCP/Resolve project formats.
- Why it matters: Lane 02's cut-list outputs and lane 03's handoff work can ride an existing bridge instead of building one; the behavior-capture probe already deploys through `execute_extendscript`. invideo's MCP is a ready-made external test harness for editing-agent evaluation and confirms the market direction — while leaving our moat (our footage, our editors' captured styles) untouched.
- Suggested action for owning lane: lane 03 should evaluate premiere-pro-mcp on a real editor machine (Premiere 2020–2026 compatibility incl. Mac minis); lane 04 should consider invideo MCP as a comparator in the evaluation harness. Do NOT reverse-engineer invideo internals (ToS/legal); public docs and the MCP surface are the legal study path.
- Evidence: full analysis with sources in `research/Editor_Behavior_Capture_Research_and_Implementation_Report.pdf` (ch. 3) and `STATUS.md` §6.

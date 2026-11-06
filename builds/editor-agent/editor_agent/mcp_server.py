"""Stdio MCP server: detector + scorer for any MCP client (Claude Code, Desktop).
Distributed through builds/editor-agent/marketplace.
"""
from __future__ import annotations

import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from . import perception
from .groundtruth import load_trims
from .score import score

server = MCPServer(name="reaction-trim", version="0.2.0",
                   instructions="Find dead stretches in raw reaction footage and score cuts against an editor's.")


@server.tool(description="Run the reactcut detector on a raw reaction video. Writes FCP7 XML rough cut, "
                         "markers XML and cutlist JSON into out_dir; returns stats, segments and file paths.")
def analyze_reaction(path: str, out_dir: str, review_threshold: float = 0.95) -> dict:
    fusion = perception.analyze(path)
    return {"stats": fusion.stats, "segments": perception.segment_table(fusion, review_threshold),
            "exports": perception.export(path, fusion, out_dir)}


@server.tool(description="Score a cutlist JSON against the editor's ground truth (Premiere FCP7 XML or JSON).")
def score_cut(cutlist_json: str, groundtruth: str) -> dict:
    cut = json.loads(Path(cutlist_json).read_text())
    trims = [(s["start"], s["end"]) for s in cut["segments"] if s["action"] == "trim"]
    gt, duration = load_trims(groundtruth, cut["duration_s"])
    return score(trims, gt, duration)


def main():
    server.run("stdio")


if __name__ == "__main__":
    main()

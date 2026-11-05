#!/bin/bash
# Rebuilds the Python environment for builds/ in Claude Code cloud sessions,
# so every session starts from what is in the repo (ADR-0003).
set -euo pipefail

if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

cd "${CLAUDE_PROJECT_DIR:-.}"

# ffmpeg/ffprobe: reactcut decodes audio and samples frames through them
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  apt-get update
  apt-get install -y ffmpeg
fi

# .venv at repo root (git-ignored); reinstall only when inputs change
hashes=.venv/.session-start.sha256
if ! sha256sum --check --status "$hashes" 2>/dev/null; then
  rm -f "$hashes"
  python3 -m venv .venv
  .venv/bin/python -m pip install -q --upgrade pip
  .venv/bin/python -m pip install -q -r builds/editor-agent/requirements.txt
  .venv/bin/python -m pip install -q -e builds/editor-agent
  sha256sum .claude/hooks/session-start.sh builds/editor-agent/requirements.txt \
    builds/editor-agent/pyproject.toml > "$hashes" || rm -f "$hashes"
fi

echo "export VIRTUAL_ENV=\"$PWD/.venv\"" >> "$CLAUDE_ENV_FILE"
echo "export PATH=\"$PWD/.venv/bin:\$PATH\"" >> "$CLAUDE_ENV_FILE"
echo "export EDITOR_AGENT_HOME=\"$PWD/builds/editor-agent\"" >> "$CLAUDE_ENV_FILE"

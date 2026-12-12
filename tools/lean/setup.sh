#!/usr/bin/env bash
# Build the Lean image (Lean 4 + Mathlib, about 8GB) and register the MCP server as "lean"
# in Claude Code and Codex. Needs uv and a running Docker.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
PY="$DIR/.venv/bin/python"

uv venv --python 3.13 --allow-existing -q "$DIR/.venv"
uv pip install -q --python "$PY" "mcp>=2"
docker build -q -t myharness-lean:4.36.0 "$DIR"
"$PY" "$DIR/server.py" --check

register_claude() {  # register_claude [CLAUDE_CONFIG_DIR]; no argument means the default config
  (
    if [ -n "${1:-}" ]; then export CLAUDE_CONFIG_DIR="$1"; fi
    claude mcp remove --scope user lean >/dev/null 2>&1 || true
    claude mcp add lean --scope user -- "$PY" "$DIR/server.py"
  )
}
register_claude
if [ -d "$HOME/.claude-neoai" ]; then
  register_claude "$HOME/.claude-neoai"
fi
codex mcp remove lean >/dev/null 2>&1 || true
codex mcp add lean -- "$PY" "$DIR/server.py"

#!/usr/bin/env bash
# Link this harness into the home directory for Claude Code and Codex.
# Safe to rerun. A real file that would be replaced is kept as <name>.bak-<date>.
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d%H%M%S)"

link() {  # link <target> <link path>
  local target="$1" dest="$2"
  mkdir -p "$(dirname "$dest")"
  if [ -e "$dest" ] && [ ! -L "$dest" ]; then
    mv "$dest" "$dest.bak-$STAMP"
    echo "backup: $dest.bak-$STAMP"
  fi
  ln -sfn "$target" "$dest"
  echo "link:   $dest -> $target"
}

# Shared instructions: AGENTS.md is the source, CLAUDE.md only imports it.
link "$REPO/AGENTS.md" "$HOME/.codex/AGENTS.md"
if [ -L "$HOME/.claude/CLAUDE.md" ] || [ ! -e "$HOME/.claude/CLAUDE.md" ] \
   || [ "$(cat "$HOME/.claude/CLAUDE.md")" != "@~/.codex/AGENTS.md" ]; then
  if [ -L "$HOME/.claude/CLAUDE.md" ]; then
    unlink "$HOME/.claude/CLAUDE.md"
  elif [ -e "$HOME/.claude/CLAUDE.md" ]; then
    mv "$HOME/.claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md.bak-$STAMP"
  fi
  mkdir -p "$HOME/.claude"
  printf '@~/.codex/AGENTS.md\n' > "$HOME/.claude/CLAUDE.md"
  echo "write:  $HOME/.claude/CLAUDE.md"
fi

# Claude Code settings.
link "$REPO/claude/settings.json" "$HOME/.claude/settings.json"

# Codex hooks.
link "$REPO/codex/hooks.json" "$HOME/.codex/hooks.json"

# Work account (~/.claude-neoai) shares the personal instructions and settings.
if [ -d "$HOME/.claude-neoai" ]; then
  link "$HOME/.claude/CLAUDE.md" "$HOME/.claude-neoai/CLAUDE.md"
  link "$HOME/.claude/settings.json" "$HOME/.claude-neoai/settings.json"
fi

# Remove skill links left behind by skills that were taken out of the repository.
for dir in "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.claude-neoai/skills"; do
  [ -d "$dir" ] || continue
  for entry in "$dir"/*; do
    if [ -L "$entry" ] && [ ! -e "$entry" ]; then
      case "$(readlink "$entry")" in
        "$REPO"/*|../../.agents/skills/*|"$HOME"/.claude/skills/*)
          unlink "$entry"
          echo "remove: $entry" ;;
      esac
    fi
  done
done

# Skills: every folder with a SKILL.md, for Codex (~/.agents/skills) and Claude Code.
SKILLS="$REPO/skills"
[ -d "$SKILLS" ] || SKILLS="$REPO"
for dir in "$SKILLS"/*/; do
  [ -f "$dir/SKILL.md" ] || continue
  name="$(basename "$dir")"
  link "${dir%/}" "$HOME/.agents/skills/$name"
  link "../../.agents/skills/$name" "$HOME/.claude/skills/$name"
  if [ -d "$HOME/.claude-neoai/skills" ]; then
    link "$HOME/.claude/skills/$name" "$HOME/.claude-neoai/skills/$name"
  fi
done

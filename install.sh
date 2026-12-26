#!/usr/bin/env bash
# Synodos installer. Safe to run again: it updates what it installed.
#   ./install.sh              install the command and the skill for every agent found
#   ./install.sh --uninstall  remove them (chat history in ~/.synodos stays)
#
# The command is a symlink to this folder, so keep the folder in place.
# Skills are real copies, because not every agent follows symlinks.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="$HOME/.local/bin/synodos"

# agent :: its config folder :: where it reads skills from
AGENTS=(
  "claude::$HOME/.claude::$HOME/.claude/skills/synodos"
  "codex::$HOME/.codex::$HOME/.codex/skills/synodos"
  "agy::$HOME/.gemini::$HOME/.gemini/config/skills/synodos"
  "grok::$HOME/.grok::$HOME/.grok/skills/synodos"
)

if [ "${1:-}" = "--uninstall" ]; then
  if [ -L "$BIN" ] && [ "$(readlink "$BIN")" = "$REPO/bin/synodos" ]; then
    rm "$BIN"; echo "removed $BIN"
  fi
  for row in "${AGENTS[@]}"; do
    name="${row%%::*}"; dir="${row##*::}"
    [ -f "$dir/SKILL.md" ] || continue
    if cmp -s "$REPO/skills/$name/SKILL.md" "$dir/SKILL.md"; then
      rm "$dir/SKILL.md"; rmdir "$dir" 2>/dev/null || true; echo "removed $dir/SKILL.md"
    else
      echo "! $dir/SKILL.md was changed, left in place"
    fi
  done
  echo "Done. Chat history is still in ~/.synodos"
  exit 0
fi

command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }
command -v herdr >/dev/null || echo "! herdr not found. Synodos needs it: https://herdr.dev"

mkdir -p "$HOME/.local/bin" "$HOME/.synodos"
chmod +x "$REPO/bin/synodos"
if [ -e "$BIN" ] && [ ! -L "$BIN" ]; then
  mv "$BIN" "$BIN.bak"; echo "kept your old file as $BIN.bak"
fi
ln -sfn "$REPO/bin/synodos" "$BIN"; echo "command  $BIN"

found=0
for row in "${AGENTS[@]}"; do
  name="${row%%::*}"; rest="${row#*::}"; home="${rest%%::*}"; dir="${rest##*::}"
  [ -d "$home" ] || continue
  mkdir -p "$dir"
  new="$REPO/skills/$name/SKILL.md"; old="$dir/SKILL.md"
  if [ -e "$old" ] && ! cmp -s "$new" "$old"; then
    cp "$old" "$old.bak"; echo "kept the previous $name skill as $old.bak"
  fi
  rm -f "$old"; cp "$new" "$old"; echo "skill    $name"
  found=1
done
[ "$found" = 1 ] || echo "! no Claude Code, Codex, Antigravity or Grok CLI found, no skills installed"

case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "! add ~/.local/bin to your PATH";; esac
echo "Done. Restart your agents, then run: synodos status"

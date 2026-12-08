#!/usr/bin/env bash
# Usage:
#   ./install.sh global [--copy] [--dry-run]   install agents into ~/.claude, ~/.codex, ~/.copilot
#   ./install.sh project <dir> [--dry-run]     add templates and git hooks to a project repo
# Claude and Copilot agent files are symlinked (copied automatically on Windows). Codex files are
# always rendered copies, because model IDs come from config/models.env.
# Existing different files are moved to <name>.bak.<timestamp>, never overwritten silently.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")" && pwd)
MODE=${1:-}
COPY=0
DRY=0
TARGET=""

# Git Bash symlinks are unreliable without extra Windows settings, so copy there.
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) COPY=1 ;; esac

shift || true
while [ $# -gt 0 ]; do
  case "$1" in
    --copy) COPY=1 ;;
    --dry-run) DRY=1 ;;
    *) TARGET="$1" ;;
  esac
  shift
done

run() { if [ "$DRY" = "1" ]; then echo "[dry-run] $*"; else "$@"; fi; }
status() { if [ "$DRY" = "1" ]; then echo "  would $2 $3"; else echo "  $1 $3"; fi; }
stamp=$(date +%Y%m%d%H%M%S)

backup_if_needed() {
  local dst=$1 src=$2
  if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then return 1; fi
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    if [ -f "$dst" ] && [ ! -L "$dst" ] && cmp -s "$src" "$dst"; then return 1; fi
    status "backing up existing" "back up existing" "$dst"
    run mv "$dst" "$dst.bak.$stamp"
  fi
  return 0
}

place() {
  local src=$1 dst=$2
  run mkdir -p "$(dirname "$dst")"
  if backup_if_needed "$dst" "$src"; then
    if [ "$COPY" = "1" ]; then run cp "$src" "$dst"; else run ln -s "$src" "$dst"; fi
    status installed install "$dst"
  else
    echo "  up to date $dst"
  fi
}

ensure_line() {
  local file=$1 line=$2
  if [ -f "$file" ] && tr -d '\r' < "$file" | grep -qxF -- "$line"; then return 0; fi
  if [ "$DRY" = "1" ]; then
    echo "[dry-run] add '$line' to $file"
  else
    if [ -s "$file" ] && [ -n "$(tail -c 1 "$file")" ]; then echo >> "$file"; fi
    printf '%s\n' "$line" >> "$file"
  fi
  status added add "'$line' to $file"
}

render_codex() {
  local src=$1 dst=$2 tmp
  # shellcheck disable=SC1091
  . "$ROOT/config/models.env"
  if [ "$DRY" = "1" ]; then
    # Use a template path for the printed cp command without creating a file.
    tmp=${TMPDIR:-/tmp}
    tmp=${tmp%/}/tmp.XXXXXXXXXX
  else
    tmp=$(mktemp)
    sed -e "s|@@CODEX_MODEL@@|$CODEX_MODEL|g" "$src" > "$tmp"
  fi
  run mkdir -p "$(dirname "$dst")"
  if [ -f "$dst" ] && {
    if [ "$DRY" = "1" ]; then
      sed -e "s|@@CODEX_MODEL@@|$CODEX_MODEL|g" "$src" | cmp -s - "$dst"
    else
      cmp -s "$tmp" "$dst"
    fi
  }; then
    echo "  up to date $dst"
  else
    if [ -e "$dst" ] || [ -L "$dst" ]; then
      status "backing up existing" "back up existing" "$dst"
      run mv "$dst" "$dst.bak.$stamp"
    fi
    run cp "$tmp" "$dst"
    status rendered render "$dst"
  fi
  if [ "$DRY" = "0" ]; then rm -f "$tmp"; fi
}

case "$MODE" in
  global)
    echo "Claude agents -> $HOME/.claude/agents"
    for f in "$ROOT"/agents/claude/*.md; do place "$f" "$HOME/.claude/agents/$(basename "$f")"; done
    echo "Codex agents -> $HOME/.codex/agents"
    for f in "$ROOT"/agents/codex/*.toml; do render_codex "$f" "$HOME/.codex/agents/$(basename "$f")"; done
    echo "Copilot agents -> $HOME/.copilot/agents"
    for f in "$ROOT"/agents/copilot/*.md; do place "$f" "$HOME/.copilot/agents/$(basename "$f")"; done
    echo
    if [ "$DRY" = "1" ]; then echo "Dry run: nothing was changed."; fi
    echo "Next: merge config/claude-settings-snippet.json into ~/.claude/settings.json by hand"
    echo "(it pins the default model to sonnet and denies --no-verify and .env reads)."
    ;;
  project)
    [ -n "$TARGET" ] || { echo "usage: ./install.sh project <dir>"; exit 1; }
    [ -d "$TARGET/.git" ] || { echo "$TARGET is not a git repo (run git init first)"; exit 1; }
    echo "Templates -> $TARGET (existing files are kept)"
    ( cd "$ROOT/templates/project" && find . -type f ) | while IFS= read -r rel; do
      dst="$TARGET/${rel#./}"
      if [ -e "$dst" ]; then echo "  kept existing ${rel#./}"; else
        run mkdir -p "$(dirname "$dst")"; run cp "$ROOT/templates/project/${rel#./}" "$dst"; status added add "${rel#./}"
      fi
    done
    echo "Hooks -> $TARGET/.githooks"
    run mkdir -p "$TARGET/.githooks"
    run cp "$ROOT/hooks/pre-commit" "$TARGET/.githooks/pre-commit"
    run cp "$ROOT/hooks/pre-push" "$TARGET/.githooks/pre-push"
    run chmod +x "$TARGET/.githooks/pre-commit" "$TARGET/.githooks/pre-push"
    run git -C "$TARGET" config core.hooksPath .githooks
    # Keep hooks working across Mac and Windows: LF line endings, executable bit stored in git.
    ensure_line "$TARGET/.gitattributes" ".githooks/* text eol=lf"
    run git -C "$TARGET" add .gitattributes
    run git -C "$TARGET" add --chmod=+x .githooks/pre-commit .githooks/pre-push
    echo
    if [ "$DRY" = "1" ]; then echo "Dry run: nothing was changed."; fi
    echo "Next: fill the <placeholders> in $TARGET/AGENTS.md, then copy templates/zone-AGENTS.md"
    echo "into each critical zone folder."
    echo "IMPORTANT: commit .gitattributes, .githooks/, .workflow/, AGENTS.md and CLAUDE.md on main BEFORE creating worktrees."
    echo "(Hooks only run in a worktree if .githooks is committed. Use: ALLOW_MAIN=1 git commit)"
    ;;
  *)
    sed -n '2,8p' "$0"
    exit 1
    ;;
esac

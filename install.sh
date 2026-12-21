#!/usr/bin/env bash
# Usage:
#   ./install.sh global [--copy] [--dry-run]   install agents (~/.claude, ~/.codex)
#                                            and skills (~/.claude/skills, ~/.agents/skills)
#                                            and Codex permissions (~/.codex)
#   ./install.sh project <dir> [--dry-run]     add templates and git hooks to a project repo
#   ./install.sh update <dir> [--dry-run]      update an installed project
# Skills and Claude agents are symlinked (copied automatically on Windows).
# Codex agent files are always rendered copies, because model IDs come from config/models.env.
# Existing different entries are moved to <name>.bak.<timestamp>, never overwritten silently.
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
  local dst=$1 kind=$2 base="$1.bak.$stamp" backup count=0
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    backup=$base
    while [ -e "$backup" ] || [ -L "$backup" ]; do
      count=$((count + 1))
      backup=$base.$count
    done
    status "backing up $kind" "back up $kind" "$dst"
    run mv "$dst" "$backup"
  fi
}

same_entry() {
  local src=$1 dst=$2
  if [ -L "$dst" ]; then
    [ "$(readlink "$dst")" = "$src" ]
  elif [ -d "$src" ] && [ -d "$dst" ]; then
    diff -qr --no-dereference "$src" "$dst" >/dev/null 2>&1
  else
    [ -f "$src" ] && [ -f "$dst" ] && cmp -s "$src" "$dst"
  fi
}

place() {
  local src=$1 dst=$2
  run mkdir -p "$(dirname "$dst")"
  if same_entry "$src" "$dst"; then
    echo "  up to date $dst"
  else
    backup_if_needed "$dst" existing
    if [ "$COPY" = "0" ]; then
      run ln -s "$src" "$dst"
    elif [ -d "$src" ]; then
      run cp -RP "$src/." "$dst"
    else
      run cp "$src" "$dst"
    fi
    status installed install "$dst"
  fi
}

ensure_line() {
  local file=$1 line=$2
  if [ -f "$file" ] && tr -d '\r' < "$file" | grep -qxF -- "$line"; then return 0; fi
  if [ "$DRY" = "0" ]; then
    if [ -s "$file" ] && [ -n "$(tail -c 1 "$file")" ]; then echo >> "$file"; fi
    printf '%s\n' "$line" >> "$file"
  fi
  status added add "'$line' to $file"
}

render_codex() {
  local src=$1 dst=$2 tmp
  # shellcheck disable=SC1091
  . "$ROOT/config/models.env"
  tmp=${TMPDIR:-/tmp}
  tmp=${tmp%/}/tmp.XXXXXXXXXX
  if [ "$DRY" = "0" ]; then
    tmp=$(mktemp "$tmp")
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
    backup_if_needed "$dst" existing
    run cp "$tmp" "$dst"
    status rendered render "$dst"
  fi
  if [ "$DRY" = "0" ]; then rm -f "$tmp"; fi
}

backup_retired_agents() {
  local dst=$1 retired
  shift
  for retired in "$@"; do
    if [ -f "$dst/$retired" ] || [ -L "$dst/$retired" ]; then
      backup_if_needed "$dst/$retired" retired
    fi
  done
}

install_agents() {
  local provider=$1 extension=$2 dst="$HOME/.$1/agents" src retired
  shift 2
  backup_retired_agents "$dst" "$@"
  for src in "$ROOT/agents/$provider"/*."$extension"; do
    [ -f "$src" ] || continue
    # An older checkout may still contain the retired sources.
    for retired in "$@"; do
      [ "${src##*/}" != "$retired" ] || continue 2
    done
    if [ "$provider" = codex ]; then
      render_codex "$src" "$dst/${src##*/}"
    else
      place "$src" "$dst/${src##*/}"
    fi
  done
}

install_codex_permissions() {
  local rules="$HOME/.codex/rules/tstack.rules" profile="$HOME/.codex/tstack-lead.config.toml"
  local src dst COPY=1
  for dst in "$rules" "$profile"; do
    case "$dst" in
      "$rules") src="$ROOT/config/codex-tstack.rules" ;;
      *) src="$ROOT/config/codex-tstack-lead.toml" ;;
    esac
    if [ -L "$dst" ] || { [ -e "$dst" ] && ! cmp -s "$src" "$dst"; }; then
      printf 'Cannot install over %s. Move or reconcile it with %s, then rerun.\n' "$dst" "$src" >&2
      return 1
    fi
  done
  place "$ROOT/config/codex-tstack.rules" "$rules"
  place "$ROOT/config/codex-tstack-lead.toml" "$profile"
}

update_workflow_file() {
  local rel=$1 source=$2 dst="$TARGET/$1" history='' commit replaced=0
  local output="$dst" backup
  if [ ! -e "$dst" ] && [ ! -L "$dst" ]; then
    status added add "$rel"
  elif [ -f "$dst" ] && [ ! -L "$dst" ] && cmp -s "$ROOT/$source" "$dst"; then
    status 'up to date' 'keep up to date' "$rel"
    if [ "$DRY" = 0 ] && [[ "$rel" == .githooks/* ]]; then chmod +x "$dst"; fi
    return
  else
    if [ -f "$dst" ] && [ ! -L "$dst" ] && [ -e "$ROOT/.git" ]; then
      history=$(git -C "$ROOT" log --format=%H -- "$source")
      for commit in $history; do
        if git -C "$ROOT" show "$commit:$source" 2>/dev/null | cmp -s - "$dst"; then
          replaced=1
          break
        fi
      done
    fi
    if [ "$replaced" = 1 ]; then
      status replaced replace "$rel"
    else
      output="$dst.new"
      status 'kept edited' 'keep edited' "$rel, new version in $rel.new"
      merge_by_hand+=("$rel (new version in $rel.new)")
    fi
  fi

  if [ "$DRY" = 0 ]; then
    mkdir -p "$(dirname "$output")"
    if [ "$output" != "$dst" ] && { [ -L "$output" ] ||
        { [ -e "$output" ] && ! cmp -s "$ROOT/$source" "$output"; }; }; then
      backup=$(update_backup_path "$output")
      mv "$output" "$backup"
    fi
    cp "$ROOT/$source" "$output"
    if [[ "$rel" == .githooks/* ]]; then chmod +x "$output"; fi
  fi
}

update_backup_path() {
  local backup="$1.bak.$stamp"
  if [ -e "$backup" ] || [ -L "$backup" ]; then
    mktemp "$backup.XXXXXXXXXX"
  else
    printf '%s\n' "$backup"
  fi
}

migrate_csv() (
  local dst=$1 header=$2 columns=$3 backup tmp python=python3
  command -v "$python" >/dev/null || python=python
  tmp=$(mktemp "$dst.tmp.XXXXXXXXXX")
  trap 'rm -f "$tmp"' EXIT
  "$python" - "$dst" "$tmp" "$header" "$columns" <<'PY'
import csv
import shutil
import sys

source, destination, header, columns = sys.argv[1:]
commas = "," * len(columns.split(","))


def line_ending(line):
    if line.endswith("\r\n"):
        return "\r\n"
    if line.endswith(("\r", "\n")):
        return line[-1]
    return ""


# Latin-1 maps each byte to one character. Keep the original CSV quoting and line endings.
with open(source, encoding="latin-1", newline="") as original, \
     open(destination, "w", encoding="latin-1", newline="") as updated:
    updated.write(header + (line_ending(original.readline()) or "\n"))
    record = []

    def record_lines():
        for line in original:
            record.append(line)
            yield line

    for _ in csv.reader(record_lines()):
        last_line = record[-1]
        ending = line_ending(last_line)
        content = last_line[:-len(ending)] if ending else last_line
        record[-1] = content + commas + ending
        updated.writelines(record)
        record.clear()

shutil.copymode(source, destination)
PY
  backup=$(update_backup_path "$dst")
  cp -p "$dst" "$backup"
  mv -f "$tmp" "$dst"
)

update_csv() {
  local rel=$1 src="$ROOT/templates/project/$1" dst="$TARGET/$1" header current columns
  if [ ! -e "$dst" ] && [ ! -L "$dst" ]; then
    if [ "$DRY" = 0 ]; then cp "$src" "$dst"; fi
    status added add "$rel"
    return
  fi
  if [ -f "$dst" ] && [ ! -L "$dst" ]; then
    header=$(head -n 1 "$src")
    current=$(head -n 1 "$dst")
    header=${header%$'\r'}
    current=${current%%$'\r'*}
    if [ "$current" = "$header" ]; then
      status 'up to date' 'keep up to date' "$rel"
      return
    fi
    if [ -n "$current" ] && [[ "$header" == "$current,"* ]]; then
      columns=${header#"$current,"}
      if [ "$DRY" = 0 ]; then migrate_csv "$dst" "$header" "$columns"; fi
      status 'added columns' 'add columns' "$columns to $rel"
      return
    fi
  fi
  status 'kept' 'keep' "$rel"
  merge_by_hand+=("$rel")
}

project_template_files() (
  cd "$ROOT/templates/project" &&
    find . -type f ! -name .DS_Store ! -name '._*' ! -name Thumbs.db ! -name desktop.ini -print0
)

update_project() {
  local paths=(.workflow/LEAD.md docs/specs/SPEC-TEMPLATE.md .githooks/pre-commit .githooks/pre-push)
  local merge_by_hand=() dirty rel source dst
  if [ -z "$TARGET" ] || [ ! -e "$TARGET/.git" ] || [ ! -d "$TARGET/.workflow" ]; then
    echo 'Project is not installed (run ./install.sh project first)' >&2
    return 1
  fi
  dirty=$(git --no-optional-locks -C "$TARGET" status --porcelain --untracked-files=all -- \
    "${paths[@]}" .workflow/log.csv .workflow/runs.csv)
  if [ -n "$dirty" ]; then
    printf 'Commit or revert changes to managed files before updating:\n%s\n' "$dirty" >&2
    return 2
  fi

  # Check destination directories before copying so a symlink cannot redirect writes.
  ( cd "$ROOT/templates/project" && find . -type d -print0 && printf '%s\0' ./.githooks ) |
    while IFS= read -r -d '' rel; do
      dst="$TARGET/${rel#./}"
      if [ -L "$dst" ] || { [ -e "$dst" ] && [ ! -d "$dst" ]; }; then
        printf 'Cannot update through %s\n' "$dst" >&2
        exit 1
      fi
    done
  dst="$TARGET/.gitattributes"
  if [ -L "$dst" ] || { [ -e "$dst" ] && [ ! -f "$dst" ]; }; then
    printf 'Cannot update %s\n' "$dst" >&2
    return 1
  fi

  for rel in "${paths[@]}"; do
    if [ -d "$TARGET/$rel.new" ] && [ ! -L "$TARGET/$rel.new" ]; then
      printf 'Cannot write the update beside %s because %s is a directory\n' "$rel" "$rel.new" >&2
      return 1
    fi
  done
  for rel in "${paths[@]}"; do
    case "$rel" in
      .githooks/*) source="hooks/${rel##*/}" ;;
      *) source="templates/project/$rel" ;;
    esac
    update_workflow_file "$rel" "$source"
  done
  update_csv .workflow/log.csv
  update_csv .workflow/runs.csv
  project_template_files |
    while IFS= read -r -d '' rel; do
      rel=${rel#./}
      case "$rel" in .workflow/LEAD.md|docs/specs/SPEC-TEMPLATE.md|.workflow/log.csv|.workflow/runs.csv) continue ;; esac
      dst="$TARGET/$rel"
      if [ -e "$dst" ] || [ -L "$dst" ]; then
        status kept keep "$rel"
      else
        if [ "$DRY" = 0 ]; then
          mkdir -p "$(dirname "$dst")"
          cp "$ROOT/templates/project/$rel" "$dst"
        fi
        status added add "$rel"
      fi
    done

  if [ "$(git -C "$TARGET" config --local --get core.hooksPath)" != .githooks ]; then
    if [ "$DRY" = 0 ]; then git -C "$TARGET" config core.hooksPath .githooks; fi
    status set set 'core.hooksPath to .githooks'
  fi
  ensure_line "$TARGET/.gitattributes" '.githooks/* text eol=lf'
  if [ "${#merge_by_hand[@]}" -gt 0 ]; then
    printf 'Merge by hand:\n'
    printf '  %s\n' "${merge_by_hand[@]}"
  fi
  if [ "$DRY" = 1 ]; then echo 'Dry run: nothing was changed.'; fi
  if [ "${#merge_by_hand[@]}" -gt 0 ]; then return 3; fi
}

case "$MODE" in
  global)
    echo "Codex permissions -> $HOME/.codex"
    install_codex_permissions
    echo "Claude agents -> $HOME/.claude/agents"
    install_agents claude md software-engineer.md data-engineer.md rescuer.md
    echo "Codex agents -> $HOME/.codex/agents"
    install_agents codex toml software-engineer.toml data-engineer.toml rescuer.toml
    backup_retired_agents "$HOME/.copilot/agents" explainer.agent.md estimator.agent.md
    echo "Skills -> $HOME/.claude/skills, $HOME/.agents/skills"
    for skill in "$ROOT"/skills/*; do
      [ -f "$skill/SKILL.md" ] || continue
      place "$skill" "$HOME/.claude/skills/${skill##*/}"
      place "$skill" "$HOME/.agents/skills/${skill##*/}"
    done
    echo
    if [ "$DRY" = "1" ]; then echo "Dry run: nothing was changed."; fi
    echo "Next: merge config/claude-settings-snippet.json into ~/.claude/settings.json by hand"
    echo "(it pins the default model to sonnet and denies --no-verify and .env reads)."
    echo "Codex lead: use codex --profile tstack-lead. See SETUP.md for sandbox compatibility."
    ;;
  project)
    [ -n "$TARGET" ] || { echo "usage: ./install.sh project <dir>"; exit 1; }
    [ -d "$TARGET/.git" ] || { echo "$TARGET is not a git repo (run git init first)"; exit 1; }
    echo "Templates -> $TARGET (existing files are kept)"
    project_template_files | while IFS= read -r -d '' rel; do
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
  update)
    update_project
    ;;
  *)
    sed -n '2,9p' "$0"
    exit 1
    ;;
esac

#!/usr/bin/env bash
# Run about every two weeks. Saves a Codex model catalog snapshot and shows what changed.
# Claude and Copilot have no documented non-interactive model list: use /model in each.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SNAP="$ROOT/.model-snapshots"
mkdir -p "$SNAP"

echo "== Claude Code =="
if command -v claude >/dev/null 2>&1; then claude --version; else echo "claude not found"; fi
echo "Open Claude Code and run /model to see what your plan can use."

echo; echo "== Codex =="
if command -v codex >/dev/null 2>&1; then
  codex --version
  if codex debug models > "$SNAP/codex-new.json" 2>/dev/null && [ -s "$SNAP/codex-new.json" ]; then
    if [ -f "$SNAP/codex-last.json" ]; then
      if diff -q "$SNAP/codex-last.json" "$SNAP/codex-new.json" >/dev/null; then
        echo "Catalog unchanged since last check."
      else
        echo "Catalog CHANGED since last check:"
        diff "$SNAP/codex-last.json" "$SNAP/codex-new.json" | head -40
      fi
    else
      echo "First snapshot saved."
    fi
    mv "$SNAP/codex-new.json" "$SNAP/codex-last.json"
    date +%s > "$SNAP/last-check"
  else
    echo "codex debug models did not return a catalog (command may have changed). Use /model inside Codex."
    rm -f "$SNAP/codex-new.json"
  fi
else
  echo "codex not found"
fi

echo; echo "== Copilot CLI =="
echo "Open copilot and run /model. Free plan may be limited to auto selection."

#!/usr/bin/env python3
"""Merge config/claude-settings-snippet.json into ~/.claude/settings.json.

Keeps your other settings, backs up the old file once, and is safe to re-run.
Add --auto-context to remove saved auto-compact window sizes, so Claude Code uses "auto".
"""
import json
import pathlib
import shutil
import sys

snippet = pathlib.Path(__file__).resolve().parent.parent / "config" / "claude-settings-snippet.json"
target = pathlib.Path.home() / ".claude" / "settings.json"
target.parent.mkdir(parents=True, exist_ok=True)
mine = {}
if target.exists():
    backup = target.with_name("settings.json.bak")
    if not backup.exists():
        shutil.copy(target, backup)
    mine = json.loads(target.read_text(encoding="utf-8"))
ours = json.loads(snippet.read_text(encoding="utf-8"))

mine["model"] = ours["model"]
deny = mine.setdefault("permissions", {}).setdefault("deny", [])
deny += [rule for rule in ours["permissions"]["deny"] if rule not in deny]

if "--auto-context" in sys.argv[1:]:
    mine.pop("autoCompactWindow", None)
    models = mine.get("modelSettings", {})
    for entry in models.values():
        entry.pop("autoCompactWindow", None)
    models = {name: entry for name, entry in models.items() if entry}
    if models:
        mine["modelSettings"] = models
    else:
        mine.pop("modelSettings", None)

target.write_text(json.dumps(mine, indent=2) + "\n", encoding="utf-8")
print(f"updated {target}: model={mine['model']}, {len(deny)} deny rules")

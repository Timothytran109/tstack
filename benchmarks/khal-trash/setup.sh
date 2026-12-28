#!/usr/bin/env bash
# Makes a fresh khal project with tstack and the trash spec installed.
# Usage: bash setup.sh [folder]     default folder: ~/Projects/tstack-khal-test
# Downloads khal (a pinned commit) from GitHub and its packages from PyPI, all inside that folder.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tstack=$(cd "$here/../.." && pwd)
dir=${1:-$HOME/Projects/tstack-khal-test}
commit=5a7aaa1fbc1822ec491976cbf73dac5df34dda28
[ ! -e "$dir" ] || { echo "$dir already exists. Nothing changed. Give another folder name."; exit 1; }

py=
for c in python3.14 python3.13 python3.12 python3.11 python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] < (3, 15))' 2>/dev/null; then py=$c; break; fi
done
[ -n "$py" ] || { echo "This test's packages need Python 3.11 to 3.14. On a Mac: brew install python@3.13"; exit 1; }

mkdir -p "$dir"
dir=$(cd "$dir" && pwd -P)
repo="$dir/repo"
git init -q -b main "$repo"
git -C "$repo" fetch -q --depth 1 https://github.com/pimutils/khal.git "$commit"
git -C "$repo" checkout -q FETCH_HEAD -- .
"$py" -m venv "$dir/venv"
vpy="$dir/venv/bin/python"
[ -x "$vpy" ] || vpy="$dir/venv/Scripts/python.exe"
"$vpy" -m pip -q install --disable-pip-version-check -r "$here/requirements.txt"

cd "$repo"
# khal generates this file when it is installed. Commit it so task worktrees have it too.
grep -vxF khal/version.py .gitignore > .gitignore.new && mv .gitignore.new .gitignore
printf '.hypothesis/\n.pytest_cache/\n__pycache__/\n' >> .gitignore
printf 'version = "0.14.2"\n__version__ = version\n' > khal/version.py
if [ "$(uname -s)" = Darwin ]; then
  # Mark by exact name: pytest's --deselect matches prefixes and would also drop a passing test.
  "$vpy" - <<'P'
import pathlib, sys
path = pathlib.Path("tests/cal_display_test.py")
text = path.read_text(encoding="utf-8")
for name in ("test_vertical_month_unicode", "test_vertical_month_unicode_weekdeays_gr", "test_vertical_month_abbr_fr"):
    line = f"\ndef {name}():\n"
    if text.count(line) != 1:
        sys.exit(f"khal's tests changed: {name} not found once. Update setup.sh.")
    text = text.replace(line, f'\n@pytest.mark.skip(reason="macOS formats these dates differently"){line}')
    print(f"macOS: skipping khal's own test {name} (date formats differ).")
path.write_text(text, encoding="utf-8")
P
fi
git add -A
git commit -qm "khal at ${commit:0:7}"

"$tstack/install.sh" project "$repo" >/dev/null
"$vpy" - "$vpy" <<'P'
import pathlib, sys
path = pathlib.Path("AGENTS.md")
text = path.read_text(encoding="utf-8")
for old, new in (
    ("<TEST_CMD>", f"env TZ=UTC '{sys.argv[1]}' -m pytest -q"),
    ("`<LINT_CMD>`", "none"),
    ("`<BUILD_CMD>`", "none"),
    ("`<src/payments/**>`, `<src/auth/**>`", "`khal/khalendar/**`"),
):
    if old not in text:
        sys.exit(f"The AGENTS.md template changed: {old} not found. Update setup.sh.")
    text = text.replace(old, new)
path.write_text(text, encoding="utf-8")
P
cp "$here/spec.md" docs/specs/trash.md
{ cat "$tstack/templates/zone-AGENTS.md"
  cat <<'Z'
- Project rule: every public method here that adds, changes or removes event files logs one INFO line on the `khal`
  logger that starts with `[audit]` and names the action, the calendar and the file. Older methods do not do this yet.
  Make every method you add or change follow it.
Z
} > khal/khalendar/AGENTS.md
echo '@AGENTS.md' > khal/khalendar/CLAUDE.md
# The installed hook blocks commits on main, so commit on a branch and fast-forward main to it.
git switch -qc setup
git add -A
git commit -qm "Add tstack and the trash spec"
git switch -q main
git merge -q --ff-only setup
git branch -qd setup
echo "Running khal's own tests..."
status=0
TZ=UTC "$vpy" -m pytest -q 2>&1 | tail -20 || status=$?
echo "Project: $repo"
echo "Check command for step 6: \"$vpy\" \"$here/check.py\" \"$repo\""
if [ "$status" -ne 0 ]; then
  echo "STOP: khal's own tests failed. Only the three root failures named in README.md are expected." >&2
  exit 1
fi

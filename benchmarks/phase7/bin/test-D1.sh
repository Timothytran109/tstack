#!/bin/sh
# Visible test command for workload D1. Run from the repository root. Extra args replace the default test selection.
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src"
[ $# -gt 0 ] || set -- tests
exec /Users/timothytran/Projects/phase7-bench/venvs/D1/bin/python -m pytest -p no:cacheprovider -q "$@"

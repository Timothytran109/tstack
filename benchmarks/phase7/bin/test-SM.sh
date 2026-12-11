#!/bin/sh
# Visible test command for workload SM. Run from the repository root. Extra args replace the default test selection.
export PYTHONDONTWRITEBYTECODE=1
[ $# -gt 0 ] || set -- tests
exec /Users/timothytran/Projects/phase7-bench/venvs/SM/bin/python -m pytest -p no:cacheprovider -q "$@"

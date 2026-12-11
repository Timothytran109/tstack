#!/bin/sh
# Visible test command for workload I1. Run from the repository root. Extra args replace the default test selection.
export PYTHONDONTWRITEBYTECODE=1
export MPLBACKEND=Agg
[ $# -gt 0 ] || set -- --continue-on-collection-errors tests
exec /Users/timothytran/Projects/phase7-bench/venvs/I1/bin/python -m pytest -p no:cacheprovider -q "$@"

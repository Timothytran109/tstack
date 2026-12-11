#!/bin/sh
# Visible test command for workload I2. Run from the repository root. Extra args replace the default test selection.
export PYTHONDONTWRITEBYTECODE=1
[ $# -gt 0 ] || set -- tests
exec /Users/timothytran/Projects/phase7-bench/venvs/I2/bin/python -m pytest -p no:cacheprovider -q --no-cov "$@"

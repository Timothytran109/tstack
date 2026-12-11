#!/bin/sh
# Visible test command for workload S1. Run from the repository root. Extra args replace the default test selection.
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/lib:$PWD/test/lib"
[ $# -gt 0 ] || set -- test/units/plugins/lookup/test_password.py
exec /Users/timothytran/Projects/phase7-bench/venvs/S1/bin/python -m pytest -p no:cacheprovider -q -c test/lib/ansible_test/_data/pytest/config/default.ini "$@"

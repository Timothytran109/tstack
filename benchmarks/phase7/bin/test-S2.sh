#!/bin/sh
# Visible test command for workload S2. Run from the repository root. Extra args replace the default test selection.
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/lib:$PWD/test/lib"
[ $# -gt 0 ] || set -- test/units/plugins/callback/test_callback.py
exec /Users/timothytran/Projects/phase7-bench/venvs/S2/bin/python -m pytest -p no:cacheprovider -q -c test/lib/ansible_test/_data/pytest.ini "$@"

#!/usr/bin/env bash
# Asks the read-only Copilot estimator to size a task. Usage: copilot-estimate.sh docs/specs/T-13.md
# UNTESTED against your Copilot CLI version: check flags with `copilot --help` first.
set -eu
spec=${1:?usage: copilot-estimate.sh <spec-or-task-file>}
copilot --agent estimator -p "Estimate the task in $spec" --deny-tool='write' --deny-tool='shell'

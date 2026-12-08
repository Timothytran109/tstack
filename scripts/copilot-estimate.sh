#!/usr/bin/env bash
# Asks the read-only Copilot estimator to size a task. Usage: copilot-estimate.sh docs/specs/T-13.md
# Flags and tool names checked against `copilot --help` for CLI 1.0.123. One end-to-end run on a
# Mac (2026-12-08) returned an estimate, changed no files and used 0.37 AI credits.
set -eu
spec=${1:?usage: copilot-estimate.sh <spec-or-task-file>}
if [ ! -f "$spec" ]; then
    printf 'copilot-estimate.sh: spec file does not exist or is not a regular file: %s\n' "$spec" >&2
    exit 1
fi

if ! command -v copilot >/dev/null 2>&1; then
    printf 'copilot-estimate.sh: Copilot CLI (copilot) is not installed or is not on PATH\n' >&2
    exit 1
fi

copilot --agent estimator -p "Estimate the task in $spec" --deny-tool='write' --deny-tool='shell'

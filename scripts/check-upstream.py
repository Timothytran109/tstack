#!/usr/bin/env python3
"""Report copied skills whose upstream changed. Reads the `- Check:` line in each skills/*/UPSTREAM.md.

  - Check: file <local file> <raw URL>   upstream file differs from the copy here
  - Check: npm <package> <pinned version> npm's latest version differs from the pin

Changes nothing. Exit 0: all current; 1: an update is available; 2: a check could not run.
"""
import argparse
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

CHECK = re.compile(r"^- Check: (file|npm) (\S+) (\S+)\s*$", re.M)


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Multiagent-workflow check-upstream"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def normalized(data):
    return data.replace(b"\r\n", b"\n")


def check_skill(folder):
    """(status, message) with status 'current', 'update' or 'error'."""
    match = CHECK.search((folder / "UPSTREAM.md").read_text(encoding="utf-8"))
    if not match:
        return "error", "no '- Check:' line in UPSTREAM.md"
    kind, first, second = match.groups()
    try:
        if kind == "file":
            local = folder / first
            if normalized(fetch(second)) == normalized(local.read_bytes()):
                return "current", f"{first} matches upstream"
            return "update", f"{first} changed upstream: {second}"
        latest = json.loads(fetch(f"https://registry.npmjs.org/{urllib.parse.quote(first, safe='@')}/latest"))
        version = latest["version"]
        if version == second:
            return "current", f"{first} {second} is the latest"
        return "update", f"{first} {second} -> {version}"
    except (OSError, ValueError, KeyError) as error:
        return "error", f"check failed: {error}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[1],
                        help="repository root (default: this repository)")
    args = parser.parse_args(argv)
    worst = 0
    folders = sorted(path.parent for path in (args.root / "skills").glob("*/UPSTREAM.md"))
    if not folders:
        print("no copied skills (no skills/*/UPSTREAM.md)")
    for folder in folders:
        status, message = check_skill(folder)
        print(f"{folder.name}: {status}: {message}")
        worst = max(worst, {"current": 0, "update": 1, "error": 2}[status])
    return worst


if __name__ == "__main__":
    sys.exit(main())

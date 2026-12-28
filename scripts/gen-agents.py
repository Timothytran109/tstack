#!/usr/bin/env python3
"""Generate provider agents from roles/*.md.

Front matter has indented entries under `claude:` and `codex:`, in that order.
`claude:` entries are copied as they are, so they can nest. `codex:` entries are
flat `key: value` lines. Start `codex:` with `description` and use TOML values
there. The filename supplies the agent name.
Prefix a body line with `[claude] ` or `[codex] ` to include it only for that
provider. Unmarked lines go to both providers.
"""

import argparse
from pathlib import Path
import sys
from textwrap import dedent


ROOT = Path(__file__).resolve().parent.parent
ROLES = ("builder", "researcher", "reviewer")


def instructions_for(body, provider):
    marker = f"[{provider}] "
    return "".join(
        line.removeprefix(marker)
        for line in body.splitlines(keepends=True)
        if line.startswith(marker) or not line.startswith(("[claude] ", "[codex] "))
    )


def render_role(role):
    source = f"roles/{role}.md"
    text = (ROOT / source).read_text(encoding="utf-8")
    settings, body = text.removeprefix("---\n").split("\n---\n", 1)
    if "'''" in body:
        raise SystemExit(f"{source}: role body contains triple single quotes ('''), "
                         "the TOML multiline literal string delimiter")
    claude_settings, codex_settings = settings.removeprefix("claude:\n").split("\ncodex:\n", 1)
    claude = (
        f"---\nname: {role}\n{dedent(claude_settings)}\n---\n"
        f"<!-- Generated from {source}. -->\n"
        f"{instructions_for(body, 'claude')}"
    )
    codex_fields = [
        line if line.startswith("#") else line.replace(": ", " = ", 1)
        for line in dedent(codex_settings).splitlines()
    ]
    codex_fields.insert(1, 'model = "@@CODEX_MODEL@@"')
    codex_header = "\n".join(codex_fields)
    codex = (
        f'# Generated from {source}.\nname = "{role}"\n{codex_header}\n'
        "developer_instructions = '''\n"
        f"{instructions_for(body, 'codex')}"
        "'''\n"
    )
    return {f"agents/claude/{role}.md": claude, f"agents/codex/{role}.toml": codex}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report stale or missing agent files")
    args = parser.parse_args()
    rendered_roles = [render_role(role) for role in ROLES]
    stale = False
    for outputs in rendered_roles:
        for relative_path, content in outputs.items():
            path = ROOT / relative_path
            expected = content.encode("utf-8")
            if args.check:
                try:
                    actual = path.read_bytes()
                except FileNotFoundError:
                    actual = None
                if actual != expected:
                    print(f"out of date: {relative_path}", file=sys.stderr)
                    stale = True
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(expected)
    return int(stale)


if __name__ == "__main__":
    sys.exit(main())

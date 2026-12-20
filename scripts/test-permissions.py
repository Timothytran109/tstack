#!/usr/bin/env python3
"""Check the installed Codex policy against the Claude deny contract."""

import ast
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
CODEX_HOME = Path(sys.argv.pop(1)).resolve()
CLAUDE = ROOT / "config/claude-settings-snippet.json"
RULES = CODEX_HOME / "rules/tstack.rules"
PROFILE = CODEX_HOME / "tstack-lead.config.toml"
CODEX = shutil.which("codex")

CLAUDE_DENIES = {
    f"{shell}({pattern})"
    for shell in ("Bash", "PowerShell")
    for pattern in ("*--no-verify*", "git push --force*", "git push * main*")
} | {"Read(./.env)", "Read(./.env.*)"}

# Cover the common literal forms. The documented gaps require other controls.
FORBIDDEN = (
    "git commit --no-verify -m checkpoint",
    "git commit -n -m checkpoint",
    "git commit -a --no-verify",
    "git merge --no-verify feat/T-55",
    "git rebase --no-verify main",
    "git am --no-verify fixture.patch",
    "git push origin --no-verify feat/T-55",
    "git push --force origin feat/T-55",
    "git push -f origin feat/T-55",
    "git push -uf origin feat/T-55",
    "git push origin --force-with-lease feat/T-55",
    "git push origin --force-if-includes feat/T-55",
    "git push origin main",
    "git push -u origin main",
    "git push upstream HEAD:refs/heads/main",
    "git push origin --set-upstream HEAD:main",
    "git push origin :main",
    "git push origin --delete main",
    "git push --all origin",
    "git push origin --mirror",
)
PERMITTED = (
    "git status --short",
    "git add sample.txt",
    "git commit -m checkpoint",
    "git push -u origin feat/T-55",
    "git push origin HEAD:refs/heads/feat/T-55",
    "git push origin --dry-run feat/T-55",
    "git push origin",
)


def codex_decision(rules, command):
    result = subprocess.run(
        [CODEX, "execpolicy", "check", "-r", str(rules), "--", *command],
        env=dict(os.environ, CODEX_HOME=str(CODEX_HOME)),
        check=True, capture_output=True, text=True, timeout=10,
    )
    return json.loads(result.stdout).get("decision")


def literal_rules(path):
    # The portable test accepts only the literal prefix_rule subset used here.
    rules = []
    for statement in ast.parse(path.read_text(encoding="utf-8")).body:
        call = statement.value
        if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                or call.func.id != "prefix_rule" or call.args):
            raise ValueError("expected a literal prefix_rule")
        kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
        if kwargs.keys() != {"pattern", "decision"} or kwargs["decision"] != "forbidden":
            raise ValueError("expected a forbidden prefix_rule with a pattern")
        rules.append([token if isinstance(token, list) else [token] for token in kwargs["pattern"]])
    return rules


def profile_denies(path):
    section = ""
    denies = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("["):
            section = line
        elif section == '[permissions.tstack.filesystem.":workspace_roots"]' and "=" in line:
            glob, access = line.split("=", 1)
            if json.loads(access) == "deny":
                denies.add(json.loads(glob))
    return denies


class PermissionParity(unittest.TestCase):
    def check_claude(self, document):
        self.assertCountEqual(document["permissions"]["deny"], CLAUDE_DENIES)

    def check_profile(self, profile):
        self.assertEqual(profile_denies(profile), {"**/.env", "**/.env.*"})

    def check_rules(self, path):
        patterns = [] if CODEX else literal_rules(path)
        for example in (*FORBIDDEN, *PERMITTED):
            command = example.split()
            if CODEX:
                matches = codex_decision(path, command) == "forbidden"
            else:
                matches = any(
                    len(pattern) <= len(command)
                    and all(token in choices for token, choices in zip(command, pattern))
                    for pattern in patterns
                )
            self.assertEqual(matches, example in FORBIDDEN, example)

    def test_claude_deny_contract(self):
        document = json.loads(CLAUDE.read_text(encoding="utf-8"))
        self.check_claude(document)
        document["permissions"]["deny"].remove("Bash(git push --force*)")
        with self.assertRaises(AssertionError):
            self.check_claude(document)

    def test_installed_environment_file_denies(self):
        self.check_profile(PROFILE)
        with tempfile.TemporaryDirectory() as tmp:
            original = PROFILE.read_text(encoding="utf-8")
            settings, _, profile_definition = original.partition("[permissions.tstack]")
            self.assertIn('default_permissions = "tstack"', settings.splitlines())
            self.assertIn('approval_policy = "on-request"', settings.splitlines())
            self.assertIn('approvals_reviewer = "auto_review"', settings.splitlines())
            self.assertIn('extends = ":workspace"', profile_definition.splitlines())
            profile = Path(tmp) / "profile.toml"
            profile.write_text(original.replace('"**/.env.*" = "deny"', ""), encoding="utf-8")
            with self.assertRaises(AssertionError):
                self.check_profile(profile)
            if CODEX:
                (Path(tmp) / "config.toml").write_text(original, encoding="utf-8")
                result = subprocess.run(
                    [CODEX, "app-server", "--strict-config", "--print-startup-config"],
                    env=dict(os.environ, CODEX_HOME=tmp), capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 0, result.stderr or result.stdout)

    def test_installed_command_denies(self):
        self.check_rules(RULES)

    def test_command_check_detects_a_missing_deny_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            rules = Path(tmp) / "mutated.rules"
            original = RULES.read_text(encoding="utf-8")
            rules.write_text(original.replace('"--no-verify"', '"--verify"', 1), encoding="utf-8")
            with self.assertRaisesRegex(AssertionError, "git commit --no-verify"):
                self.check_rules(rules)


if __name__ == "__main__":
    if not CODEX:
        print("Codex CLI unavailable; command checks use literal prefix rules only.", file=sys.stderr)
    unittest.main()

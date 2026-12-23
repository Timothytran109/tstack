# Upstream
- Source: https://github.com/addyosmani/agent-skills/tree/main/skills/security-and-hardening (Addy Osmani)
- Commit: 702dac3bb2282d8c88c003acb15070e21331cd08 (fetched 2026-12-23)
- License: MIT (`LICENSE`, copied from the repository root)
- Local changes: two, in `references/hardening-patterns.md`. The API response example names the public fields
  instead of removing the private ones. The committed-secret paragraph tells an agent to report, not to
  rotate keys or rewrite history. `SKILL.md` is unchanged so the check below works; where it says to rotate
  a secret, the builder role's rule wins. Keep both changes when you update.
- It mentions two skills that are not installed here
  (`observability-and-instrumentation`, `debugging-and-error-recovery`); ignore those mentions.
- Check: file SKILL.md https://raw.githubusercontent.com/addyosmani/agent-skills/main/skills/security-and-hardening/SKILL.md
- Update: copy the folder, `references/` included, from a newer commit through a reviewed PR and change the
  commit line above. The check compares only `SKILL.md`.

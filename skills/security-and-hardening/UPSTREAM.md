# Upstream
- Source: https://github.com/addyosmani/agent-skills/tree/main/skills/security-and-hardening (Addy Osmani)
- Commit: 702dac3bb2282d8c88c003acb15070e21331cd08 (fetched 2026-12-23)
- License: MIT (`LICENSE`, copied from the repository root)
- Local changes: four. In `SKILL.md` and `references/hardening-patterns.md`, an agent reports an exposed secret
  and never rotates keys or rewrites history. In `references/hardening-patterns.md`, the API response example
  names the public fields instead of removing the private ones. In `SKILL.md`, the response rule says the same: a
  response returns only named public fields.
- Untouched original: `upstream/security-and-hardening/SKILL.md` in this repository. It is outside `skills/`, so it
  is never installed. The check compares that copy.
- It mentions two skills that are not installed here
  (`observability-and-instrumentation`, `debugging-and-error-recovery`); ignore those mentions.
- Check: file ../../upstream/security-and-hardening/SKILL.md https://raw.githubusercontent.com/addyosmani/agent-skills/main/skills/security-and-hardening/SKILL.md
- Update: through a reviewed PR, replace the untouched original, copy the folder (`references/` included) from the
  same commit, make the four local changes again and change the commit line above. The check covers only
  `SKILL.md`.

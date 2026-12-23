"""Read the Full Self-Coding switch from the target project's root."""
import re
from pathlib import Path


DECLARATION = re.compile(r"(?:(?:[-+*]|[0-9]{1,9}[.)])[ \t]+)?Full Self-Coding\s*:", re.IGNORECASE)
FENCE = re.compile(r"(`{3,}|~{3,})(.*)")
ON = "Full Self-Coding: on"
OFF = "Full Self-Coding: off"


class ModeError(ValueError):
    """The project's mode declaration is invalid."""


def mode_enabled(root) -> bool:
    path = Path(root) / "AGENTS.md"
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise ModeError(f"{path}: could not read the mode declaration ({exc})") from exc

    enabled = None
    fence = ""
    for line in lines:
        line = line.strip()
        marker = FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2]:
                fence = ""
            continue
        if marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
        elif DECLARATION.match(line):
            if enabled is not None or line not in (ON, OFF):
                raise ModeError(f"{path}: use exactly one line `{ON}` or `{OFF}`")
            enabled = line == ON
    return enabled is True

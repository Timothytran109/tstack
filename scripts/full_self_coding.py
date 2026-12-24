"""Read the Full Self-Coding switch from the target project's root."""
import codecs
import re
from pathlib import Path


DECLARATION = re.compile(r"(?:(?:[-+*]|[0-9]{1,9}[.)])[ \t]+)?Full Self-Coding\s*:", re.IGNORECASE)
FENCE = re.compile(r"(`{3,}|~{3,})(.*)")
# An inline code span, or the start of a comment.
SPAN_OR_COMMENT = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)|<!--")
ON = "Full Self-Coding: on"
OFF = "Full Self-Coding: off"


class ModeError(ValueError):
    """The project's mode declaration is invalid."""


def mode_enabled(root) -> bool:
    path = Path(root) / "AGENTS.md"
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise ModeError(f"{path}: could not read the mode declaration ({exc})") from exc

    # Windows PowerShell 5 writes UTF-16 with a byte order mark.
    utf16 = data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
    lines = data.decode("utf-16" if utf16 else "utf-8-sig", errors="replace").splitlines()

    enabled = None
    fence = ""
    comment = False
    for raw in lines:
        line = raw.strip()
        indented = raw.expandtabs(4).startswith("    ")  # Markdown indented code
        marker = None if indented else FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2]:
                fence = ""
            continue
        if not comment:
            if indented:
                continue
            if marker and (marker[1][0] == "~" or "`" not in marker[2]):
                fence = marker[1]
                continue
        text = line
        visible = ""
        while text:
            if comment:
                _, closed, text = text.partition("-->")
                comment = not closed
            else:
                match = SPAN_OR_COMMENT.search(text)
                visible += text[:match.start()] if match else text
                text = text[match.end():] if match else ""
                comment = bool(match) and match[0] == "<!--"
        if DECLARATION.match(visible.strip()):
            if enabled is not None or line not in (ON, OFF):
                raise ModeError(f"{path}: use exactly one line `{ON}` or `{OFF}`")
            enabled = line == ON
    return enabled is True

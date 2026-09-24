"""Generators of the Erlang code derived from the list of POSIX error codes."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from ..constants import ERRNO_ALIASES, ERRNO_HRL_FILE_PATH, ERRNOS, INDENT
from .utils import write_to_file

MAX_LINE_LENGTH = 80


def generate_errno_hrl(template: str) -> None:
    """Generate errno.hrl with a macro for every errno code (and alias)."""
    errno_macros = "\n".join(f"-define({code}, {code.lower()})." for code in ERRNOS)
    alias_macros = "\n".join(f"-define({alias}, ?{code})." for alias, code in ERRNO_ALIASES.items())
    content = template.format(errno_macros=errno_macros, errno_alias_macros=alias_macros)
    write_to_file(ERRNO_HRL_FILE_PATH, content)


def build_errno_type() -> str:
    """Build the `errno()` type spec — every errno code plus ?OK."""
    alternatives = ["?OK", *(f"?{code}" for code in ERRNOS)]
    lines = []
    line_alternatives: list[str] = []
    for alternative in alternatives:
        candidate = INDENT + " | ".join([*line_alternatives, alternative]) + " |"
        if line_alternatives and len(candidate) > MAX_LINE_LENGTH:
            lines.append(INDENT + " | ".join(line_alternatives) + " |")
            line_alternatives = []
        line_alternatives.append(alternative)
    lines.append(INDENT + " | ".join(line_alternatives) + ".")
    return "\n".join(["-type errno() ::", *lines])


def build_is_posix_code_clauses() -> str:
    """Build `is_posix_code/1` clauses — true for errno codes, false otherwise (also ?OK)."""
    clauses = [f"is_posix_code(?{code}) -> true;" for code in ERRNOS]
    clauses.append("is_posix_code(_) -> false.")
    return "\n".join(clauses)

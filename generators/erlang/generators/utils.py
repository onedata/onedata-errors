"""Common utilities for generators."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from ..constants import INDENT

MAX_LINE_LENGTH = 80


def write_to_file(file_path: str, content: str) -> None:
    """Write content to file with UTF-8 encoding."""
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def build_union_type(type_name: str, alternatives: list[str]) -> str:
    """Build the spec of an Erlang union type, wrapped at MAX_LINE_LENGTH."""
    lines = []
    line_alternatives: list[str] = []
    for alternative in alternatives:
        candidate = INDENT + " | ".join([*line_alternatives, alternative]) + " |"
        if line_alternatives and len(candidate) > MAX_LINE_LENGTH:
            lines.append(INDENT + " | ".join(line_alternatives) + " |")
            line_alternatives = []
        line_alternatives.append(alternative)
    lines.append(INDENT + " | ".join(line_alternatives) + ".")
    return "\n".join([f"-type {type_name}() ::", *lines])

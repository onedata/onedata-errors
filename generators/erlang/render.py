"""Reading the templates of the generated files, and helpers of the Erlang code they share."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import os

from .constants import INDENT

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
MAX_LINE_LENGTH = 80


def read_template(name: str) -> str:
    """Return the text of the template `name` in `templates/`."""
    with open(os.path.join(TEMPLATES_DIR, name), encoding="utf-8") as f:
        return f.read()


def union_type(type_name: str, alternatives: list[str]) -> str:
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

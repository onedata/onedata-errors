"""Reading the templates of the generated files, and helpers of the Erlang code they share."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import os
import re

from .constants import INDENT

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
MAX_LINE_LENGTH = 80


def fill_template(name: str, **values: str) -> str:
    """Return the template `name` of `templates/` with each `{key}` of `values` replaced.

    Raises:
        ValueError: The template lacks one of the keys.
    """
    with open(os.path.join(TEMPLATES_DIR, name), encoding="utf-8") as f:
        template = f.read()
    missing = [key for key in values if "{" + key + "}" not in template]
    if missing:
        placeholders = ", ".join("{" + key + "}" for key in missing)
        raise ValueError(f"Template {name} has no {placeholders}")
    return substitute(template, values)


def substitute(text: str, values: dict[str, str]) -> str:
    """Replace each `{key}` of `values` in `text`; a value put in is not searched again."""
    if not values:
        return text
    pattern = re.compile("|".join(re.escape("{" + key + "}") for key in values))
    return pattern.sub(lambda match: values[match.group(0)[1:-1]], text)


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

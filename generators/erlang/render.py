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
# the Erlang of the templates has no lowercase word alone in braces
TEMPLATE_PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")
# a macro that a template defines itself, as `-define(NAME, …)` or `-define(NAME(Args), …)`
TEMPLATE_DEFINE_RE = re.compile(r"-define\((\w+)")


def fill_template(name: str, **values: str) -> str:
    """Return the template `name` of `templates/` with each `{key}` of `values` replaced.

    Raises:
        ValueError: The template lacks one of the keys, or has a placeholder that none fills.
    """
    with open(os.path.join(TEMPLATES_DIR, name), encoding="utf-8") as f:
        template = f.read()
    missing = [key for key in values if "{" + key + "}" not in template]
    if missing:
        placeholders = ", ".join("{" + key + "}" for key in missing)
        raise ValueError(f"Template {name} has no {placeholders}")
    unfilled = sorted(set(TEMPLATE_PLACEHOLDER_RE.findall(template)) - values.keys())
    if unfilled:
        placeholders = ", ".join("{" + key + "}" for key in unfilled)
        raise ValueError(f"Template {name} has {placeholders}, which nothing fills")
    return substitute(template, values)


def template_macros() -> set[str]:
    """Return the names of the macros that the templates define themselves."""
    macros: set[str] = set()
    for name in sorted(os.listdir(TEMPLATES_DIR)):
        with open(os.path.join(TEMPLATES_DIR, name), encoding="utf-8") as f:
            macros.update(TEMPLATE_DEFINE_RE.findall(f.read()))
    return macros


def substitute(text: str, values: dict[str, str]) -> str:
    """Replace each `{key}` of `values` in `text`; a value put in is not searched again."""
    if not values:
        return text
    pattern = re.compile("|".join(re.escape("{" + key + "}") for key in values))
    return pattern.sub(lambda match: values[match.group(0)[1:-1]], text)


def escape_text(text: str) -> str:
    """Return `text` for an Erlang string or binary literal: backslashes, quotes and newlines
    escaped, the backslashes first."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def binary_literal(text: str) -> str:
    """Return the Erlang binary of `text`, encoded as UTF-8 when it goes beyond ASCII."""
    # without /utf8, a binary literal keeps only the low byte of each character
    encoding = "" if text.isascii() else "/utf8"
    return f'<<"{escape_text(text)}"{encoding}>>'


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

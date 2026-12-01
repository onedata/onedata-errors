"""The errors.erl interface module."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from .errno import is_posix_code_clauses, posix_codes_clause
from .render import fill_template


def errors_erl() -> str:
    """Return errors.erl."""
    return fill_template(
        "errors.erl.template",
        is_posix_code_clauses=is_posix_code_clauses(),
        posix_codes_clause=posix_codes_clause(),
    )

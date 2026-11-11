"""Tests of the Erlang code generated from the list of POSIX error codes."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import re

from generators.erlang.constants import ERRNO_ALIASES, ERRNOS
from generators.erlang.generators.errno_codes import (
    build_errno_type,
    build_is_posix_code_clauses,
    build_posix_codes_clause,
)
from generators.erlang.generators.utils import MAX_LINE_LENGTH

MACRO_RE = re.compile(r"\?(\w+)")


def test_errnos_are_unique_errno_names() -> None:
    assert len(set(ERRNOS)) == len(ERRNOS)
    assert all(re.fullmatch(r"E[A-Z0-9]+", code) for code in ERRNOS)


def test_aliases_point_to_errnos() -> None:
    for alias, code in ERRNO_ALIASES.items():
        assert alias not in ERRNOS
        assert code in ERRNOS


def test_errno_type_covers_ok_and_all_errnos() -> None:
    errno_type = build_errno_type()

    assert MACRO_RE.findall(errno_type) == ["OK", *ERRNOS]
    assert errno_type.endswith(".")
    assert all(len(line) <= MAX_LINE_LENGTH for line in errno_type.splitlines())


def test_is_posix_code_accepts_only_errnos() -> None:
    *errno_clauses, fallback_clause = build_is_posix_code_clauses().splitlines()

    # ?OK is a success status, not an error code
    assert errno_clauses == [f"is_posix_code(?{code}) -> true;" for code in ERRNOS]
    assert fallback_clause == "is_posix_code(_) -> false."


def test_posix_codes_lists_all_errnos() -> None:
    posix_codes = build_posix_codes_clause()

    # ?OK is a success status, not an error code
    assert MACRO_RE.findall(posix_codes) == list(ERRNOS)
    assert posix_codes.startswith("posix_codes() -> [")
    assert posix_codes.endswith("].")
    assert all(len(line) <= MAX_LINE_LENGTH for line in posix_codes.splitlines())

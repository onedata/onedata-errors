"""The Erlang code derived from the list of POSIX error codes."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from .constants import ERRNO_ALIASES, ERRNOS, INDENT
from .render import read_template, union_type


def errno_hrl() -> str:
    """Return errno.hrl, with a macro for every errno code (and alias)."""
    errno_macros = "\n".join(f"-define({code}, {code.lower()})." for code in ERRNOS)
    alias_macros = "\n".join(f"-define({alias}, ?{code})." for alias, code in ERRNO_ALIASES.items())
    return read_template("errno.hrl.template").format(
        errno_macros=errno_macros, errno_alias_macros=alias_macros
    )


def errno_type() -> str:
    """Build the `errno()` type spec — every errno code plus ?OK."""
    return union_type("errno", ["?OK", *(f"?{code}" for code in ERRNOS)])


def is_posix_code_clauses() -> str:
    """Build `is_posix_code/1` clauses — true for errno codes, false otherwise (also ?OK)."""
    clauses = [f"is_posix_code(?{code}) -> true;" for code in ERRNOS]
    clauses.append("is_posix_code(_) -> false.")
    return "\n".join(clauses)


def posix_codes_clause() -> str:
    """Build the `posix_codes/0` clause — the list of all errno codes, without ?OK."""
    codes = ",\n".join(f"{INDENT}?{code}" for code in ERRNOS)
    return f"posix_codes() -> [\n{codes}\n]."

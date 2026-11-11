"""Generator for errors.erl interface module."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from ..constants import ERRORS_ERL_FILE_PATH
from .errno_codes import build_is_posix_code_clauses, build_posix_codes_clause
from .utils import write_to_file


def generate_errors_interface_module(template: str) -> None:
    """Generate errors.erl interface module from template."""
    erl_content = template.format(
        is_posix_code_clauses=build_is_posix_code_clauses(),
        posix_codes_clause=build_posix_codes_clause(),
    )
    write_to_file(ERRORS_ERL_FILE_PATH, erl_content)

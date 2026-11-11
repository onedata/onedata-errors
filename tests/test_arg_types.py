"""Tests of the table of argument types and of loading an argument."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import re
from dataclasses import fields

import pytest

from generators.erlang.arg_types import ARG_TYPES
from generators.erlang.definitions import _load_arg

# a misspelt variable would stay in the Erlang as it is, unnoticed until ctool compiles it
PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")
VARIABLES = {"to_json": {"value"}, "from_json": {"json"}, "to_print": {"value", "json"}}


@pytest.mark.parametrize("name", sorted(ARG_TYPES))
def test_expressions_use_only_their_variables(name: str) -> None:
    arg_type = ARG_TYPES[name]
    for field in fields(arg_type):
        if field.name in VARIABLES:
            used = set(PLACEHOLDER_RE.findall(getattr(arg_type, field.name)))
            assert used and used <= VARIABLES[field.name], field.name


def test_print_if_null_requires_a_nullable_argument() -> None:
    with pytest.raises(ValueError, match="authError"):
        _load_arg({"name": "authError", "type": "Binary", "print_if_null": "no details"})

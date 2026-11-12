"""Tests of the table of argument types and of loading an argument."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import pytest

from generators.erlang.arg_types import ArgType
from generators.erlang.definitions import _load_arg


@pytest.mark.parametrize(
    "fields",
    [
        {"to_json": "m:f({valeu})"},
        {"to_json": "m:f({json})"},
        {"from_json": "m:f({value})"},
        {"to_print": "m:f({value}, {other})"},
        {"to_print": '<<"text">>'},
    ],
)
def test_expression_with_a_wrong_placeholder_is_refused(fields: dict[str, str]) -> None:
    with pytest.raises(ValueError, match=next(iter(fields))):
        ArgType(fmt_control_sequence="~ts", **fields)


def test_expression_tells_whether_it_has_code() -> None:
    identity = ArgType()
    coded = ArgType(to_json="m:to({value})", from_json="m:from({json})", to_print="{json}")

    assert (identity.has_to_json_code, identity.has_from_json_code) == (False, False)
    assert (identity.prints_value, identity.prints_json) == (True, False)
    assert (coded.has_to_json_code, coded.has_from_json_code) == (True, True)
    assert (coded.prints_value, coded.prints_json) == (False, True)


def test_print_if_null_requires_a_nullable_argument() -> None:
    with pytest.raises(ValueError, match="authError"):
        _load_arg({"name": "authError", "type": "Binary", "print_if_null": "no details"})

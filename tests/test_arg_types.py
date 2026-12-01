"""Tests of the table of argument types and of loading an argument."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import pytest

from generators.erlang.arg_types import ARG_TYPES, ArgType, resolve
from generators.erlang.definitions import NAMED_TYPES, TypeRef, _load_arg


def test_erlang_table_has_code_for_every_named_type_of_the_format() -> None:
    assert set(ARG_TYPES) == NAMED_TYPES


@pytest.mark.parametrize(
    "element", [TypeRef("Integer"), TypeRef("TokenType"), TypeRef("List", TypeRef("Binary"))]
)
def test_list_of_elements_not_printed_as_json_text_is_refused(element: TypeRef) -> None:
    with pytest.raises(ValueError, match="must print as their JSON form"):
        resolve(TypeRef("List", element))


def test_type_without_erlang_code_is_refused() -> None:
    with pytest.raises(ValueError, match="no code for the type Nope"):
        resolve(TypeRef("Nope"))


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


def test_enum_quotes_a_value_that_erlang_reads_as_a_keyword() -> None:
    enum = resolve(TypeRef("Enum", values=("begin", "write")))

    assert "'begin' -> <<\"begin\">>" in enum.to_json
    assert "<<\"begin\">> -> 'begin'" in enum.from_json
    assert ' write -> <<"write">>' in enum.to_json


def test_print_if_null_requires_a_nullable_argument() -> None:
    with pytest.raises(ValueError, match="authError"):
        _load_arg({"name": "authError", "type": "Binary", "print_if_null": "no details"})

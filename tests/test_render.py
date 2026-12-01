"""Tests of filling the templates of the generated files."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import pytest

from generators.erlang.render import binary_literal, fill_template, substitute


def test_template_without_a_given_key_stops_the_generator() -> None:
    with pytest.raises(ValueError, match=r"errno\.hrl\.template has no \{nothing\}"):
        fill_template("errno.hrl.template", errno_macros="", errno_alias_macros="", nothing="")


def test_placeholder_without_a_value_stops_the_generator() -> None:
    with pytest.raises(
        ValueError, match=r"errno\.hrl\.template has \{errno_alias_macros\}, which nothing fills"
    ):
        fill_template("errno.hrl.template", errno_macros="")


def test_erlang_braces_stay_as_written() -> None:
    assert substitute("{error, {key}}", {"key": "Reason"}) == "{error, Reason}"


def test_value_put_in_is_not_searched_again() -> None:
    assert substitute("{a} {b}", {"a": "{b}", "b": "x"}) == "{b} x"


def test_no_values_leave_the_text() -> None:
    assert substitute("{a}", {}) == "{a}"


def test_binary_literal_of_text_beyond_ascii_is_utf8() -> None:
    # erlc compiles <<"zażółć">> without a warning, keeping only each character's low byte
    assert binary_literal("zażółć") == '<<"zażółć"/utf8>>'
    assert binary_literal("plain") == '<<"plain">>'

"""Tests of the discovery of error argument types."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from types import ModuleType

import pytest

from generators.erlang.error_args.loader import create_error_arg, find_types_defined_in
from generators.erlang.error_args.types.binary import Binary


def test_type_imported_by_a_module_is_not_one_of_its_types() -> None:
    module = ModuleType("generators.erlang.error_args.types.my_binary")

    class MyBinary(Binary):
        """A type that inherits from another one."""

    MyBinary.__module__ = module.__name__
    module.Binary = Binary  # what `from .binary import Binary` leaves in the module
    module.MyBinary = MyBinary

    assert find_types_defined_in(module) == [MyBinary]


def test_print_if_null_requires_a_nullable_argument() -> None:
    with pytest.raises(ValueError, match="authError"):
        create_error_arg({"name": "authError", "type": "Binary", "print_if_null": "no details"})

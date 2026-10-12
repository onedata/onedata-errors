"""Module for automatic loading of error argument types."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import importlib
import pkgutil
from pathlib import Path
from types import ModuleType

from . import types
from .base import ErrorArgType
from .registry import TypeRegistry


class TypeLoader:
    """Class for loading and registering error argument types."""

    _types_loaded: bool = False

    @classmethod
    def load_types(cls) -> None:
        """Automatically load and register all error argument types."""
        if cls._types_loaded:
            return

        types_dir = Path(types.__file__).parent

        for module_info in pkgutil.iter_modules([str(types_dir)]):
            module = importlib.import_module(
                f"generators.erlang.error_args.types.{module_info.name}"
            )

            for error_type in find_types_defined_in(module):
                TypeRegistry.register(error_type)

        cls._types_loaded = True

    @classmethod
    def are_types_loaded(cls) -> bool:
        """Check if types have been loaded."""
        return cls._types_loaded


def create_error_arg(arg_yaml: dict) -> ErrorArgType:
    """Create error argument from YAML definition."""
    TypeLoader.load_types()

    nullable = arg_yaml.get("nullable", False)
    print_if_null = arg_yaml.get("print_if_null")
    # the text is generated for a nullable argument only: without this it would be dropped
    if print_if_null is not None and not nullable:
        raise ValueError(
            f"Argument '{arg_yaml['name']}' sets print_if_null, which requires nullable: true"
        )

    return TypeRegistry.create(
        type_name=arg_yaml["type"],
        name=arg_yaml["name"],
        nullable=nullable,
        print_if_null=print_if_null,
    )


def find_types_defined_in(module: ModuleType) -> list[type[ErrorArgType]]:
    """Find the error argument types that a module defines (not the ones it only imports)."""
    return [
        attr
        for attr in vars(module).values()
        if isinstance(attr, type)
        and issubclass(attr, ErrorArgType)
        and attr.__module__ == module.__name__
    ]

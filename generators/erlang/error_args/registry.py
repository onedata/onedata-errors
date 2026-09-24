"""Registry for error argument types."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"


from .base import ErrorArgType


class TypeRegistry:
    """Registry for error argument types."""

    _types: dict[str, type[ErrorArgType]] = {}

    @classmethod
    def register(cls, error_type: type[ErrorArgType]) -> None:
        """Register a new error argument type."""
        type_name = error_type.type_name()
        if type_name in cls._types:
            raise ValueError(f"Type {type_name} is already registered")

        cls._types[type_name] = error_type

    @classmethod
    def get(cls, type_name: str) -> type[ErrorArgType]:
        """Get error argument type by name."""
        if type_name not in cls._types:
            raise ValueError(f"Unknown error argument type: {type_name}")

        return cls._types[type_name]

    @classmethod
    def create(
        cls, type_name: str, *, name: str, nullable: bool, print_if_null: str | None
    ) -> ErrorArgType:
        """Create new instance of error argument type."""
        type_class = cls.get(type_name)
        return type_class(name=name, nullable=nullable, print_if_null=print_if_null)

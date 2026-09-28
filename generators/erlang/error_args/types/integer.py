"""Integer error argument type."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from typing import ClassVar

from ..base import ErrorArgType


class Integer(ErrorArgType):
    """Integer type."""

    fmt_control_sequence: ClassVar[str] = "~B"

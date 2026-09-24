"""Module responsible for loading and managing templates."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import os
from typing import NamedTuple

from ..constants import TEMPLATES_DIR


class Templates(NamedTuple):
    errors_hrl: str
    error_attrs_hrl: str
    errors_erl: str
    od_error: str
    error: str
    errno_hrl: str


def load_templates() -> Templates:
    return Templates(
        errors_hrl=_read_template("errors.hrl.template"),
        error_attrs_hrl=_read_template("error_attrs.hrl.template"),
        errors_erl=_read_template("errors.erl.template"),
        od_error=_read_template("od_error.erl.template"),
        error=_read_template("error.erl.template"),
        errno_hrl=_read_template("errno.hrl.template"),
    )


def _read_template(template_name: str) -> str:
    with open(os.path.join(TEMPLATES_DIR, template_name), encoding="utf-8") as f:
        return f.read()

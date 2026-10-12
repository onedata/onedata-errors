"""Module responsible for loading error definitions from YAML files."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import os
from typing import Any

import yaml

from ..constants import ERRNOS, ERROR_DEFINITION_FILE_EXTENSION, ERROR_DEFINITIONS_ROOT_DIR
from ..error_args.loader import create_error_arg
from ..error_definitions import MacroRef, OdError, OdErrorCtx, OdErrorGroup


def load_error_definitions() -> list[OdErrorGroup]:
    """Loads all error definitions groups from definitions directory."""
    error_groups = [
        _create_error_group(parent_dir_path, sorted(file_names))
        for parent_dir_path, _, file_names in os.walk(ERROR_DEFINITIONS_ROOT_DIR)
        if file_names
    ]
    return sorted(error_groups, key=lambda x: x.name)


def _create_error_group(parent_dir_path: str, file_names: list[str]) -> OdErrorGroup:
    od_errors = []
    for file_name in file_names:
        od_error = _load_error_definition(os.path.join(parent_dir_path, file_name))
        if od_error:
            od_errors.append(od_error)

    return OdErrorGroup(
        name=os.path.relpath(parent_dir_path, ERROR_DEFINITIONS_ROOT_DIR),
        errors=od_errors,
    )


def _load_error_definition(yaml_definition_path: str) -> OdError | None:
    # a definition under another extension would otherwise be read, or skipped, unnoticed
    if not yaml_definition_path.endswith(ERROR_DEFINITION_FILE_EXTENSION):
        raise ValueError(
            f"Unexpected file {yaml_definition_path}. "
            f"Error definitions must be {ERROR_DEFINITION_FILE_EXTENSION} files"
        )

    yaml_data = _read_yaml_file(yaml_definition_path)
    error_name = _extract_error_name(yaml_definition_path)
    try:
        args = [create_error_arg(arg) for arg in yaml_data.get("args", [])]
    except ValueError as e:
        # the argument alone doesn't say which definition it is in
        raise ValueError(f"{e} in {yaml_definition_path}") from e

    # TODO VFS-12637 - remove this case after removing deprecated errors
    if yaml_data.get("deprecated", False):
        return None

    # Validate errno if present
    errno = yaml_data.get("errno")
    if errno is not None and errno not in ERRNOS:
        raise ValueError(
            f"Invalid errno '{errno}' in {yaml_definition_path}. "
            f"Must be one of: {', '.join(ERRNOS)}"
        )

    return OdError(
        name=error_name,
        type=f"od_error_{error_name}",
        id=yaml_data["id"],
        description=yaml_data["description"],
        http_code=yaml_data["http_code"],
        args=args,
        ctx=_load_error_ctx(yaml_data),
        to_json_impl=yaml_data.get("x-erl-to_json"),
        from_json_impl=yaml_data.get("x-erl-from_json"),
        errno=errno,
        to_errno_impl=yaml_data.get("x-erl-to_errno"),
    )


def _read_yaml_file(file_path: str) -> dict[str, Any]:
    with open(file_path, encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f)
    return data


def _extract_error_name(file_path: str) -> str:
    return os.path.splitext(os.path.basename(file_path))[0]


def _load_error_ctx(yaml_data: dict) -> OdErrorCtx:
    includes = []
    macros = []

    if "x-erl-headers" in yaml_data:
        headers = yaml_data["x-erl-headers"]
        includes = headers.get("include", [])
        macros = [_load_macro(macro_yaml) for macro_yaml in headers.get("macros", [])]

    return OdErrorCtx(includes=includes, macros=macros)


def _load_macro(macro_yaml: dict) -> MacroRef:
    return MacroRef(
        alias=macro_yaml["alias"],
        ref=macro_yaml["ref"],
        fmt_control_sequence=macro_yaml.get("fmt_control_sequence", "~ts"),
    )

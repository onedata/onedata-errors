"""The od_error.erl behaviour module."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from typing import TypedDict

from .constants import HTTP_CODE_TO_MACRO, INDENT
from .definitions import OdError, OdErrorGroup
from .errno import errno_type
from .render import fill_template, union_type


class GroupTree(TypedDict):
    errors: list[OdError]
    subgroups: dict[str, GroupTree]


def od_error_erl(error_groups: list[OdErrorGroup], version: str) -> str:
    """Return od_error.erl, stamped with `version`, the commit of the definitions."""
    error_group_type_specs, error_group_type_exports = _generate_error_group_type_specs(
        error_groups
    )

    return fill_template(
        "od_error.erl.template",
        version=version,
        http_code_type=http_code_type(),
        errno_type=errno_type(),
        error_group_type_specs="\n\n".join(error_group_type_specs),
        error_group_type_exports=f",\n{INDENT}".join(error_group_type_exports),
    )


def _generate_error_group_type_specs(
    error_groups: list[OdErrorGroup],
) -> tuple[list[str], list[str]]:
    """Generate hierarchical type specs for error groups."""
    group_tree: GroupTree = {"errors": [], "subgroups": {}}
    for group in error_groups:
        path_parts = group.name.split("/")
        current_dict = group_tree
        for part in path_parts:
            if part not in current_dict["subgroups"]:
                current_dict["subgroups"][part] = {"errors": [], "subgroups": {}}
            current_dict = current_dict["subgroups"][part]

        current_dict["errors"] = group.errors

    return _generate_type_specs_from_tree({"": group_tree})


def _generate_type_specs_from_tree(
    tree: dict[str, GroupTree], prefix: str = ""
) -> tuple[list[str], list[str]]:
    """Recursively generate type specs from group tree."""
    specs = []
    exports = []

    for group_name, group_data in tree.items():
        current_prefix = f"{prefix}{group_name}_".lstrip("_")
        type_name = f"{current_prefix}error"

        # Generate type specs for subgroups
        subgroup_specs, subgroup_exports = _generate_type_specs_from_tree(
            group_data["subgroups"], current_prefix
        )
        specs.extend(subgroup_specs)
        exports.extend(subgroup_exports)

        # Collect all types for this group
        type_parts = []

        # Add errors directly from this group
        if group_data["errors"]:
            error_types = [f"{INDENT}{error.type}:t()" for error in group_data["errors"]]
            type_parts.extend(error_types)

        # TODO VFS-12637 - remove this case after removing deprecated errors
        if type_name == "error":
            type_parts.append(f"{INDENT}deprecated_error()")

        # Add types from subgroups
        for subgroup_name in group_data["subgroups"]:
            subgroup_type = f"{current_prefix}{subgroup_name}_error()"
            type_parts.append(f"{INDENT}{subgroup_type}")

        if type_parts:
            spec = f"-type {type_name}() ::\n" + " |\n".join(type_parts) + "."
            specs.append(spec)
            exports.append(f"{type_name}/0")

    return specs, exports


def http_code_type() -> str:
    """Build the `http_code()` type spec — every code an error definition can name."""
    return union_type("http_code", [str(code) for code in sorted(HTTP_CODE_TO_MACRO)])

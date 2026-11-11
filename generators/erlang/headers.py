"""The headers errors.hrl and error_attrs.hrl."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from .constants import HORIZONTAL_COMMENT_LINE, INDENT
from .definitions import OdError, OdErrorGroup
from .render import read_template


def error_attrs_hrl(error_groups: list[OdErrorGroup]) -> str:
    """Return error_attrs.hrl: the id and type macros of every error, and the id to type map."""
    macros = _generate_error_attrs_id_and_type_macros(error_groups)
    id_to_type_mapping = _build_error_attrs_id_to_type_mapping(error_groups)
    return read_template("error_attrs.hrl.template").format(
        macros=macros, id_to_type_mapping=id_to_type_mapping
    )


def errors_hrl(error_groups: list[OdErrorGroup]) -> str:
    """Return errors.hrl: the match and the new macro of every error."""
    lines = _generate_errors_hrl_group_lines(error_groups)
    return read_template("errors.hrl.template").format(macros="\n".join(lines))


def _generate_error_attrs_id_and_type_macros(
    error_groups: list[OdErrorGroup],
) -> str:
    lines = []
    for error_group in error_groups:
        lines.extend(_generate_errors_hrl_group_header(error_group))

        for od_error in error_group.errors:
            lines.extend(
                [
                    _build_error_id_macro_definition(od_error),
                    _build_error_type_macro_definition(od_error),
                    "",
                ]
            )

        lines.append("")

    # delete last empty line
    del lines[-1]
    return "\n".join(lines).strip()


def _build_error_id_macro_definition(od_error: OdError) -> str:
    return f'-define({od_error.get_id_macro()}, <<"{od_error.id}">>).'


def _build_error_type_macro_definition(od_error: OdError) -> str:
    return f"-define({od_error.get_type_macro()}, {od_error.type})."


def _build_error_attrs_id_to_type_mapping(error_groups: list[OdErrorGroup]) -> str:
    id_to_type_mapping = [
        _generate_error_id_to_type_mapping(od_error)
        for group in error_groups
        for od_error in group.errors
    ]

    return ",\n".join(id_to_type_mapping)


def _generate_error_id_to_type_mapping(od_error: OdError) -> str:
    return f"{INDENT}?{od_error.get_id_macro()} => ?{od_error.get_type_macro()}"


def _generate_errors_hrl_group_lines(error_groups: list[OdErrorGroup]) -> list[str]:
    lines = []
    for error_group in error_groups:
        lines.extend(_generate_errors_hrl_group_header(error_group))
        for od_error in error_group.errors:
            lines.extend(
                [
                    _build_error_match_macro_definition(od_error),
                    _build_error_new_macro_definition(od_error),
                    "",
                ]
            )

        lines.append("")

    # delete last empty line
    del lines[-1]
    return lines


def _build_error_match_macro_definition(od_error: OdError) -> str:
    error_type_macro = f"?{od_error.get_type_macro()}"
    match_macro = od_error.get_match_macro()

    if od_error.args:
        args = ", ".join(od_error.get_args_as_erlang_variable_names())
        error_expansion = f"?ERR({error_type_macro}, {{{args}}})"
    else:
        error_expansion = f"?ERR({error_type_macro})"

    return f"-define({match_macro}, {error_expansion})."


def _build_error_new_macro_definition(od_error: OdError) -> str:
    error_type_macro = f"?{od_error.get_type_macro()}"
    new_macro = od_error.get_new_macro()

    if od_error.args:
        args = ", ".join(od_error.get_args_as_erlang_variable_names())
        error_expansion = f"?ERR({error_type_macro}, {{{args}}}, ErrorCtx)"
    else:
        error_expansion = f"?ERR({error_type_macro}, undefined, ErrorCtx)"

    return f"-define({new_macro}, {error_expansion})."


def _generate_errors_hrl_group_header(error_group: OdErrorGroup) -> list[str]:
    return [
        HORIZONTAL_COMMENT_LINE,
        f"%% {error_group.name} errors",
        HORIZONTAL_COMMENT_LINE,
    ]

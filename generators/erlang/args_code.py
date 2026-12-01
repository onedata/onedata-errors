"""The Erlang code of an error's argument: its encoding to JSON, its printing and its decoding."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from typing import NamedTuple

from .arg_types import resolve
from .constants import INDENT
from .definitions import ErrorArg
from .render import binary_literal, substitute


class ArgEncoding(NamedTuple):
    """The lines that encode an argument, and the variables holding its JSON and printed forms.

    Attributes:
        lines: Lines of Erlang, each ending with a newline.
        json_var: The variable that holds the JSON form.
        print_var: The variable that holds what the description prints, if it prints the argument.
    """

    lines: list[str]
    json_var: str
    print_var: str | None


def encode_arg(arg: ErrorArg, *, printed: bool) -> ArgEncoding:
    """Return the code that encodes `arg` to JSON and, when `printed`, to printed text."""
    if arg.nullable:
        return _encode_nullable_arg(arg, printed=printed)

    var = arg.erlang_var
    lines, json_var = _encode_to_json(arg, assign_to=f"{var}Json", indent_level=1)
    print_var = None
    if printed:
        print_lines, print_var = _encode_to_print(
            arg, json_var=json_var, assign_to=f"{var}Print", indent_level=1
        )
        lines += print_lines
    return ArgEncoding(lines, json_var, print_var)


def decode_arg(arg: ErrorArg, *, details_var: str) -> list[str]:
    """Return the code that decodes `arg` from the map of details in `details_var`."""
    arg_type = resolve(arg.type)
    var = arg.erlang_var
    default = ", null" if arg.nullable else ""
    get_json = f'maps:get(<<"{arg.name}">>, {details_var}{default})'

    if not arg_type.has_from_json_code:
        if arg.nullable:
            return [f"{INDENT}{var} = utils:null_to_undefined({get_json}),\n"]
        return [f"{INDENT}{var} = {get_json},\n"]

    json_var = f"{var}Json"
    if arg.nullable:
        return [
            f"{INDENT}{var} = case {get_json} of\n",
            f"{2 * INDENT}null ->\n",
            f"{3 * INDENT}undefined;\n",
            f"{2 * INDENT}{json_var} ->\n",
            *_expression(arg_type.from_json, {"json": json_var}, indent_level=3, ending=""),
            f"{INDENT}end,\n",
        ]
    return [
        f"{INDENT}{json_var} = {get_json},\n",
        *_expression(arg_type.from_json, {"json": json_var}, indent_level=1, assign_to=var),
    ]


def _encode_nullable_arg(arg: ErrorArg, *, printed: bool) -> ArgEncoding:
    # `undefined` is null in JSON, and printed as `print_if_null` or as null; while the printed
    # form is the JSON one, a single variable holds both
    arg_type = resolve(arg.type)
    var = arg.erlang_var
    json_var = f"{var}Json"
    has_json_code = arg_type.has_to_json_code
    prints_own_form = printed and (
        not (arg_type.prints_value or arg_type.prints_json)
        or arg.print_if_null is not None
        or (arg_type.prints_value and has_json_code)
    )

    if prints_own_form:
        return _encode_nullable_arg_with_print(arg)

    if has_json_code:
        lines = [
            f"{INDENT}{json_var} = case {var} of\n",
            f"{2 * INDENT}undefined ->\n",
            f"{3 * INDENT}null;\n",
            f"{2 * INDENT}_ ->\n",
            *_expression(arg_type.to_json, {"value": var}, indent_level=3, ending=""),
            f"{INDENT}end,\n",
        ]
    else:
        lines = [f"{INDENT}{json_var} = utils:undefined_to_null({var}),\n"]
    return ArgEncoding(lines, json_var, json_var if printed else None)


def _encode_nullable_arg_with_print(arg: ErrorArg) -> ArgEncoding:
    var = arg.erlang_var
    json_var = f"{var}Json"
    print_var = f"{var}Print"
    null_print = binary_literal(arg.print_if_null) if arg.print_if_null is not None else "null"

    json_lines, json_case_var = _encode_to_json(arg, assign_to=f"{var}JsonTmp", indent_level=3)
    print_lines, print_case_var = _encode_to_print(
        arg, json_var=json_case_var, assign_to=f"{var}PrintTmp", indent_level=3
    )
    lines = [
        f"{INDENT}{{{json_var}, {print_var}}} = case {var} of\n",
        f"{2 * INDENT}undefined ->\n",
        f"{3 * INDENT}{{null, {null_print}}};\n",
        f"{2 * INDENT}_ ->\n",
        *json_lines,
        *print_lines,
        f"{3 * INDENT}{{{json_case_var}, {print_case_var}}}\n",
        f"{INDENT}end,\n",
    ]
    return ArgEncoding(lines, json_var, print_var)


def _encode_to_json(arg: ErrorArg, *, assign_to: str, indent_level: int) -> tuple[list[str], str]:
    arg_type = resolve(arg.type)
    if not arg_type.has_to_json_code:
        return [], arg.erlang_var
    lines = _expression(
        arg_type.to_json,
        {"value": arg.erlang_var},
        indent_level=indent_level,
        assign_to=assign_to,
    )
    return lines, assign_to


def _encode_to_print(
    arg: ErrorArg, *, json_var: str, assign_to: str, indent_level: int
) -> tuple[list[str], str]:
    arg_type = resolve(arg.type)
    if arg_type.prints_value:
        return [], arg.erlang_var
    if arg_type.prints_json:
        return [], json_var
    lines = _expression(
        arg_type.to_print,
        {"value": arg.erlang_var, "json": json_var},
        indent_level=indent_level,
        assign_to=assign_to,
    )
    return lines, assign_to


def _expression(
    template: str,
    variables: dict[str, str],
    *,
    indent_level: int,
    assign_to: str | None = None,
    ending: str = ",",
) -> list[str]:
    """Return the lines of `template` with its `variables` put in, indented, assigned to
    `assign_to` and ended with `ending`.

    A line of the template keeps its own indentation on top of `indent_level`.
    """
    code = substitute(template, variables)
    lines = code.split("\n")
    if assign_to:
        lines[0] = f"{assign_to} = {lines[0]}"
    lines[-1] += ending
    return [f"{INDENT * indent_level}{line}\n" for line in lines]

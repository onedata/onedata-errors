"""The module of each error, implementing the od_error behaviour."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from typing import Final, NamedTuple, cast

from .arg_types import LIST_ELEMENT_VAR, resolve
from .args_code import decode_arg, encode_arg
from .constants import HTTP_CODE_TO_MACRO, INDENT
from .definitions import OdError, OdErrorGroup, description_placeholders
from .render import fill_template, substitute

# The Erlang variables that the code derives from an argument's name, and those it names
# itself: two equal ones would clash in a module, which only ctool's compile would show
ARG_VAR_SUFFIXES: Final = ("", "Json", "Print", "JsonTmp", "PrintTmp")
GENERATED_VARS: Final = frozenset(
    {"ErrorCtx", "ErrorCtxJson", "OdErrorJson", "DetailsJson", LIST_ELEMENT_VAR}
)


class FormatPlaceholders(NamedTuple):
    """Container for format placeholders and their mappings."""

    placeholders: list[str]
    fmt_vars: dict[str, str]
    control_sequences: dict[str, str]


def error_modules(error_groups: list[OdErrorGroup]) -> dict[str, str]:
    """Return the module of every error, by its path under the generated directory."""
    return {
        f"types/{group.name}/{od_error.type}.erl": _error_module(od_error)
        for group in error_groups
        for od_error in group.errors
    }


def _error_module(od_error: OdError) -> str:
    try:
        for arg in od_error.args:
            resolve(arg.type)
    except ValueError as e:
        # the type alone doesn't say which definition names it
        raise ValueError(f"{e} in {od_error.path}") from e
    _check_erlang_vars(od_error)
    includes = "\n".join(f'-include("{hrl}").' for hrl in od_error.ctx.includes)

    return fill_template(
        "error.erl.template",
        includes=includes,
        error_type=od_error.type,
        to_json=_generate_to_json_callback(od_error),
        from_json=_generate_from_json_callback(od_error),
        to_http_code=_generate_to_http_code_callback(od_error),
        to_errno=_generate_to_errno_callback(od_error),
    )


def _generate_to_json_callback(od_error: OdError) -> str:
    if od_error.to_json_impl:
        return od_error.to_json_impl.strip()

    # the loader leaves the description out only with x-erl-to_json
    description = cast(str, od_error.description)
    fmt_info = _collect_format_placeholders(od_error, description)
    _check_printed_nullable_args(od_error, fmt_info.placeholders)
    encoding_tokens, details_tokens = _generate_encoding_and_details(od_error, fmt_info)

    description_tokens = _generate_description_tokens(description, fmt_info)
    hint_tokens: list[str] = []
    if od_error.hint:
        # the description stops being the last key of the map
        description_tokens[-1] = description_tokens[-1].rstrip("\n") + ",\n"
        hint_tokens = [f'{2 * INDENT}<<"hint">> => <<"{_escape_binary_text(od_error.hint)}">>\n']

    return "".join(
        [
            f"to_json(?{od_error.get_new_macro()}) ->\n",
            *encoding_tokens,
            f"{INDENT}#{{\n",
            f'{2 * INDENT}<<"id">> => ?{od_error.get_id_macro()},\n',
            f'{2 * INDENT}<<"ctx">> => od_error:ctx_to_json(ErrorCtx),\n',
            *details_tokens,
            f'{2 * INDENT}<<"description">> => ',
            *description_tokens,
            *hint_tokens,
            f"{INDENT}}}.",
        ]
    )


def _check_erlang_vars(od_error: OdError) -> None:
    users = {var: "the generated code" for var in GENERATED_VARS}
    for arg in od_error.args:
        for suffix in ARG_VAR_SUFFIXES:
            var = arg.erlang_var + suffix
            if var in users:
                raise ValueError(
                    f"Argument '{arg.name}' in {od_error.path} gives the Erlang variable {var}, "
                    f"which {users[var]} uses too"
                )
            users[var] = f"argument '{arg.name}'"


def _check_printed_nullable_args(od_error: OdError, printed: list[str]) -> None:
    # a printed null is the atom null or print_if_null's binary: only ~ts prints both as
    # text (~w gives the binary's bytes, ~B crashes on either)
    for arg in od_error.args:
        fmt_control_sequence = resolve(arg.type).fmt_control_sequence
        if arg.nullable and arg.name in printed and fmt_control_sequence != "~ts":
            raise ValueError(
                f"Argument '{arg.name}' in {od_error.path} is nullable and printed in the "
                f"description, which requires a type printed with ~ts, not {fmt_control_sequence}"
            )


def _collect_format_placeholders(od_error: OdError, description: str) -> FormatPlaceholders:
    fmt_placeholders = description_placeholders(description)
    fmt_vars: dict[str, str] = {}
    control_sequences: dict[str, str] = {}

    for macro in od_error.ctx.macros:
        if macro.alias in fmt_placeholders:
            fmt_vars[macro.alias] = macro.ref
            control_sequences[macro.alias] = macro.fmt_control_sequence

    return FormatPlaceholders(fmt_placeholders, fmt_vars, control_sequences)


def _generate_encoding_and_details(
    od_error: OdError, fmt_info: FormatPlaceholders
) -> tuple[list[str], list[str]]:
    encoding_tokens: list[str] = []
    details_tokens: list[str] = []

    if not od_error.args:
        return encoding_tokens, details_tokens

    details_tokens.append(f'{2 * INDENT}<<"details">> => #{{\n')

    for arg in od_error.args:
        arg_encoding = encode_arg(arg, printed=arg.name in fmt_info.placeholders)
        encoding_tokens.extend(arg_encoding.lines)

        details_tokens.extend([3 * INDENT, f'<<"{arg.name}">> => {arg_encoding.json_var}', ",\n"])

        if arg_encoding.print_var:
            fmt_info.fmt_vars[arg.name] = arg_encoding.print_var
            fmt_info.control_sequences[arg.name] = resolve(arg.type).fmt_control_sequence

    if encoding_tokens:
        encoding_tokens.append("\n")

    details_tokens[-1] = f"\n{2 * INDENT}}},\n"

    return encoding_tokens, details_tokens


def _generate_description_tokens(
    description: str,
    fmt_info: FormatPlaceholders,
) -> list[str]:
    if fmt_info.placeholders:
        # the description becomes an Erlang format string, where a bare ~ would start
        # a control sequence
        fmt_str = substitute(
            description.replace("~", "~~").replace("\n", "\\n"), fmt_info.control_sequences
        ).replace('"', '\\"')
        fmt_vars = ", ".join(
            fmt_info.fmt_vars[placeholder] for placeholder in fmt_info.placeholders
        )
        return [
            "od_error:format_description(\n",
            f'{3 * INDENT}"{fmt_str}",\n',
            f"{3 * INDENT}[",
            fmt_vars,
            "]\n",
            f"{2 * INDENT})\n",
        ]

    return [f'<<"{_escape_binary_text(description)}">>\n']


def _escape_binary_text(text: str) -> str:
    return text.replace("\n", "\\n").replace('"', '\\"')


def _generate_from_json_callback(od_error: OdError) -> str:
    if od_error.from_json_impl:
        return od_error.from_json_impl.strip()

    return _generate_default_from_json(od_error)


def _generate_default_from_json(od_error: OdError) -> str:
    tokens = [
        "from_json(OdErrorJson = ",
        f'#{{<<"id">> := ?{od_error.get_id_macro()}}}',
        ") ->\n",
        f'{INDENT}ErrorCtxJson = maps:get(<<"ctx">>, OdErrorJson, #{{}}),\n',
        f"{INDENT}ErrorCtx = od_error:ctx_from_json(ErrorCtxJson),\n",
    ]

    if od_error.args:
        tokens.append("\n")
        tokens.extend(_generate_args_decoding(od_error))

    tokens.append(f"{INDENT}?{od_error.get_new_macro()}.")

    return "".join(tokens)


def _generate_args_decoding(od_error: OdError) -> list[str]:
    """Generate tokens for decoding error arguments from JSON."""
    details_var = "DetailsJson"
    tokens = [f'{INDENT}{details_var} = maps:get(<<"details">>, OdErrorJson']

    if all(arg.nullable for arg in od_error.args):
        tokens.append(", #{}")
    tokens.append("),\n\n")

    for arg in od_error.args:
        tokens.extend(decode_arg(arg, details_var=details_var))

    tokens.append("\n")
    return tokens


def _generate_to_http_code_callback(od_error: OdError) -> str:
    http_code = od_error.http_code

    if isinstance(http_code, int):
        http_code_macro = HTTP_CODE_TO_MACRO[http_code]
        return "".join(
            [
                f"-spec to_http_code(t()) -> {http_code_macro}.\n",
                "to_http_code(_) ->\n",
                f"{INDENT}{http_code_macro}.",
            ]
        )

    return http_code


def _generate_to_errno_callback(od_error: OdError) -> str:
    if od_error.to_errno_impl:
        return od_error.to_errno_impl.strip()

    if od_error.errno:
        return "".join(
            [
                "-spec to_errno(t()) -> {true, od_error:errno()}.\n",
                "to_errno(_) ->\n",
                f"{INDENT}{{true, ?{od_error.errno}}}.",
            ]
        )

    return "".join(["-spec to_errno(t()) -> false.\n", "to_errno(_) ->\n", f"{INDENT}false."])

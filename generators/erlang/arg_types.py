"""The types of the errors' arguments: the Erlang that encodes, decodes and prints a value."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import re
from dataclasses import dataclass
from typing import Final

from .constants import INDENT
from .definitions import ENUM, LIST, TypeRef
from .render import substitute

_VALUE: Final = "{value}"
_JSON: Final = "{json}"
_PLACEHOLDER_RE: Final = re.compile(r"\{(\w+)\}")
# a misspelt placeholder would stay in the Erlang as it is, unnoticed until ctool compiles it
_PLACEHOLDERS: Final = {"to_json": {"value"}, "from_json": {"json"}, "to_print": {"value", "json"}}


@dataclass(frozen=True)
class ArgType:
    """How the generated code turns an argument's value into JSON, back, and into printed text.

    Each expression is Erlang in which `{value}` stands for the value and `{json}` for its JSON
    form; Erlang braces are written as they are. An expression that is only `{value}` or `{json}`
    generates no code.

    Attributes:
        fmt_control_sequence: The format control sequence that prints what `to_print` yields.
        to_json: The JSON form of `{value}`.
        from_json: The value of its JSON form, `{json}`.
        to_print: What the description prints, of `{value}` or `{json}`.
    """

    fmt_control_sequence: str = "~w"
    to_json: str = _VALUE
    from_json: str = _JSON
    to_print: str = _VALUE

    def __post_init__(self) -> None:
        for field_name, allowed in _PLACEHOLDERS.items():
            expression = getattr(self, field_name)
            used = set(_PLACEHOLDER_RE.findall(expression))
            if not used or not used <= allowed:
                names = ", ".join("{" + name + "}" for name in sorted(allowed))
                raise ValueError(f"{field_name} {expression!r} must use {names} and no other")

    @property
    def has_to_json_code(self) -> bool:
        """Whether the JSON form differs from the value, so that encoding generates code."""
        return self.to_json != _VALUE

    @property
    def has_from_json_code(self) -> bool:
        """Whether decoding the JSON form generates code."""
        return self.from_json != _JSON

    @property
    def prints_value(self) -> bool:
        """Whether the description prints the value as it is."""
        return self.to_print == _VALUE

    @property
    def prints_json(self) -> bool:
        """Whether the description prints the JSON form as it is."""
        return self.to_print == _JSON


_CSV: Final[str] = "od_error:format_csv({json})"

ARG_TYPES: Final[dict[str, ArgType]] = {
    # AAI: Authentication and Authorization Infrastructure
    "AaiService": ArgType(
        fmt_control_sequence="~ts",
        to_json="aai:service_to_json({value})",
        from_json="aai:service_from_json({json})",
        to_print="aai:service_to_printable({value})",
    ),
    "AaiSubject": ArgType(
        fmt_control_sequence="~ts",
        to_json="aai:subject_to_json({value})",
        from_json="aai:subject_from_json({json})",
        to_print="aai:subject_to_printable({value})",
    ),
    # Automation (atm)
    "AtmDataType": ArgType(
        fmt_control_sequence="~ts",
        to_json="atm_data_type:type_to_json({value})",
        from_json="atm_data_type:type_from_json({json})",
        to_print="{json}",
    ),
    "AtmStoreType": ArgType(
        fmt_control_sequence="~ts",
        to_json="automation:store_type_to_json({value})",
        from_json="automation:store_type_from_json({json})",
        to_print="{json}",
    ),
    "AtmTaskArgumentValueBuilderType": ArgType(
        fmt_control_sequence="~ts",
        to_json="atm_task_argument_value_builder:type_to_json({value})",
        from_json="atm_task_argument_value_builder:type_from_json({json})",
        to_print="{json}",
    ),
    "Atom": ArgType(
        fmt_control_sequence="~ts",
        to_json="erlang:atom_to_binary({value}, utf8)",
        from_json="erlang:binary_to_existing_atom({json}, utf8)",
        to_print="{json}",
    ),
    "Binary": ArgType(fmt_control_sequence="~ts"),
    "DnsServer": ArgType(
        fmt_control_sequence="~ts",
        # binds no variable, so that two servers can be encoded in one function
        to_json="""case {value} of
    default -> <<"system defaults">>;
    _ -> element(2, {ok, _} = ip_utils:to_binary({value}))
end""",
        from_json="""case {json} of
    <<"system defaults">> -> default;
    _ -> element(2, {ok, _} = ip_utils:to_ip4_address({json}))
end""",
        to_print="{json}",
    ),
    # GRI: Graph Resource Identifier
    # only an errno of errors:posix_codes/0 is encoded; any other value raises
    "Errno": ArgType(
        fmt_control_sequence="~ts",
        to_json="""case errors:is_posix_code({value}) of
    true -> erlang:atom_to_binary({value}, utf8)
end""",
        from_json="""case errors:is_posix_code(erlang:binary_to_existing_atom({json}, utf8)) of
    true -> erlang:binary_to_existing_atom({json}, utf8)
end""",
        to_print="{json}",
    ),
    "GriEntityType": ArgType(
        fmt_control_sequence="~ts",
        to_json="gri:serialize_type({value})",
        from_json="gri:deserialize_type({json})",
        to_print="{json}",
    ),
    "Integer": ArgType(fmt_control_sequence="~B"),
    "InviteTokenType": ArgType(
        fmt_control_sequence="~ts",
        to_json="token_type:invite_type_to_str({value})",
        from_json="token_type:invite_type_from_str({json})",
    ),
    "Json": ArgType(fmt_control_sequence="~ts", to_print="json_utils:encode({value})"),
    # Time series collection (tsc)
    "MetricConfig": ArgType(
        fmt_control_sequence="~ts",
        to_json="jsonable_record:to_json({value}, metric_config)",
        from_json="jsonable_record:from_json({json}, metric_config)",
        to_print="metric_config:to_binary({value})",
    ),
    "OnedataError": ArgType(
        fmt_control_sequence="~ts",
        to_json="errors:to_json({value})",
        from_json="errors:from_json({json})",
        to_print='maps:get(<<"description">>, {json})',
    ),
    "Path": ArgType(
        fmt_control_sequence="~ts",
        to_json="str_utils:to_binary(filename:flatten({value}))",
        to_print="{json}",
    ),
    "ProviderSupportStage": ArgType(
        to_json="support_stage:serialize(provider, {value})",
        from_json="support_stage:deserialize(provider, {json})",
    ),
    "StorageSupportStage": ArgType(
        to_json="support_stage:serialize(storage, {value})",
        from_json="support_stage:deserialize(storage, {json})",
    ),
    "TokenType": ArgType(
        fmt_control_sequence="~ts",
        to_json="token_type:to_json({value})",
        from_json="token_type:from_json({json})",
        to_print="token_type:to_printable({value})",
    ),
    "TscLayout": ArgType(
        fmt_control_sequence="~ts",
        to_print=(
            "od_error:format_csv(maps:fold(fun(TimeSeriesName, MetricNames, Acc) ->\n"
            '    Acc ++ [str_utils:format_bin("~ts -> [~ts]", '
            "[TimeSeriesName, od_error:format_csv(MetricNames)])]\n"
            "end, [], {value}))"
        ),
    ),
    "UnverifiedCaveat": ArgType(
        fmt_control_sequence="~ts",
        to_json="caveats:to_json({value})",
        from_json="caveats:from_json({json})",
        to_print="caveats:unverified_description({value})",
    ),
}


def resolve(type_ref: TypeRef) -> ArgType:
    """Return the Erlang of the type that a definition names."""
    if type_ref.name == LIST and type_ref.element is not None:
        return _list_type(resolve(type_ref.element))
    if type_ref.name == ENUM:
        return _enum_type(type_ref.values)
    if type_ref.name not in ARG_TYPES:
        raise ValueError(f"The Erlang generator has no code for the type {type_ref.name}")
    return ARG_TYPES[type_ref.name]


# a call of one function on the placeholder alone, which lists:map takes as `fun m:f/1`
_CALL_RE: Final = re.compile(r"(\w+:\w+)\(\{(value|json)\}\)")
# the variable of an element in a fun of lists:map; the generated code's own name
LIST_ELEMENT_VAR: Final = "Element"


def _list_type(element: ArgType) -> ArgType:
    # the description prints a list as its JSON elements, comma-separated; a list itself
    # prints by code, so a list of lists is refused here too
    if element.fmt_control_sequence != "~ts" or not (
        element.prints_json or (element.prints_value and not element.has_to_json_code)
    ):
        raise ValueError("A list's elements must print as their JSON form, with ~ts")
    return ArgType(
        fmt_control_sequence="~ts",
        to_json=_map(element.to_json, "value") if element.has_to_json_code else _VALUE,
        from_json=_map(element.from_json, "json") if element.has_from_json_code else _JSON,
        to_print=_CSV,
    )


# words that Erlang reads as keywords, not as atoms, unless quoted
_RESERVED_WORDS: Final = frozenset(
    {
        "after", "and", "andalso", "band", "begin", "bnot", "bor", "bsl", "bsr", "bxor",
        "case", "catch", "cond", "div", "else", "end", "fun", "if", "let", "maybe", "not",
        "of", "or", "orelse", "receive", "rem", "try", "when", "xor",
    }
)  # fmt: skip


def _enum_type(values: tuple[str, ...]) -> ArgType:
    # a clause per value both ways: any other value raises, in the encoding and the decoding
    atoms = [f"'{value}'" if value in _RESERVED_WORDS else value for value in values]
    to_json = ";\n".join(f'{INDENT}{atom} -> <<"{value}">>' for atom, value in zip(atoms, values))
    from_json = ";\n".join(f'{INDENT}<<"{value}">> -> {atom}' for atom, value in zip(atoms, values))
    return ArgType(
        fmt_control_sequence="~ts",
        to_json=f"case {{value}} of\n{to_json}\nend",
        from_json=f"case {{json}} of\n{from_json}\nend",
        to_print=_JSON,
    )


def _map(expression: str, placeholder: str) -> str:
    call = _CALL_RE.fullmatch(expression)
    if call and call.group(2) == placeholder:
        return f"lists:map(fun {call.group(1)}/1, {{{placeholder}}})"
    body = substitute(expression, {placeholder: LIST_ELEMENT_VAR})
    indented = "\n".join(INDENT + line for line in body.split("\n"))
    return f"lists:map(fun({LIST_ELEMENT_VAR}) ->\n{indented}\nend, {{{placeholder}}})"

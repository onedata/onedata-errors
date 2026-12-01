"""The error definitions: their model, and loading and validating them from the YAML files."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import os
import re
from dataclasses import dataclass
from typing import Any, Final, NamedTuple, cast

import yaml

from .constants import ERRNOS, ERROR_CLASSES, ERROR_DEFINITION_FILE_EXTENSION, HTTP_CODE_TO_MACRO

# The keys that a definition and its parts may have: a misspelt key would otherwise be
# dropped without a word
DEFINITION_KEYS: Final = frozenset(
    {
        "id",
        "class",
        "description",
        "hint",
        "args",
        "http_code",
        "errno",
        "reason",
        "frozen",
        "deprecated",
        "x-erl-to_json",
        "x-erl-from_json",
        "x-erl-to_errno",
        "x-erl-headers",
    }
)
ARG_KEYS: Final = frozenset({"name", "type", "nullable", "print_if_null"})

# an argument's name is a key of the JSON's details, and a variable of a generator's code;
# an error's id, which goes into Erlang and JSON as it is, keeps to the same pattern
ARG_NAME_RE: Final = re.compile(r"[a-z][A-Za-z0-9]*")
HEADERS_KEYS: Final = frozenset({"include", "macros"})
MACRO_KEYS: Final = frozenset({"alias", "ref", "fmt_control_sequence"})

# The types that a definition names, in the format, whichever generator reads it; each
# generator gives them its own code (the Erlang one in arg_types.ARG_TYPES)
NAMED_TYPES: Final = frozenset(
    {
        "AaiService",
        "AaiSubject",
        "AtmDataType",
        "AtmStoreType",
        "AtmTaskArgumentValueBuilderType",
        "Atom",
        "Binary",
        "DnsServer",
        "Errno",
        "GriEntityType",
        "Integer",
        "InviteTokenType",
        "Json",
        "MetricConfig",
        "OnedataError",
        "ProviderSupportStage",
        "StorageSupportStage",
        "TokenType",
        "TscLayout",
        "UnverifiedCaveat",
    }
)
# The types that take a parameter, as the one key of a map: {List: <type>}, {Enum: [values]}
LIST: Final = "List"
ENUM: Final = "Enum"
# an enum's value is a JSON string, and a name in a generator's code
ENUM_VALUE_RE: Final = re.compile(r"[a-z][a-z0-9_]*")


@dataclass(frozen=True)
class TypeRef:
    """An argument's type as a definition names it: a named type, a list, or an enum.

    Attributes:
        name: One of the named types, or `List` or `Enum`.
        element: The type of a list's elements.
        values: An enum's values, in the definition's order.
    """

    name: str
    element: TypeRef | None = None
    values: tuple[str, ...] = ()


class ErrorArg(NamedTuple):
    """
    An argument of an error, returned in its details and printed in its description.

    Attributes:
        name: The key in the details, and the name the description refers to it by
        type: The type of the value, as the definition names it
        nullable: Whether the value may be `undefined`, null in JSON
        print_if_null: What the description prints for `undefined` (default: null)
    """

    name: str
    type: TypeRef
    nullable: bool = False
    print_if_null: str | None = None

    @property
    def erlang_var(self) -> str:
        """The Erlang variable that holds the value: the name with a capital first letter."""
        return self.name[0].upper() + self.name[1:]


class MacroRef(NamedTuple):
    """
    Represents a macro reference in Erlang code.

    Attributes:
        alias: Name used in error description to reference this macro
        ref: Actual macro reference in Erlang code, e.g. "?NAMES"
        fmt_control_sequence: Format control sequence used for this macro (default: "~ts")
    """

    alias: str
    ref: str
    fmt_control_sequence: str = "~ts"


class OdErrorCtx(NamedTuple):
    """
    Context for error generation containing includes and macro definitions.

    Attributes:
        includes: List of header files to include
        macros: List of macro references used in error formatting
    """

    includes: list[str]
    macros: list[MacroRef]


class OdError(NamedTuple):
    """
    Represents a single error definition.

    Attributes:
        name: Error name (used in macro generation)
        type: Erlang type name for this error
        id: Unique error identifier
        description: Human readable error description
        http_code: HTTP status code to return for this error
        args: List of error arguments
        ctx: Generation context with includes and macros
        to_json_impl: Custom to_json implementation (if provided)
        from_json_impl: Custom from_json implementation (if provided)
        errno: Optional POSIX errno (if provided)
        to_errno_impl: Custom to_errno implementation (if provided)
        path: The file the definition was loaded from, for the generators' refusals
        error_class: Class of the error, which gives http_code and errno (if provided)
        hint: What the client can do about the error, sent next to the description
        frozen: Whether the id and the details keys are frozen for older services
    """

    name: str
    type: str
    id: str
    description: str | None
    http_code: str | int
    args: list[ErrorArg]
    ctx: OdErrorCtx
    to_json_impl: str | None
    from_json_impl: str | None
    errno: str | None
    to_errno_impl: str | None
    path: str
    error_class: str | None = None
    hint: str | None = None
    frozen: bool = False

    def get_id_macro(self) -> str:
        """Returns the macro name for error ID."""
        return f"ERR_{self.name.upper()}_ID"

    def get_type_macro(self) -> str:
        """Returns the macro name for error type."""
        return f"ERR_{self.name.upper()}_TYPE"

    def get_args_as_erlang_variable_names(self) -> list[str]:
        """Returns list of Erlang variable names for error arguments."""
        return [arg.erlang_var for arg in self.args]

    def get_match_macro(self) -> str:
        """Returns the macro name for pattern matching."""
        if not self.args:
            return f"ERR_{self.name.upper()}"
        args = ", ".join(self.get_args_as_erlang_variable_names())
        return f"ERR_{self.name.upper()}({args})"

    def get_new_macro(self) -> str:
        """Returns the macro name for creating new error."""
        if self.args:
            args = ", ".join(self.get_args_as_erlang_variable_names())
            return f"ERR_{self.name.upper()}(ErrorCtx, {args})"

        return f"ERR_{self.name.upper()}(ErrorCtx)"


class OdErrorGroup(NamedTuple):
    """
    Groups related errors together, typically by their directory location.

    Attributes:
        name: Group name (derived from directory path)
        errors: List of errors in this group
    """

    name: str
    errors: list[OdError]


def load_definitions(root_dir: str) -> list[OdErrorGroup]:
    """Load the error definitions under `root_dir`, a group per directory, sorted by name."""
    error_groups = [
        _create_error_group(root_dir, parent_dir_path, sorted(file_names))
        for parent_dir_path, _, file_names in os.walk(root_dir)
        if file_names
    ]
    # os.walk yields nothing for a missing directory, and the headers need an error
    if not any(group.errors for group in error_groups):
        raise ValueError(f"No error definitions in {root_dir}")
    return sorted(error_groups, key=lambda x: x.name)


def _create_error_group(root_dir: str, parent_dir_path: str, file_names: list[str]) -> OdErrorGroup:
    od_errors = []
    for file_name in file_names:
        od_error = _load_error_definition(os.path.join(parent_dir_path, file_name))
        if od_error:
            od_errors.append(od_error)

    return OdErrorGroup(name=os.path.relpath(parent_dir_path, root_dir), errors=od_errors)


def _load_error_definition(yaml_definition_path: str) -> OdError | None:
    # a definition under another extension would otherwise be read, or skipped, unnoticed
    if not yaml_definition_path.endswith(ERROR_DEFINITION_FILE_EXTENSION):
        raise ValueError(
            f"Unexpected file {yaml_definition_path}. "
            f"Error definitions must be {ERROR_DEFINITION_FILE_EXTENSION} files"
        )

    yaml_data = _read_yaml_file(yaml_definition_path)
    error_name = _extract_error_name(yaml_definition_path)
    _check_structure(yaml_data, yaml_definition_path)
    _check_erlang_hooks(yaml_data, yaml_definition_path)
    try:
        args = [_load_arg(arg) for arg in yaml_data.get("args", [])]
        names = [arg.name for arg in args]
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            # the names are the keys of the JSON's details
            raise ValueError(f"Argument '{repeated[0]}' is given twice")
        ctx = _load_error_ctx(yaml_data)
    except ValueError as e:
        # an argument or a macro alone doesn't say which definition it is in
        raise ValueError(f"{e} in {yaml_definition_path}") from e

    error_class = yaml_data.get("class")
    if error_class is not None and error_class not in ERROR_CLASSES:
        raise ValueError(
            f"Invalid class '{error_class}' in {yaml_definition_path}. "
            f"Must be one of: {', '.join(ERROR_CLASSES)}"
        )
    # Only an error whose HTTP code is computed by Erlang code from its arguments may lack a class
    if error_class is None and not isinstance(yaml_data.get("http_code"), str):
        raise ValueError(f"{yaml_definition_path} has no 'class'")

    # TODO VFS-12637 - remove this case after removing deprecated errors
    if yaml_data.get("deprecated", False):
        return None

    http_code, errno = _resolve_http_code_and_errno(yaml_data, yaml_definition_path)
    description = _load_description(yaml_data, args, ctx, yaml_definition_path)

    return OdError(
        name=error_name,
        type=f"od_error_{error_name}",
        id=yaml_data["id"],
        description=description,
        http_code=http_code,
        args=args,
        ctx=ctx,
        to_json_impl=yaml_data.get("x-erl-to_json"),
        from_json_impl=yaml_data.get("x-erl-from_json"),
        errno=errno,
        to_errno_impl=yaml_data.get("x-erl-to_errno"),
        path=yaml_definition_path,
        error_class=error_class,
        hint=_load_hint(yaml_data, yaml_definition_path),
        frozen=_load_frozen(yaml_data, yaml_definition_path),
    )


def _check_structure(yaml_data: Any, path: str) -> None:
    # a missing or a misspelt key would otherwise end in a bare KeyError, or be dropped
    if not isinstance(yaml_data, dict):
        raise ValueError(f"{path} holds no map of keys")
    _check_keys(yaml_data, DEFINITION_KEYS, f"in {path}")
    for key in ("id", "description"):
        if key not in yaml_data:
            raise ValueError(f"{path} has no '{key}'")
    if not isinstance(yaml_data["id"], str) or not yaml_data["id"]:
        raise ValueError(f"'id' in {path} must be text")
    # the id goes into Erlang and JSON as it is, and clients match it as a key
    if not ARG_NAME_RE.fullmatch(yaml_data["id"]):
        raise ValueError(
            f"'id' {yaml_data['id']!r} in {path} isn't camelCase: "
            "a lowercase letter, then letters and digits"
        )
    if not isinstance(yaml_data.get("args", []), list):
        raise ValueError(f"'args' in {path} must be a list")
    # a value of another kind would end in a TypeError without the file, or pass unchecked
    for key in ("class", "errno", "hint", "reason"):
        if yaml_data.get(key) is not None and not isinstance(yaml_data[key], str):
            raise ValueError(f"'{key}' in {path} must be text")
    http_code = yaml_data.get("http_code")
    if http_code is not None and (
        isinstance(http_code, bool) or not isinstance(http_code, (int, str))
    ):
        raise ValueError(f"'http_code' in {path} must be an integer, or Erlang code as text")
    if not isinstance(yaml_data.get("deprecated", False), bool):
        raise ValueError(f"'deprecated' in {path} must be true or false")


def _check_keys(data: dict[str, Any], allowed: frozenset[str], where: str) -> None:
    # YAML reads a key such as 1 or yes as a number or a boolean, which doesn't sort with text
    unknown = sorted(set(data) - allowed, key=str)
    if unknown:
        known = ", ".join(sorted(allowed))
        raise ValueError(f"Unknown key '{unknown[0]}' {where}. Known keys: {known}")


def _check_erlang_hooks(yaml_data: dict[str, Any], path: str) -> None:
    # the checks read a hook by its key and the generator by its value, so an empty one
    # would pass the checks as Erlang code and be generated as if absent
    for key in ("x-erl-to_json", "x-erl-from_json", "x-erl-to_errno"):
        if key in yaml_data and not (isinstance(yaml_data[key], str) and yaml_data[key].strip()):
            raise ValueError(f"'{key}' in {path} holds no Erlang code")
    # an http_code as text is Erlang code, and a blank one would generate no to_http_code/1
    http_code = yaml_data.get("http_code")
    if isinstance(http_code, str) and not http_code.strip():
        raise ValueError(f"'http_code' in {path} holds no Erlang code")


def _load_arg(arg_yaml: Any) -> ErrorArg:
    if not isinstance(arg_yaml, dict):
        raise ValueError("An argument is not a map of keys")
    if "name" not in arg_yaml:
        raise ValueError("An argument has no 'name'")
    name = arg_yaml["name"]
    if not isinstance(name, str) or not ARG_NAME_RE.fullmatch(name):
        raise ValueError(
            f"Argument name '{name}' isn't camelCase: a lowercase letter, then letters and digits"
        )
    _check_keys(arg_yaml, ARG_KEYS, f"in argument '{name}'")
    if "type" not in arg_yaml:
        raise ValueError(f"Argument '{name}' has no 'type'")
    # read by its truth value, the text 'no' would make the argument nullable
    nullable = arg_yaml.get("nullable", False)
    if not isinstance(nullable, bool):
        raise ValueError(f"'nullable' of argument '{name}' must be true or false")
    print_if_null = arg_yaml.get("print_if_null")
    if print_if_null is not None and not isinstance(print_if_null, str):
        raise ValueError(f"'print_if_null' of argument '{name}' must be text")
    # the text is generated for a nullable argument only: without this it would be dropped
    if print_if_null is not None and not nullable:
        raise ValueError(f"Argument '{name}' sets print_if_null, which requires nullable: true")
    return ErrorArg(
        name=name,
        type=parse_type(arg_yaml["type"]),
        nullable=nullable,
        print_if_null=print_if_null,
    )


def parse_type(type_yaml: Any) -> TypeRef:
    """Return the type that `type_yaml`, the value of an argument's `type`, names."""
    if isinstance(type_yaml, str):
        if type_yaml not in NAMED_TYPES:
            raise ValueError(f"Unknown error argument type: {type_yaml}")
        return TypeRef(type_yaml)
    if not isinstance(type_yaml, dict) or len(type_yaml) != 1:
        raise ValueError(f"A type is a name, or a map of one key, {LIST} or {ENUM}: {type_yaml!r}")
    [(key, parameter)] = type_yaml.items()
    if key == LIST:
        return TypeRef(LIST, element=parse_type(parameter))
    if key == ENUM:
        return TypeRef(ENUM, values=_parse_enum_values(parameter))
    raise ValueError(f"Unknown type with a parameter: {key!r}; known: {LIST}, {ENUM}")


def _parse_enum_values(values: Any) -> tuple[str, ...]:
    if not isinstance(values, list) or not values:
        raise ValueError(f"{ENUM} takes a list of values: {values!r}")
    for value in values:
        # YAML reads a bare yes, no, on or off as a boolean
        if not isinstance(value, str) or not ENUM_VALUE_RE.fullmatch(value):
            raise ValueError(
                f"{ENUM} value {value!r} isn't a lowercase letter, then lowercase letters, "
                "digits and underscores (quote yes, no, on and off)"
            )
    if len(set(values)) != len(values):
        raise ValueError(f"{ENUM} repeats a value: {values!r}")
    return tuple(values)


def description_placeholders(description: str) -> list[str]:
    """Return the names in braces in a description, in their order."""
    return re.findall(r"\{(\w+)\}", description)


def _load_description(
    yaml_data: dict[str, Any], args: list[ErrorArg], ctx: OdErrorCtx, path: str
) -> str | None:
    description = yaml_data["description"]
    if not description:
        # only the generated to_json/1 prints the description
        if "x-erl-to_json" in yaml_data:
            return None
        raise ValueError(f"{path} has no description, which only 'x-erl-to_json' makes optional")
    if not isinstance(description, str):
        raise ValueError(f"'description' in {path} must be text")
    known = {arg.name for arg in args} | {macro.alias for macro in ctx.macros}
    for placeholder in description_placeholders(description):
        if placeholder not in known:
            raise ValueError(
                f"Placeholder '{{{placeholder}}}' in the description in {path} "
                "names no argument or macro"
            )
    return description


def _resolve_http_code_and_errno(
    yaml_data: dict[str, Any], path: str
) -> tuple[str | int, str | None]:
    http_code = yaml_data.get("http_code")
    errno = yaml_data.get("errno")
    reason = yaml_data.get("reason")
    if errno is not None and errno not in ERRNOS:
        raise ValueError(f"Invalid errno '{errno}' in {path}. Must be one of: {', '.join(ERRNOS)}")

    error_class = yaml_data.get("class")
    if error_class is None:
        if reason is not None:
            raise ValueError(f"'reason' in {path} explains an override of a class it doesn't have")
        # the loader lets an error without a class through only with Erlang code here
        return cast(str, http_code), errno

    if isinstance(http_code, str) or "x-erl-to_errno" in yaml_data:
        raise ValueError(f"{path} has both 'class' and Erlang code for its HTTP code or errno")
    if http_code is not None and http_code not in HTTP_CODE_TO_MACRO:
        raise ValueError(
            f"Unknown HTTP code {http_code} in {path}. "
            f"Must be one of: {', '.join(map(str, HTTP_CODE_TO_MACRO))}"
        )

    default = ERROR_CLASSES[error_class]
    repeated = [
        key
        for key, value, default_value in (
            ("http_code", http_code, default.http_code),
            ("errno", errno, default.errno),
        )
        if value == default_value
    ]
    if repeated:
        raise ValueError(f"{', '.join(repeated)} in {path} repeat the default of {error_class}")

    is_override = http_code is not None or errno is not None
    if is_override and not reason:
        raise ValueError(f"{path} overrides the default of {error_class} without a 'reason'")
    if reason and not is_override:
        raise ValueError(f"'reason' in {path} explains no override of 'http_code' or 'errno'")

    return (
        default.http_code if http_code is None else http_code,
        default.errno if errno is None else errno,
    )


def _load_hint(yaml_data: dict[str, Any], path: str) -> str | None:
    hint: str | None = yaml_data.get("hint")
    if hint is None:
        return None
    if "x-erl-to_json" in yaml_data:
        raise ValueError(f"'hint' in {path} needs the generated to_json/1, not 'x-erl-to_json'")
    if "{" in hint or "}" in hint:
        raise ValueError(f"'hint' in {path} is fixed text and takes no placeholders")
    return hint


def _load_frozen(yaml_data: dict[str, Any], path: str) -> bool:
    frozen = yaml_data.get("frozen", False)
    if not isinstance(frozen, bool):
        raise ValueError(f"'frozen' in {path} must be true or false")
    return frozen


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
        if not isinstance(headers, dict):
            raise ValueError("'x-erl-headers' is not a map of keys")
        _check_keys(headers, HEADERS_KEYS, "in 'x-erl-headers'")
        includes = headers.get("include", [])
        # a single file as text would give an -include line per character
        if not isinstance(includes, list) or not all(isinstance(hrl, str) for hrl in includes):
            raise ValueError("'include' of 'x-erl-headers' must be a list of header files")
        macros_yaml = headers.get("macros", [])
        if not isinstance(macros_yaml, list):
            raise ValueError("'macros' of 'x-erl-headers' must be a list")
        macros = [_load_macro(macro_yaml) for macro_yaml in macros_yaml]

    return OdErrorCtx(includes=includes, macros=macros)


def _load_macro(macro_yaml: Any) -> MacroRef:
    if not isinstance(macro_yaml, dict):
        raise ValueError("A macro of 'x-erl-headers' is not a map of keys")
    for key in ("alias", "ref"):
        if key not in macro_yaml:
            raise ValueError(f"A macro of 'x-erl-headers' has no '{key}'")
    for key in ("alias", "ref", "fmt_control_sequence"):
        if key in macro_yaml and not isinstance(macro_yaml[key], str):
            raise ValueError(f"'{key}' of a macro of 'x-erl-headers' must be text")
    _check_keys(macro_yaml, MACRO_KEYS, f"in macro '{macro_yaml['alias']}'")
    return MacroRef(
        alias=macro_yaml["alias"],
        ref=macro_yaml["ref"],
        fmt_control_sequence=macro_yaml.get("fmt_control_sequence", "~ts"),
    )

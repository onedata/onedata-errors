"""Consistency checks of the YAML error definitions and a smoke run of the Erlang generator."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import re
from collections import Counter
from pathlib import Path

import pytest
import yaml

from generators.erlang import definitions, gen_erl
from generators.erlang.constants import ERRNOS, ERROR_CLASSES, HTTP_CODE_TO_MACRO
from generators.erlang.definitions import OdError, TypeRef, load_definitions, parse_type
from generators.erlang.od_error import http_code_type

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def od_errors() -> list[OdError]:
    # loading also validates errno values and argument types (raises on unknown ones)
    groups = load_definitions(str(REPO_ROOT / "definitions"))
    return [error for group in groups for error in group.errors]


def test_definitions_are_loaded(od_errors: list[OdError]) -> None:
    assert od_errors


def test_ids_are_unique(od_errors: list[OdError]) -> None:
    duplicates = [id for id, count in Counter(e.id for e in od_errors).items() if count > 1]
    assert not duplicates


def test_names_are_unique(od_errors: list[OdError]) -> None:
    # the file name becomes the ERR_<NAME> macro and od_error_<name> module — both global
    duplicates = [name for name, count in Counter(e.name for e in od_errors).items() if count > 1]
    assert not duplicates


def test_http_codes_are_known(od_errors: list[OdError]) -> None:
    # a string http_code is a custom Erlang to_http_code implementation
    unknown = {
        e.name: e.http_code
        for e in od_errors
        if isinstance(e.http_code, int) and e.http_code not in HTTP_CODE_TO_MACRO
    }
    assert not unknown


def test_http_code_type_covers_all_known_codes() -> None:
    spec = http_code_type()

    assert [int(code) for code in re.findall(r"\d+", spec)] == sorted(HTTP_CODE_TO_MACRO)
    assert spec.endswith(".")


def test_frozen_errors_keep_their_id_and_details(od_errors: list[OdError]) -> None:
    pattern = yaml.safe_load((REPO_ROOT / "tests" / "frozen_errors.yaml").read_text("utf-8"))
    frozen = {e.id: sorted(arg.name for arg in e.args) for e in od_errors if e.frozen}

    assert frozen == {id: sorted(keys) for id, keys in pattern.items()}


def test_enum_values_and_errnos_are_recorded(od_errors: list[OdError]) -> None:
    recorded = yaml.safe_load((REPO_ROOT / "tests" / "stable_values.yaml").read_text("utf-8"))
    enums: dict[str, dict[str, list[str]]] = {}
    for error in od_errors:
        for arg in error.args:
            values = _enum_values(arg.type)
            if values:
                enums.setdefault(error.id, {})[arg.name] = sorted(values)

    assert enums == {
        id: {arg: sorted(values) for arg, values in args.items()}
        for id, args in recorded["enums"].items()
    }
    assert sorted(ERRNOS) == sorted(recorded["errnos"])


def test_overrides_of_class_defaults_are_listed(od_errors: list[OdError]) -> None:
    listed = yaml.safe_load((REPO_ROOT / "tests" / "overrides.yaml").read_text("utf-8"))
    overrides = {}
    for error in od_errors:
        if error.error_class is None:
            continue
        default = ERROR_CLASSES[error.error_class]
        changed = {
            key: value
            for key, value, default_value in (
                ("http_code", error.http_code, default.http_code),
                ("errno", error.errno, default.errno),
            )
            if value != default_value
        }
        if changed:
            overrides[error.id] = changed

    assert overrides == listed


def test_retired_ids_are_not_reused() -> None:
    retired = yaml.safe_load((REPO_ROOT / "retired.yaml").read_text("utf-8"))
    ids = {
        yaml.safe_load(path.read_text("utf-8"))["id"]
        for path in (REPO_ROOT / "definitions").rglob("*.yaml")
    }

    assert len(set(retired)) == len(retired)
    assert not ids & set(retired)


def test_class_gives_http_code_and_errno(tmp_path: Path) -> None:
    module = _generate_module(tmp_path, "class: UNAVAILABLE\ndescription: Took too long.\n")

    assert "?HTTP_503_SERVICE_UNAVAILABLE." in module
    assert "{true, ?EAGAIN}." in module


def test_override_replaces_default_of_class(tmp_path: Path) -> None:
    module = _generate_module(
        tmp_path,
        "class: UNAVAILABLE\n"
        "errno: ETIMEDOUT\n"
        "reason: The client retries a write after ETIMEDOUT.\n"
        "description: Took too long.\n",
    )

    assert "?HTTP_503_SERVICE_UNAVAILABLE." in module
    assert "{true, ?ETIMEDOUT}." in module


def test_hint_goes_to_json_next_to_description(tmp_path: Path) -> None:
    module = _generate_module(
        tmp_path, 'class: UNAVAILABLE\ndescription: Took too long.\nhint: Retry "later".\n'
    )

    assert '<<"description">> => <<"Took too long.">>,\n' in module
    assert '<<"hint">> => <<"Retry \\"later\\".">>\n' in module


@pytest.mark.parametrize(
    ("definition", "message"),
    [
        ("class: NO_SUCH_CLASS\n", "Invalid class"),
        ("class: UNAVAILABLE\nhttp_code: 503\n", "repeat the default"),
        ("class: UNAVAILABLE\nerrno: EIO\n", "without a 'reason'"),
        ("class: UNAVAILABLE\nreason: Because.\n", "explains no override"),
        ("class: UNAVAILABLE\nhttp_code: |\n  to_http_code(_) -> 400.\n", "Erlang code"),
        ("http_code: |\n  to_http_code(_) -> 400.\nreason: Because.\n", "doesn't have"),
        ("", "has no 'class'"),
        ("http_code: 400\n", "has no 'class'"),
        ("class: UNAVAILABLE\nhint: Retry {operation}.\n", "no placeholders"),
        ("class: UNAVAILABLE\nfrozen: yes please\n", "'frozen'"),
        ("class: UNAVAILABLE\nerrno: ENOSUCH\nreason: Because.\n", "Invalid errno"),
        (
            "class: UNAVAILABLE\nx-erl-to_errno: |\n  to_errno(_) -> ?EIO.\n",
            "both 'class' and Erlang code",
        ),
        (
            "class: UNAVAILABLE\nhint: Retry.\nx-erl-to_json: |\n  to_json(_) -> #{}.\n",
            "needs the generated to_json/1",
        ),
        ("class: UNAVAILABLE\nx-erl-to_json:\n", "'x-erl-to_json'.*no Erlang code"),
        ("class: UNAVAILABLE\nx-erl-from_json: ' '\n", "'x-erl-from_json'.*no Erlang code"),
        ("class: UNAVAILABLE\nx-erl-to_errno:\n", "'x-erl-to_errno'.*no Erlang code"),
        ("http_code: ''\n", "'http_code'.*no Erlang code"),
        ("http_code: ' '\n", "'http_code'.*no Erlang code"),
        ("class: UNAVAILABLE\nargs: operation\n", r"'args' in .*took_too_long\.yaml"),
        ("class: UNAVAILABLE\nhnit: Retry.\n", r"Unknown key 'hnit' in .*took_too_long\.yaml"),
        ("class: UNAVAILABLE\nhnit: Retry.\n1: x\n", r"Unknown key '1' in .*took_too_long\.yaml"),
        (
            "class: UNAVAILABLE\nargs:\n  - name: operation\n    type: Binary\n    nulable: true\n",
            r"Unknown key 'nulable' in argument 'operation'\. .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nargs:\n  - name: operation\n    type: Binary\n"
            "    nullable: 'no'\n",
            r"'nullable' of argument 'operation' .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nargs:\n  - name: operation\n    type: Binary\n"
            "    nullable: true\n    print_if_null: 5\n",
            r"'print_if_null' of argument 'operation' .*took_too_long\.yaml",
        ),
        ("class: UNAVAILABLE\nargs:\n  - Binary\n", r"not a map .*took_too_long\.yaml"),
        ("class: UNAVAILABLE\nargs:\n  - type: Binary\n", r"no 'name' .*took_too_long\.yaml"),
        (
            "class: UNAVAILABLE\nargs:\n  - name: operation\n",
            r"'operation' has no 'type' .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nargs:\n  - name: key\n    type: Binary\n"
            "  - name: key\n    type: Integer\n",
            r"'key' is given twice in .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nargs:\n  - name: storage_id\n    type: Binary\n",
            r"'storage_id' isn't camelCase: .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nx-erl-headers:\n  includes: []\n",
            r"Unknown key 'includes' in 'x-erl-headers'\. .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nx-erl-headers:\n  macros:\n    - alias: names\n",
            r"no 'ref' .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nx-erl-headers:\n  macros:\n"
            "    - alias: names\n      ref: '?NAMES'\n      fmt: '~ts'\n",
            r"Unknown key 'fmt' in macro 'names'\. .*took_too_long\.yaml",
        ),
    ],
)
def test_invalid_definition_is_refused(definition: str, message: str, tmp_path: Path) -> None:
    definitions_dir = _write_definition(tmp_path, "description: Took too long.\n" + definition)

    with pytest.raises(ValueError, match=message):
        load_definitions(definitions_dir)


@pytest.mark.parametrize(
    ("definition", "message"),
    [
        ("- id: tookTooLong\n", "holds no map of keys"),
        ("class: UNAVAILABLE\ndescription: Took too long.\n", "has no 'id'"),
        ("id: 5\nclass: UNAVAILABLE\ndescription: Took too long.\n", "'id' in .* must be text"),
        (
            "id: 'took\"Long'\nclass: UNAVAILABLE\ndescription: Took too long.\n",
            r"'id' 'took\"Long' in .*took_too_long\.yaml isn't camelCase",
        ),
        (
            "id: tookZażółć\nclass: UNAVAILABLE\ndescription: Took too long.\n",
            r"'id' 'tookZażółć' in .*took_too_long\.yaml isn't camelCase",
        ),
        ("id: tookTooLong\nclass: UNAVAILABLE\n", "has no 'description'"),
        ("id: tookTooLong\nclass: UNAVAILABLE\ndescription:\n", "has no description"),
        ("id: tookTooLong\nclass: UNAVAILABLE\ndescription: [a]\n", "must be text"),
        (
            "id: tookTooLong\nclass: UNAVAILABLE\ndescription: Took too long for {operation}.\n",
            r"'\{operation\}' in the description in .*took_too_long\.yaml names no argument",
        ),
    ],
)
def test_definition_without_its_required_parts_is_refused(
    definition: str, message: str, tmp_path: Path
) -> None:
    definitions_dir = tmp_path / "definitions" / "general"
    definitions_dir.mkdir(parents=True)
    (definitions_dir / "took_too_long.yaml").write_text(definition, encoding="utf-8")

    with pytest.raises(ValueError, match=message) as refusal:
        load_definitions(str(tmp_path / "definitions"))
    assert "took_too_long.yaml" in str(refusal.value)


_MACROS = "x-erl-headers:\n  macros:\n    - alias: limit\n"


@pytest.mark.parametrize(
    ("definition", "message"),
    [
        ("class: [UNAVAILABLE]\n", "'class' in .* must be text"),
        ("class: UNAVAILABLE\nhint: 5\n", "'hint' in .* must be text"),
        ("class: UNAVAILABLE\nhint: [Retry.]\n", "'hint' in .* must be text"),
        ("class: UNAVAILABLE\nerrno: [EIO]\nreason: Because.\n", "'errno' in .* must be text"),
        ("class: UNAVAILABLE\nerrno: EIO\nreason: [Because.]\n", "'reason' in .* must be text"),
        ("class: UNAVAILABLE\nhttp_code: [500]\nreason: Because.\n", "'http_code' in .* must"),
        ("class: UNAVAILABLE\nhttp_code: true\nreason: Because.\n", "'http_code' in .* must"),
        ("class: UNAVAILABLE\nhttp_code: 404.0\nreason: Because.\n", "must be an integer"),
        ("class: UNAVAILABLE\ndeprecated: 'no'\n", "'deprecated' in .* must be true or false"),
        (
            "class: UNAVAILABLE\nx-erl-headers:\n  include: validation.hrl\n",
            "'include' of 'x-erl-headers' must be a list",
        ),
        (
            "class: UNAVAILABLE\nx-erl-headers:\n  macros: {alias: limit}\n",
            "'macros' of 'x-erl-headers' must be a list",
        ),
        (
            "class: UNAVAILABLE\n" + _MACROS + "      ref: 5\n",
            "'ref' of a macro of 'x-erl-headers' must be text",
        ),
    ],
)
def test_value_of_another_kind_is_refused_with_its_file(
    definition: str, message: str, tmp_path: Path
) -> None:
    definitions_dir = _write_definition(tmp_path, definition + "description: Took long.\n")

    with pytest.raises(ValueError, match=message) as refusal:
        load_definitions(definitions_dir)
    assert "took_too_long.yaml" in str(refusal.value)


def test_description_of_definition_with_custom_to_json_may_be_null(tmp_path: Path) -> None:
    definitions_dir = _write_definition(
        tmp_path,
        "class: UNAVAILABLE\ndescription:\nx-erl-to_json: |\n  to_json(_) -> #{}.\n",
    )

    [group] = load_definitions(definitions_dir)

    assert group.errors[0].description is None


def test_unknown_http_code_names_the_definition(tmp_path: Path) -> None:
    definitions_dir = _write_definition(
        tmp_path,
        "class: UNAVAILABLE\nhttp_code: 422\nreason: Because.\ndescription: Took too long.\n",
    )

    with pytest.raises(ValueError, match=r"422.*took_too_long\.yaml"):
        load_definitions(definitions_dir)


@pytest.mark.parametrize("arg_type", ["Integer", "ProviderSupportStage"])
def test_printed_nullable_argument_needs_a_type_printed_with_ts(
    arg_type: str, tmp_path: Path
) -> None:
    definitions_dir = _write_definition(
        tmp_path,
        "class: INVALID_ARGUMENT\n"
        f"args:\n  - name: limit\n    type: {arg_type}\n    nullable: true\n"
        "description: Over {limit}.\n",
    )

    # a limit of the Erlang generator, which the loader of the format doesn't know
    load_definitions(definitions_dir)
    with pytest.raises(ValueError, match=r"'limit'.*took_too_long\.yaml"):
        gen_erl.generate(definitions_dir, "test")


@pytest.mark.parametrize(
    "definition_end",
    [
        "description: Over the limit.\n",
        "description: Over {limit}.\nx-erl-to_json: |\n  to_json(_) -> #{}.\n",
    ],
)
def test_nullable_argument_not_printed_by_generated_code_takes_any_type(
    definition_end: str, tmp_path: Path
) -> None:
    definitions_dir = _write_definition(
        tmp_path,
        "class: INVALID_ARGUMENT\n"
        "args:\n  - name: limit\n    type: Integer\n    nullable: true\n" + definition_end,
    )

    gen_erl.generate(definitions_dir, "test")


@pytest.mark.parametrize(
    ("type_yaml", "type_ref"),
    [
        ("Binary", TypeRef("Binary")),
        ({"List": "Binary"}, TypeRef("List", element=TypeRef("Binary"))),
        ({"Enum": ["onezone", "oneprovider"]}, TypeRef("Enum", values=("onezone", "oneprovider"))),
        (
            {"List": {"Enum": ["posix", "s3"]}},
            TypeRef("List", element=TypeRef("Enum", values=("posix", "s3"))),
        ),
    ],
)
def test_type_is_parsed(type_yaml: object, type_ref: TypeRef) -> None:
    assert parse_type(type_yaml) == type_ref


@pytest.mark.parametrize(
    ("type_yaml", "message"),
    [
        ("NoSuchType", "Unknown error argument type: NoSuchType"),
        ({"List": "Binary", "Enum": ["a"]}, "map of one key"),
        (["Binary"], "map of one key"),
        ({"Set": "Binary"}, "Unknown type with a parameter: 'Set'"),
        ({"List": "NoSuchType"}, "NoSuchType"),
        ({"Enum": []}, "takes a list of values"),
        ({"Enum": "onezone"}, "takes a list of values"),
        ({"Enum": ["onezone", "onezone"]}, "repeats a value"),
        ({"Enum": ["Onezone"]}, "'Onezone' isn't a lowercase letter"),
        ({"Enum": [True]}, "True isn't .*quote yes, no"),
    ],
)
def test_invalid_type_is_refused(type_yaml: object, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        parse_type(type_yaml)


def test_type_without_erlang_code_names_the_definition(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(definitions, "NAMED_TYPES", definitions.NAMED_TYPES | {"NewType"})
    definitions_dir = _write_definition(
        tmp_path,
        "class: UNAVAILABLE\nargs:\n  - name: limit\n    type: NewType\n"
        "description: Over the limit.\n",
    )

    with pytest.raises(ValueError, match=r"no code for the type NewType in .*took_too_long\.yaml"):
        gen_erl.generate(definitions_dir, "test")


def test_generator_emits_module_per_error(od_errors: list[OdError]) -> None:
    files = gen_erl.generate(str(REPO_ROOT / "definitions"), "test")

    for header in ["errno.hrl", "errors.hrl", "error_attrs.hrl", "errors.erl", "od_error.erl"]:
        assert header in files
    modules = {Path(path).stem for path in files if path.startswith("types/")}
    assert modules == {error.type for error in od_errors}


def test_generation_writes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    definitions_dir = _write_definition(
        tmp_path, "class: UNAVAILABLE\ndescription: Took too long.\n"
    )
    # a write to the output dir is relative to the working directory
    monkeypatch.chdir(tmp_path)

    files = gen_erl.generate(definitions_dir, "test")

    assert "types/general/od_error_took_too_long.erl" in files
    assert [path.name for path in tmp_path.iterdir()] == ["definitions"]


def test_writing_replaces_the_output_dir(tmp_path: Path) -> None:
    # a module of a removed error mustn't stay behind for ctool to copy
    output_dir = tmp_path / "generated" / "erlang"
    (output_dir / "types").mkdir(parents=True)
    (output_dir / "types" / "od_error_removed.erl").write_text("", encoding="utf-8")

    gen_erl.write_files(str(output_dir), {"types/general/od_error_new.erl": "new"})

    written = [path.relative_to(output_dir).as_posix() for path in output_dir.rglob("*.erl")]
    assert written == ["types/general/od_error_new.erl"]


def test_main_generates_where_ctool_reads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ctool runs the generator in the repo's root and copies generated/erlang/
    _write_definition(tmp_path, "class: UNAVAILABLE\ndescription: Took too long.\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(gen_erl, "read_version", lambda: "c0ffee42")

    gen_erl.main()

    output_dir = tmp_path / "generated" / "erlang"
    written = sorted(
        path.relative_to(output_dir).as_posix() for path in output_dir.rglob("*") if path.is_file()
    )
    assert written == [
        "errno.hrl",
        "error_attrs.hrl",
        "errors.erl",
        "errors.hrl",
        "od_error.erl",
        "types/general/od_error_took_too_long.erl",
    ]
    assert '<<"c0ffee42">>' in (output_dir / "od_error.erl").read_text("utf-8")


def test_tilde_in_description_is_escaped_in_format_string(tmp_path: Path) -> None:
    # a description with a placeholder becomes an Erlang format string
    module = _generate_module(
        tmp_path,
        "args:\n"
        "  - name: operation\n"
        "    type: Binary\n"
        "description: Took ~5 s for {operation}.\n"
        "class: UNAVAILABLE\n",
    )

    assert '"Took ~~5 s for ~ts."' in module


def test_braces_around_more_than_a_word_are_printed_as_they_are(tmp_path: Path) -> None:
    # a {word} names an argument or a macro, and the loader refuses one that names nothing;
    # braces around more than a word are text
    module = _generate_module(
        tmp_path,
        "args:\n"
        "  - name: operation\n"
        "    type: Binary\n"
        "description: Took too long for {operation} in {the queue}.\n"
        "class: UNAVAILABLE\n",
    )

    assert '"Took too long for ~ts in {the queue}."' in module


def test_version_is_unknown_without_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))

    assert gen_erl.read_version() == "unknown"


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ("  - name: errorCtx\n    type: Binary\n", "ErrorCtx, which the generated code uses"),
        (
            "  - name: errorCtxJson\n    type: Binary\n",
            "ErrorCtxJson, which the generated code uses",
        ),
        ("  - name: odError\n    type: Binary\n", "OdErrorJson, which the generated code uses"),
        ("  - name: details\n    type: Binary\n", "DetailsJson, which the generated code uses"),
        ("  - name: element\n    type: Binary\n", "Element, which the generated code uses"),
        (
            "  - name: key\n    type: Binary\n  - name: keyJson\n    type: Binary\n",
            "KeyJson, which argument 'key' uses",
        ),
        (
            "  - name: key\n    type: Binary\n  - name: keyPrint\n    type: Binary\n",
            "KeyPrint, which argument 'key' uses",
        ),
        (
            "  - name: key\n    type: Binary\n  - name: keyJsonTmp\n    type: Binary\n",
            "KeyJsonTmp, which argument 'key' uses",
        ),
        (
            "  - name: key\n    type: Binary\n  - name: keyPrintTmp\n    type: Binary\n",
            "KeyPrintTmp, which argument 'key' uses",
        ),
    ],
)
def test_argument_whose_erlang_variable_clashes_is_refused(
    args: str, message: str, tmp_path: Path
) -> None:
    # a limit of the Erlang generator, which the loader of the format doesn't know
    definitions_dir = _write_definition(
        tmp_path, f"class: UNAVAILABLE\ndescription: Took too long.\nargs:\n{args}"
    )

    load_definitions(definitions_dir)
    with pytest.raises(ValueError, match=rf"took_too_long\.yaml gives .*{message}"):
        gen_erl.generate(definitions_dir, "test")


def test_error_named_after_another_ones_attribute_macro_is_refused(tmp_path: Path) -> None:
    definitions_dir = _write_definition(tmp_path, "class: UNAVAILABLE\ndescription: Took long.\n")
    (tmp_path / "definitions" / "general" / "took_too_long_type.yaml").write_text(
        "id: tookTooLongType\nclass: UNAVAILABLE\ndescription: Not a type.\n", encoding="utf-8"
    )

    load_definitions(definitions_dir)
    with pytest.raises(ValueError, match=r"took_too_long_type\.yaml gives .*of took_too_long"):
        gen_erl.generate(definitions_dir, "test")


@pytest.mark.parametrize(
    ("name", "macro"),
    [
        ("unrecognized_error", "ERR_UNRECOGNIZED_ERROR"),
        ("unrecognized_error_type", "ERR_UNRECOGNIZED_ERROR_TYPE"),
    ],
)
def test_error_named_after_a_macro_of_the_templates_is_refused(
    name: str, macro: str, tmp_path: Path
) -> None:
    definitions_dir = _write_definition(tmp_path, "class: UNAVAILABLE\ndescription: Took long.\n")
    (tmp_path / "definitions" / "general" / f"{name}.yaml").write_text(
        "id: unrecognizedErrorAgain\nclass: UNKNOWN\ndescription: Again.\n", encoding="utf-8"
    )

    load_definitions(definitions_dir)
    with pytest.raises(ValueError, match=rf"{name}\.yaml gives the macro \?{macro}, which the"):
        gen_erl.generate(definitions_dir, "test")


@pytest.mark.parametrize("subdir", ["missing", "empty"])
def test_directory_without_definitions_is_refused(subdir: str, tmp_path: Path) -> None:
    (tmp_path / "empty").mkdir()

    with pytest.raises(ValueError, match=f"No error definitions in .*{subdir}"):
        gen_erl.generate(str(tmp_path / subdir), "test")


def test_file_that_is_not_yaml_stops_the_loader(tmp_path: Path) -> None:
    definitions_dir = tmp_path / "definitions" / "general"
    definitions_dir.mkdir(parents=True)
    (definitions_dir / "not_found.yml").write_text("id: notFound\n", encoding="utf-8")

    with pytest.raises(ValueError, match=r"not_found\.yml"):
        load_definitions(str(tmp_path / "definitions"))


def test_argument_error_names_the_definition(tmp_path: Path) -> None:
    definitions_dir = _write_definition(
        tmp_path,
        "args:\n"
        "  - name: operation\n"
        "    type: NoSuchType\n"
        "description: Took too long for {operation}.\n"
        "class: UNAVAILABLE\n",
    )

    with pytest.raises(ValueError, match=r"NoSuchType.*took_too_long\.yaml"):
        load_definitions(definitions_dir)


def _write_definition(root: Path, definition: str) -> str:
    definitions_dir = root / "definitions" / "general"
    definitions_dir.mkdir(parents=True)
    (definitions_dir / "took_too_long.yaml").write_text(
        "id: tookTooLong\n" + definition, encoding="utf-8"
    )
    return str(root / "definitions")


def _generate_module(root: Path, definition: str) -> str:
    files = gen_erl.generate(_write_definition(root, definition), "test")
    return files["types/general/od_error_took_too_long.erl"]


def _enum_values(type_ref: TypeRef) -> tuple[str, ...]:
    # a list of an enum carries the enum's values in its element
    while type_ref.name == "List" and type_ref.element is not None:
        type_ref = type_ref.element
    return type_ref.values if type_ref.name == "Enum" else ()

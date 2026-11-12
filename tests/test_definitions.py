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

from generators.erlang import gen_erl
from generators.erlang.constants import ERROR_CLASSES, HTTP_CODE_TO_MACRO
from generators.erlang.definitions import OdError, load_definitions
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
        ("class: UNAVAILABLE\nargs: operation\n", r"'args' in .*took_too_long\.yaml"),
        ("class: UNAVAILABLE\nhnit: Retry.\n", r"Unknown key 'hnit' in .*took_too_long\.yaml"),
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
            "class: UNAVAILABLE\nargs:\n  - name: errorCtx\n    type: Binary\n",
            r"ErrorCtx, which the generated code uses .*took_too_long\.yaml",
        ),
        (
            "class: UNAVAILABLE\nargs:\n  - name: key\n    type: Binary\n"
            "  - name: keyJson\n    type: Binary\n",
            r"'keyJson' gives the Erlang variable KeyJson, which argument 'key' uses",
        ),
        (
            "class: UNAVAILABLE\nargs:\n  - name: key\n    type: Binary\n"
            "  - name: key\n    type: Integer\n",
            r"'key' gives the Erlang variable Key, which argument 'key' uses",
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

    with pytest.raises(ValueError, match=r"'limit'.*took_too_long\.yaml"):
        load_definitions(definitions_dir)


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

    load_definitions(definitions_dir)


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


def test_braces_that_name_no_argument_are_printed_as_they_are(tmp_path: Path) -> None:
    # only a {name} of an argument or a macro is a placeholder; other braces are text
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

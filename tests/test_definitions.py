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
from generators.erlang.error_definitions import OdError
from generators.erlang.generators.od_error import build_http_code_type, generate_version
from generators.erlang.loaders.error_definitions_loader import load_error_definitions

REPO_ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")


@pytest.fixture(scope="module")
def od_errors() -> list[OdError]:
    # loading also validates errno values and argument types (raises on unknown ones)
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(REPO_ROOT)
        groups = load_error_definitions()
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
    http_code_type = build_http_code_type()

    assert [int(code) for code in re.findall(r"\d+", http_code_type)] == sorted(HTTP_CODE_TO_MACRO)
    assert http_code_type.endswith(".")


def test_description_is_given_unless_to_json_is_custom(od_errors: list[OdError]) -> None:
    missing = [e.name for e in od_errors if not e.description and not e.to_json_impl]
    assert not missing


def test_description_placeholders_refer_to_args_or_macros(od_errors: list[OdError]) -> None:
    unresolved = {}
    for error in od_errors:
        known = {arg.name for arg in error.args} | {macro.alias for macro in error.ctx.macros}
        placeholders = set(PLACEHOLDER_RE.findall(error.description or ""))
        if placeholders - known:
            unresolved[error.name] = placeholders - known
    assert not unresolved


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


def test_class_gives_http_code_and_errno(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    module = _generate_module(
        tmp_path, monkeypatch, "class: UNAVAILABLE\ndescription: Took too long.\n"
    )

    assert "?HTTP_503_SERVICE_UNAVAILABLE." in module
    assert "{true, ?EAGAIN}." in module


def test_override_replaces_default_of_class(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _generate_module(
        tmp_path,
        monkeypatch,
        "class: UNAVAILABLE\n"
        "errno: ETIMEDOUT\n"
        "reason: The client retries a write after ETIMEDOUT.\n"
        "description: Took too long.\n",
    )

    assert "?HTTP_503_SERVICE_UNAVAILABLE." in module
    assert "{true, ?ETIMEDOUT}." in module


def test_hint_goes_to_json_next_to_description(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _generate_module(
        tmp_path,
        monkeypatch,
        'class: UNAVAILABLE\ndescription: Took too long.\nhint: Retry "later".\n',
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
    ],
)
def test_invalid_definition_is_refused(
    definition: str, message: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_definition(tmp_path, "description: Took too long.\n" + definition)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError, match=message):
        load_error_definitions()


def test_generator_emits_module_per_error(
    od_errors: list[OdError], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # the generator reads definitions/ and writes generated/ relative to the working dir
    (tmp_path / "definitions").symlink_to(REPO_ROOT / "definitions")
    monkeypatch.chdir(tmp_path)

    gen_erl.main()

    out_dir = tmp_path / "generated" / "erlang"
    for header in ["errno.hrl", "errors.hrl", "error_attrs.hrl", "errors.erl", "od_error.erl"]:
        assert (out_dir / header).is_file()
    modules = {path.stem for path in (out_dir / "types").rglob("*.erl")}
    assert modules == {error.type for error in od_errors}


def test_tilde_in_description_is_escaped_in_format_string(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # a description with a placeholder becomes an Erlang format string
    definitions_dir = tmp_path / "definitions" / "general"
    definitions_dir.mkdir(parents=True)
    (definitions_dir / "took_too_long.yaml").write_text(
        "id: tookTooLong\n"
        "args:\n"
        "  - name: operation\n"
        "    type: Binary\n"
        "description: Took ~5 s for {operation}.\n"
        "class: UNAVAILABLE\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    gen_erl.main()

    module = tmp_path / "generated" / "erlang" / "types" / "general" / "od_error_took_too_long.erl"
    assert '"Took ~~5 s for ~ts."' in module.read_text(encoding="utf-8")


def test_version_is_unknown_without_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))

    assert generate_version() == "unknown"


def test_file_that_is_not_yaml_stops_the_loader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    definitions_dir = tmp_path / "definitions" / "general"
    definitions_dir.mkdir(parents=True)
    (definitions_dir / "not_found.yml").write_text("id: notFound\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError, match=r"not_found\.yml"):
        load_error_definitions()


def test_argument_error_names_the_definition(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    definitions_dir = tmp_path / "definitions" / "general"
    definitions_dir.mkdir(parents=True)
    (definitions_dir / "took_too_long.yaml").write_text(
        "id: tookTooLong\n"
        "args:\n"
        "  - name: operation\n"
        "    type: NoSuchType\n"
        "description: Took too long for {operation}.\n"
        "class: UNAVAILABLE\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError, match=r"NoSuchType.*took_too_long\.yaml"):
        load_error_definitions()


def _write_definition(root: Path, definition: str) -> None:
    definitions_dir = root / "definitions" / "general"
    definitions_dir.mkdir(parents=True)
    (definitions_dir / "took_too_long.yaml").write_text(
        "id: tookTooLong\n" + definition, encoding="utf-8"
    )


def _generate_module(root: Path, monkeypatch: pytest.MonkeyPatch, definition: str) -> str:
    _write_definition(root, definition)
    monkeypatch.chdir(root)

    gen_erl.main()

    module = root / "generated" / "erlang" / "types" / "general" / "od_error_took_too_long.erl"
    return module.read_text(encoding="utf-8")

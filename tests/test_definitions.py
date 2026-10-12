"""Consistency checks of the YAML error definitions and a smoke run of the Erlang generator."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import re
from collections import Counter
from pathlib import Path

import pytest

from generators.erlang import gen_erl
from generators.erlang.constants import HTTP_CODE_TO_MACRO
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
        "http_code: 400\n",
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
        "http_code: 400\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError, match=r"NoSuchType.*took_too_long\.yaml"):
        load_error_definitions()

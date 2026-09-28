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

"""The files generated of the fixture definitions in tests/golden, against the expected ones.

`definitions/types` has an argument of every named type; `definitions/variants` has, plain,
nullable and with `print_if_null`, an argument for each way of encoding to JSON and of
printing; `definitions/hooks` has the keys that only the Erlang generator reads (`x-erl-*`, an
`http_code` in Erlang) and a quote in a printed description; `definitions/lists` and
`definitions/enums` have the types with a parameter; `definitions/texts` has backslashes,
quotes and characters beyond ASCII in every free text that a definition puts into Erlang (an
`id` is camelCase, which the loader checks). The
headers, `od_error.erl` and `errors.erl` are compared too: every service includes them.
"""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from pathlib import Path

import pytest

from generators.erlang import definitions, gen_erl
from generators.erlang.arg_types import ARG_TYPES, ArgType
from generators.erlang.definitions import NAMED_TYPES, load_definitions

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
EXPECTED_DIR = GOLDEN_DIR / "expected"
ALL_TYPES_DIR = GOLDEN_DIR / "definitions" / "types"

# A type per kind of encoding that the variants name: with or without JSON code, printed as
# the value, as the JSON form or by code; so that a change to a real type moves no variant
_TO_JSON = "fixture:to_json({value})"
_FROM_JSON = "fixture:from_json({json})"
_TO_PRINT = "fixture:to_print({value})"
FIXTURE_TYPES = {
    "FixtureNoJson": ArgType(fmt_control_sequence="~ts"),
    "FixtureNoJsonJsonPrinted": ArgType(fmt_control_sequence="~ts", to_print="{json}"),
    "FixtureNoJsonCodePrinted": ArgType(fmt_control_sequence="~ts", to_print=_TO_PRINT),
    "FixtureJson": ArgType(fmt_control_sequence="~ts", to_json=_TO_JSON, from_json=_FROM_JSON),
    "FixtureJsonJsonPrinted": ArgType(
        fmt_control_sequence="~ts", to_json=_TO_JSON, from_json=_FROM_JSON, to_print="{json}"
    ),
    "FixtureJsonCodePrinted": ArgType(
        fmt_control_sequence="~ts", to_json=_TO_JSON, from_json=_FROM_JSON, to_print=_TO_PRINT
    ),
}


def test_generated_files_match_expected(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, arg_type in FIXTURE_TYPES.items():
        monkeypatch.setitem(ARG_TYPES, name, arg_type)
    monkeypatch.setattr(definitions, "NAMED_TYPES", NAMED_TYPES | set(FIXTURE_TYPES))

    files = gen_erl.generate(str(GOLDEN_DIR / "definitions"), "test")

    generated = {_expected_path(path): text for path, text in files.items()}
    if request.config.getoption("--update-golden"):
        _write_expected(EXPECTED_DIR, generated)
    expected = _read_expected(EXPECTED_DIR)

    assert sorted(generated) == sorted(expected)
    for path, text in generated.items():
        assert text == expected[path], path


def test_definition_of_all_types_has_an_argument_of_each_type() -> None:
    # the code of a type left out there is in no expected module
    [group] = load_definitions(str(ALL_TYPES_DIR))
    [all_types] = group.errors

    assert {arg.type.name for arg in all_types.args} == NAMED_TYPES


def test_update_removes_file_no_longer_generated(tmp_path: Path) -> None:
    _write_expected(tmp_path, {"variants/od_error_old.erl": "old", "old.hrl": "old"})

    _write_expected(tmp_path, {"variants/od_error_new.erl": "new"})

    assert _read_expected(tmp_path) == {"variants/od_error_new.erl": "new"}


def _expected_path(path: str) -> str:
    # the error modules sit in expected/ by their category alone
    return path[len("types/") :] if path.startswith("types/") else path


def _expected_files(root: Path) -> list[Path]:
    return [path for path in root.rglob("*") if path.suffix in (".erl", ".hrl")]


def _read_expected(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in _expected_files(root)
    }


def _write_expected(root: Path, files: dict[str, str]) -> None:
    for stale in _expected_files(root):
        stale.unlink()
    for path, text in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

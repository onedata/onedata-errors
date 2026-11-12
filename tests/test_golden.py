"""The modules generated of the fixture definitions in tests/golden, against the expected ones.

`definitions/types` has an argument of every type; `definitions/variants` has, plain, nullable
and with `print_if_null`, an argument for each way of encoding to JSON and of printing.
"""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from pathlib import Path

import pytest
import yaml

from generators.erlang import gen_erl
from generators.erlang.arg_types import ARG_TYPES, ArgType

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
EXPECTED_DIR = GOLDEN_DIR / "expected"
ALL_TYPES_DEFINITION = GOLDEN_DIR / "definitions" / "types" / "all_types.yaml"

# no real type is without JSON code and prints its JSON form
FIXTURE_JSON_PRINTED = ArgType(fmt_control_sequence="~ts", to_print="{json}")


def test_generated_modules_match_expected(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(ARG_TYPES, "FixtureJsonPrinted", FIXTURE_JSON_PRINTED)

    files = gen_erl.generate(str(GOLDEN_DIR / "definitions"), "test")

    generated = {
        path[len("types/") :]: text for path, text in files.items() if path.startswith("types/")
    }
    if request.config.getoption("--update-golden"):
        _write_modules(EXPECTED_DIR, generated)
    expected = _read_modules(EXPECTED_DIR)

    assert sorted(generated) == sorted(expected)
    for path, text in generated.items():
        assert text == expected[path], path


def test_definition_of_all_types_has_an_argument_of_each_type() -> None:
    # the code of a type left out there is in no expected module
    definition = yaml.safe_load(ALL_TYPES_DEFINITION.read_text(encoding="utf-8"))

    assert {arg["type"] for arg in definition["args"]} == set(ARG_TYPES)


def test_update_removes_module_no_longer_generated(tmp_path: Path) -> None:
    _write_modules(tmp_path, {"variants/od_error_old.erl": "old"})

    _write_modules(tmp_path, {"variants/od_error_new.erl": "new"})

    assert _read_modules(tmp_path) == {"variants/od_error_new.erl": "new"}


def _read_modules(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in root.rglob("*.erl")
    }


def _write_modules(root: Path, modules: dict[str, str]) -> None:
    for stale in root.rglob("*.erl"):
        stale.unlink()
    for path, text in modules.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

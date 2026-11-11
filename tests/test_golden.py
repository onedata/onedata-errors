"""The modules generated of the fixture definitions in tests/golden, against the expected ones.

`definitions/types` has an argument of every type; `definitions/variants` has, plain, nullable
and with `print_if_null`, an argument for each way of encoding to JSON and of printing.
"""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

from pathlib import Path
from typing import ClassVar

import pytest

from generators.erlang import gen_erl
from generators.erlang.error_args.base import ErrorArgType
from generators.erlang.error_args.loader import TypeLoader
from generators.erlang.error_args.registry import TypeRegistry
from generators.erlang.error_args.translation.strategies import (
    FromJsonStrategy,
    PrintEncodingStrategy,
)

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
EXPECTED_DIR = GOLDEN_DIR / "expected"


class FixtureJsonPrinted(ErrorArgType):
    """A type without JSON code that prints its JSON form, which no real type does."""

    fmt_control_sequence: ClassVar[str] = "~ts"
    print_encoding_strategy: ClassVar[PrintEncodingStrategy] = FromJsonStrategy()


def test_generated_modules_match_expected(
    request: pytest.FixtureRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    TypeLoader.load_types()
    monkeypatch.setitem(TypeRegistry._types, "FixtureJsonPrinted", FixtureJsonPrinted)
    # the generator reads definitions/ and writes generated/ relative to the working dir
    (tmp_path / "definitions").symlink_to(GOLDEN_DIR / "definitions")
    monkeypatch.chdir(tmp_path)

    gen_erl.main()

    generated = _read_modules(tmp_path / "generated" / "erlang" / "types")
    if request.config.getoption("--update-golden"):
        _write_modules(EXPECTED_DIR, generated)
    expected = _read_modules(EXPECTED_DIR)

    assert sorted(generated) == sorted(expected)
    for path, text in generated.items():
        assert text == expected[path], path


def _read_modules(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in root.rglob("*.erl")
    }


def _write_modules(root: Path, modules: dict[str, str]) -> None:
    for path, text in modules.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

"""Generator of onedata errors for erlang."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import os
import shutil
import subprocess

from .constants import ERROR_DEFINITIONS_ROOT_DIR, OUTPUT_DIR
from .definitions import load_definitions
from .errno import errno_hrl
from .error_module import error_modules
from .errors_module import errors_erl
from .headers import error_attrs_hrl, errors_hrl
from .od_error import od_error_erl


def main() -> None:
    """Generate the code of the definitions into OUTPUT_DIR, which ctool copies from."""
    write_files(OUTPUT_DIR, generate(ERROR_DEFINITIONS_ROOT_DIR, read_version()))


def generate(definitions_dir: str, version: str) -> dict[str, str]:
    """Return the generated files, by their paths under the output directory."""
    error_groups = load_definitions(definitions_dir)
    return {
        "errno.hrl": errno_hrl(),
        "error_attrs.hrl": error_attrs_hrl(error_groups),
        "errors.hrl": errors_hrl(error_groups),
        "od_error.erl": od_error_erl(error_groups, version),
        "errors.erl": errors_erl(),
        **error_modules(error_groups),
    }


def write_files(output_dir: str, files: dict[str, str]) -> None:
    """Replace the content of `output_dir` with `files`."""
    shutil.rmtree(output_dir, ignore_errors=True)
    for path, content in files.items():
        file_path = os.path.join(output_dir, path)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)


def read_version() -> str:
    """Return the current commit of the repository, or "unknown" when git can't give it."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        )
        return result.stdout.strip()[:8]
    except (OSError, subprocess.SubprocessError):
        return "unknown"


if __name__ == "__main__":
    main()

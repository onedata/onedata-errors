---
audience: maintainer
source_modules:
  - onedata-errors/Makefile
  - onedata-errors/pyproject.toml
  - onedata-errors/generators/erlang/constants.py
  - onedata-errors/generators/erlang/templates/errors.erl.template
  - onedata-errors/generators/erlang/templates/errors.hrl.template
  - onedata-errors/generators/erlang/templates/od_error.erl.template
  - onedata-errors/tests/conftest.py
  - onedata-errors/tests/test_golden.py
  - ctool/scripts/generate_errors.sh
source_commits:
  onedata-errors: 84b6edf
  ctool: ebf6aefb
---

# Changing the Erlang generator

From a change to the generator's code to a pull request whose tests pass. The
expected files show what the change does. ctool's build runs on Python 3.8 and
generates the same code as your `.venv`.

## Prerequisites

- A checkout set up as in CONTRIBUTING's [Setup](../../CONTRIBUTING.md#setup).
- How the generator works: [The Erlang
  generator](../internals/erlang-generator.md).
- For the builder check, Docker. Without it, run the Python 3.8 diff of
  [step 3](#3-check-the-change-on-python-38) instead, on uv's own Python.

## 1. Make the change

Some kinds of change need more than the code:

- **A new class** needs an entry in `ERROR_CLASSES` in
  `generators/erlang/constants.py` and a row in the reference's [class
  table](../reference.md#classes); the two hold the same classes. Say in the
  pull request why no class of the table fits. A class with a new HTTP status
  code also needs the code in `HTTP_CODE_TO_MACRO`. Without it, `make erlang`
  stops with a `KeyError`; see CONTRIBUTING's [Overriding the HTTP status code
  or errno](../../CONTRIBUTING.md#overriding-the-http-status-code-or-errno).
- **Generated code that calls a function ctool lacks** needs the function in
  ctool; see [Taking a change to
  ctool](taking-a-change-to-ctool.md#3-change-the-code-of-ctool).
- **`ctx`** is built where the error is raised, by `od_error.erl`. The generator
  makes `od_error.erl` from `generators/erlang/templates/od_error.erl.template`.
  Keep the module and the line in `ctx`: the services' code is public. Put no
  stack trace into `ctx`.
- **A new runtime dependency** goes first into the builder image, built in
  `dockers-devel`. A new tag of the image goes into `BUILDER_IMAGE` in the
  `Makefile`, and into the `dockers.config` of `bamboos`. ctool's build reads
  that file. Then add the dependency to `dependencies` in `pyproject.toml` and
  to `uv.lock`, and give the uv commands of step 3 a `--with` for it.
- **A new field of the JSON** goes into `ctx`. From Oneprovider 21.02.9 and 25.0
  onward, a service that passes an error on keeps the keys of `ctx` that it
  doesn't know. It drops the top-level keys that it doesn't know from an error
  that it recognizes. See [Decoding](../reference.md#decoding).

Generate the code with `make erlang PYTHON=.venv/bin/python`: it ends without
an error and writes `generated/erlang/`.

## 2. Run the tests, and write the expected files anew

`make check` runs the golden test, `tests/test_golden.py`. The test generates
the files from the definitions in `tests/golden/definitions/`, compares them
with the expected ones in `tests/golden/expected/`, and fails on any difference.
When your change alters the generated files on purpose, write the expected ones
anew:

```bash
uv run pytest tests/test_golden.py --update-golden
make check
```

`make check` passes. The diff of `tests/golden/expected/` shows what the change
alters.

## 3. Check the change on Python 3.8

ctool's build runs the generator without uv, with the system `python3` of the
builder image: Python 3.8. In `make check`, ruff flags syntax newer than 3.8,
such as a `type` statement. The rest of `make check` runs on the Python of
`.venv`. So it misses code that 3.8 parses but fails to run: a type alias such
as `Lines = list[str]`, a base class such as `dict[str, str]`, and newer
standard library APIs such as `str.removeprefix`.

Run `make builder-check`. It runs the generator in the builder image
(`BUILDER_IMAGE` in the `Makefile`), and compares the output with the output of
`.venv`: it ends with "builder output matches".

Run the builder check in a clone. In a linked git worktree, the container can't
read the commit. So `od_error.erl` differs in the commit that it carries; see
[The Erlang generator](../internals/erlang-generator.md#files-and-templates).

Without Docker, run the Python 3.8 diff instead, in the repository's root:
the generator reads `definitions/` and writes `generated/erlang/`, both
relative to the working directory. The diff ends with "Python 3.8 output
matches":

```bash
uv python install 3.8   # once
out=$(mktemp -d)
make erlang PYTHON=.venv/bin/python && mv generated "$out/venv"
uv run --no-project --python 3.8 --with 'pyyaml>=6.0' python -m generators.erlang.gen_erl
diff -r "$out/venv" generated && echo "Python 3.8 output matches"
```

uv's Python and PyYAML aren't the image's. But the Python 3.8 diff fails, as the
builder check does, on code that needs a newer Python.

The builder check and the Python 3.8 diff run only the code that generating
the current definitions reaches. Run the tests on Python 3.8 too: they also
reach the code that refuses an invalid definition.

```bash
uv run --no-project --python 3.8 --with 'pyyaml>=6.0' --with pytest \
    python -m pytest
```

## 4. Compare the generated code before and after

This check is optional. It covers what the golden test doesn't: the files
generated from the real definitions. For an uncommitted change:

```bash
out=$(mktemp -d)
git stash -u                          # set your change aside
make erlang PYTHON=.venv/bin/python && mv generated "$out/before"
git stash pop                         # bring it back
make erlang PYTHON=.venv/bin/python
diff -r "$out/before" generated
```

Without an uncommitted change, `git stash -u` saves nothing. Then
`git stash pop` brings back an older stash. With your change committed, check
out the commit that it starts from in place of `git stash -u`, and your change
again in place of `git stash pop`. `od_error.erl` then also differs in the
commit that it carries.

The diff shows only what your change means to alter.

## 5. Submit the change

Commit, and [submit the change](../../CONTRIBUTING.md#submitting-a-change).
[Taking a change to ctool](taking-a-change-to-ctool.md) says how it reaches the
services.

## Checklist

The places that a change to the generator touches.

### `onedata-errors`

- [ ] the generator's code in `generators/erlang/`, with `make erlang` ending
      without an error
- [ ] for a new class, its entry in `ERROR_CLASSES` in
      `generators/erlang/constants.py` and its row in the reference's [class
      table](../reference.md#classes)
- [ ] for a class with a new HTTP status code, the code in `HTTP_CODE_TO_MACRO`
      in `generators/erlang/constants.py`
- [ ] for a new runtime dependency, the dependency in `pyproject.toml` and
      `uv.lock`, and the builder image's new tag in `BUILDER_IMAGE`
- [ ] `tests/golden/expected/`, written anew
- [ ] the docs that state what the change alters, updated in the same pull
      request; see CONTRIBUTING's [Docs](../../CONTRIBUTING.md#docs)

### `ctool`

- [ ] the bump of the `onedata_errors` submodule, with the regenerated
      files; see [Taking a change to ctool](taking-a-change-to-ctool.md)
- [ ] for a class with a new HTTP status code, its macro in
      `include/http/codes.hrl`
- [ ] the functions that the generated code calls and ctool lacks

### `dockers-devel` and `bamboos`

- [ ] for a new runtime dependency, the builder image with it, and its new
      tag in the `dockers.config` of `bamboos`

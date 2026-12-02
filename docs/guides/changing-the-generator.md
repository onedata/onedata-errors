---
audience: maintainer
source_modules:
  - onedata-errors/Makefile
  - onedata-errors/generators/erlang/constants.py
  - onedata-errors/generators/erlang/templates/od_error.erl.template
  - onedata-errors/tests/test_golden.py
  - ctool/scripts/generate_errors.sh
source_commits:
  onedata-errors: 84b6edf
  ctool: ebf6aefb
---

# Changing the Erlang generator

How the generator works is in [The Erlang
generator](../internals/erlang-generator.md). Run these checks on a change to
its code before its pull request:

| Check | How | Required |
|---|---|---|
| the tests, the golden test among them | `make check` | ✓ |
| the builder check | `make builder-check`, or the Python 3.8 diff without Docker; see [Python 3.8](#python-38) | ✓ |
| the tests on Python 3.8 | see [Python 3.8](#python-38) | ✓ |
| the before-and-after diff | see [What the change does to the generated code](#what-the-change-does-to-the-generated-code) | — |

## Python 3.8

ctool's build runs the generator with the system `python3` of the builder
image, without uv, and that's Python 3.8. So:

- **The code stays runnable on Python 3.8.** Newer syntax that Python evaluates,
  as in a type alias or a base class, fails on 3.8, and so do newer standard
  library APIs. `make check` catches neither, because it runs on the Python of
  `.venv`.
- **Run `make builder-check` as well as `make check`.** It needs Docker to run
  the builder image (`BUILDER_IMAGE` in the Makefile), runs the generator there,
  and compares the output with the output of `.venv`. Without Docker, run the
  Python 3.8 diff instead:

  ```bash
  uv python install 3.8   # once
  out=$(mktemp -d)
  make erlang PYTHON=.venv/bin/python && mv generated "$out/venv"
  uv run --no-project --python 3.8 --with 'pyyaml>=6.0' python -m generators.erlang.gen_erl
  diff -r "$out/venv" generated && echo "Python 3.8 output matches"
  ```

  uv's Python and PyYAML aren't the image's, but the Python 3.8 diff fails, as
  `make builder-check` does, on code that needs a newer Python.
- **Run the tests on Python 3.8 too.** The builder check and the Python 3.8 diff
  run only the code that generating the current definitions reaches; the tests
  also reach the code that refuses an invalid definition:

  ```bash
  uv run --no-project --python 3.8 --with 'pyyaml>=6.0' --with pytest \
      python -m pytest
  ```

- **A new runtime dependency goes into the builder image first.** The team
  builds the image in `dockers-devel`. Propose the dependency in an [issue](../../CONTRIBUTING.md#reporting-issues)
  before the change that needs it.

## What the change does to the generated code

Two checks show what a change does to the generated code. `make check` runs the
golden test, `tests/test_golden.py`. It generates the files from the
definitions in `tests/golden/definitions/`, compares them with the expected
ones in `tests/golden/expected/`, and fails on any difference. When your change
alters the generated files on purpose, write the expected ones anew; the diff of
`tests/golden/expected/` then shows what it alters:

```bash
uv run pytest tests/test_golden.py --update-golden
```

The before-and-after diff covers what the golden test doesn't: the files
generated from the real definitions. It compares the whole output without your
change and with it. For an uncommitted change:

```bash
out=$(mktemp -d)
git stash -u                          # set your change aside
make erlang PYTHON=.venv/bin/python && mv generated "$out/before"
git stash pop                         # bring it back
make erlang PYTHON=.venv/bin/python
diff -r "$out/before" generated
```

Without an uncommitted change, `git stash -u` saves nothing, and `git stash
pop` brings back an older stash. With your change committed, check out the
commit that it starts from in place of `git stash -u`, and your change again
in place of `git stash pop`; `od_error.erl` then also differs in the commit
that it stamps.

## Classes, codes, and the error's JSON

- **A new class** needs an entry in `ERROR_CLASSES` in
  `generators/erlang/constants.py`, which holds the classes of the reference's
  [class table](../reference.md#classes), and a row in that table; say in the
  pull request why no class there fits.
- **`ctx`** is built where the error is raised, by `od_error.erl`, which the
  generator makes from `generators/erlang/templates/od_error.erl.template`. The
  module and the line stay in responses, since the services' code is public, and
  a stack trace never goes into `ctx`.
- **A new field of the JSON** passes an older service only in `ctx`: a
  service that passes an error on keeps the keys of `ctx` that it doesn't
  know, and drops the top-level keys that it doesn't know; see
  [Decoding](../reference.md#decoding).

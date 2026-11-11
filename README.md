# Onedata errors

`onedata-errors` holds the definitions of the errors that Onedata services
report, and the generators that turn them into error-handling code. An error
is defined once, in a YAML file: its ID, its class, its description, and, when
it has them, its arguments and a hint. The class says what the client has to
do about the error, and gives it its HTTP status code and POSIX error code.
Every service then handles the error and reports it in its REST API the same
way.

A definition reaches a service in three steps:

1. You define the error in a YAML file under `definitions/`; see
   [Defining an error](CONTRIBUTING.md#defining-an-error).
2. A generator turns the definitions into code. You don't have to run it:
   `make check` runs it here, and ctool's build in step 3; see
   [Generating the code](#generating-the-code). Erlang is the only target,
   in `generators/erlang/`.
3. The change goes to ctool, the library that the Erlang services share:
   its build runs the generator, and its repository holds the generated
   code. The team takes it there; see
   [Taking a change to ctool](CONTRIBUTING.md#taking-a-change-to-ctool).
   A service gets the error when it moves to that commit of ctool.

## Generating the code

Clone the repository, or your fork of it when you plan a pull request; see
[Submitting a change](CONTRIBUTING.md#submitting-a-change). You need:

- **[uv](https://docs.astral.sh/uv/)** — creates `.venv` with the
  dependencies.
- **`git`** — the generator stamps the repository's commit into
  `od_error.erl`, and writes `unknown` without it.

```bash
make sync                             # create .venv (uv sync)
make erlang PYTHON=.venv/bin/python   # generate with the Python of .venv
```

`make erlang` without `PYTHON` runs the `python3` on your `PATH`, which then
needs PyYAML, the generator's only dependency. ctool's build runs it that
way.

The generator reads `definitions/` and writes to `generated/erlang/`, both
relative to the working directory, which under `make` is the repository root.
Git ignores the output here: it's committed in ctool. Run the generator to see
what a definition turns into.

| Output | Holds |
|---|---|
| `errno.hrl` | a macro per POSIX error code (`?EXXX`) |
| `error_attrs.hrl` | the ID of every error and the name of its module, as macros, and a map from ID to module |
| `errors.hrl` | the error macros (`?ERR_*`) and the record definitions |
| `errors.erl` | the interface that a service calls: `to_json/1`, `from_json/1`, `to_http_code/1`, `to_errno/1`, `is_known_error/1`, `is_posix_code/1`, and `posix_codes/0` |
| `od_error.erl` | the behaviour specification, the common types, and utility functions |
| `types/` | a module per error, in a directory per category; each implements the `od_error` behaviour for its error, and a [deprecated](CONTRIBUTING.md#erlang-specific-keys) error has none |

## Development

ruff lints and formats the generator, mypy type-checks it, and pytest tests
it, all through uv:

```bash
make format          # autofix + format (run before committing)
make check           # lint, type-check, and test
make builder-check   # generator output on the builder's Python 3.8 (requires docker)
```

`make help` lists all targets. The tests in `tests/` check the consistency of
the error definitions, run the generator end to end, and compare the error
modules that it generates from the definitions in `tests/golden/` with the
expected ones.

`make builder-check` needs Docker to run the builder image, the image that
ctool's build runs in (`BUILDER_IMAGE` in the Makefile). It runs
the generator there, on the image's Python 3.8, and compares the output
with the output of `.venv`. A change to the generator's code needs it; see
[Changing the generator's code](CONTRIBUTING.md#changing-the-generators-code).
Without Docker, compare with uv's Python 3.8 instead:

```bash
uv python install 3.8   # once
out=$(mktemp -d)
make erlang PYTHON=.venv/bin/python && mv generated "$out/venv"
uv run --no-project --python 3.8 --with 'pyyaml>=6.0' python -m generators.erlang.gen_erl
diff -r "$out/venv" generated && echo "Python 3.8 output matches"
```

uv's Python and PyYAML aren't the image's, but the comparison fails, as
`make builder-check` does, on code that needs a newer Python. Neither runs the
code that no definition reaches; for that code, run the tests on Python 3.8, as
[Changing the generator's code](CONTRIBUTING.md#changing-the-generators-code)
says.

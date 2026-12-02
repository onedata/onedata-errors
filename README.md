# Onedata errors

`onedata-errors` is the catalog of the errors that Onedata services report. Each
error is defined once, in a YAML file: its `id`, its class, which says what the
client has to do about it, the values it carries, and the text that a person
reads. Every service reports an error the same way, so a client recognizes it by
its `id`, whichever service reports it. The repository also holds a generator
that turns the definitions into Erlang code for the Onedata services; another
system can generate its own code from the same files, except for the few errors
that are partly written in Erlang; see the
[reference](docs/reference.md#errors-partly-written-in-erlang).

## Definitions

The definitions are in `definitions/`, in a directory per category. One of
them, `definitions/general/service_unavailable.yaml`:

```yaml
id: serviceUnavailable
class: UNAVAILABLE
description: >-
  The service required for this operation is currently unavailable (offline, unreachable, or disrupted).
hint: >-
  Retry the request later.
```

A service reports this error as JSON, under the key `error` of a REST
response, with the HTTP status code 503 that its class gives it:

```json
{
  "id": "serviceUnavailable",
  "description": "The service required for this operation is currently unavailable (offline, unreachable, or disrupted).",
  "hint": "Retry the request later.",
  "ctx": {
    "timestamp": "2026-11-11T14:39:15.886Z",
    "serviceReleaseVersion": "…",
    "serviceId": "…",
    "serviceDomain": "…",
    "serviceBuildVersion": "…",
    "service": "opw",
    "onedataErrorsRevision": "…",
    "module": "…",
    "line": 42
  }
}
```

The [reference](docs/reference.md) describes every field of a definition,
the classes, the argument types, and the error's JSON.

## Generated code

The generator in `generators/erlang/` turns the definitions into code for
ctool, the library that the Erlang services of Onedata share:

1. An error is defined or changed here; see
   [CONTRIBUTING](CONTRIBUTING.md#defining-an-error).
2. ctool's build runs the generator, and its repository holds the generated
   code. The team takes each change there; see
   [Taking a change to ctool](docs/guides/taking-a-change-to-ctool.md).
3. A service gets the error when it moves to that commit of ctool.

To see what a definition turns into, generate the code with
[uv](https://docs.astral.sh/uv/):

```bash
make sync                             # create .venv (uv sync)
make erlang PYTHON=.venv/bin/python   # generate with the Python of .venv
```

The code goes to `generated/erlang/`, which git ignores here: it's committed
in ctool. How the generator works is in
[The Erlang generator](docs/internals/erlang-generator.md).

## Documentation

- [Error definitions](docs/reference.md) — each field of a definition, the
  classes and argument types, the error's JSON, and what stays stable between
  versions.
- [The Erlang generator](docs/internals/erlang-generator.md) — how the
  generator turns the definitions into code, and how the code reaches ctool.
- [CONTRIBUTING](CONTRIBUTING.md) — how to add or change an error.
- The guides — [changing the Erlang
  generator](docs/guides/changing-the-generator.md), [adding an argument
  type](docs/guides/adding-an-argument-type.md), [taking a change to
  ctool](docs/guides/taking-a-change-to-ctool.md), and [adding a POSIX error
  code](docs/guides/adding-a-posix-error-code.md).

## Compatibility

An error's `id` never changes, and the `id` of a removed error is never used
again; what else stays the same between versions is in the reference's
[Stability](docs/reference.md#stability). A service has the definitions of the
commit of this repository that its ctool pins, and the errors it reports carry
that commit in `ctx` as `onedataErrorsRevision`. Generate from `develop` for the
newest Onedata; for an older version, from the commit that its ctool pins.

The generator's code runs on Python 3.8, the Python of the image that ctool's
build runs in; the development setup uses Python 3.12 or later.

## License

MIT; see [LICENSE.txt](LICENSE.txt).

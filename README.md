# Error Definitions

## Table of Contents
- [Overview](#overview)
- [Structure](#structure)
- [Error Definition Guide](#error-definition-guide)
  - [File Location and Naming](#file-location-and-naming)
  - [Error Definition Structure](#error-definition-structure)
  - [Examples](#examples)
  - [Best Practices](#best-practices)
- [Type System](#type-system)
  - [Available Types](#available-types)
  - [Adding New Types](#adding-new-types)
- [POSIX Error Codes](#posix-error-codes)
- [Code Generation](#code-generation)
  - [Erlang](#erlang)
- [Development](#development)

## Overview

This repository provides a framework for defining and handling errors across Onedata services:
- Standardized error definitions in YAML format
- Code generation for consistent error handling
- Uniform error responses in REST APIs

The workflow:
1. Define errors in YAML files
2. Generate code using provided generators 
3. Use generated code in your service

## Structure

Error definitions are stored in `definitions/` directory, organized by categories.

## Error Definition Guide

### File Location and Naming

New error definitions should be added to appropriate category under `definitions/` 
directory following these conventions:
- Use snake_case for filenames
- Name should reflect the error condition
- Extension must be `.yaml`

Example: `definitions/auth/invalid_credentials.yaml`

### Error Definition Structure

Each error definition may include the following fields:

```yaml
# (required) Unique identifier of the error (camelCase)
id: invalidCredentials

# (optional) List of arguments used in description and returned in error details
args:
  # May be referenced in description
  - name: token
    # Argument type (see Type System for available types)
    type: TokenType
    # (optional, defaults to false) Specifies if argument can be null/missing
    nullable: false
    # (optional) Text to show in description when value is null/missing
    print_if_null: no details available

# (required) Human-readable error description with {argName} placeholders
description: >-
  Invalid credentials provided. Token: {token}

# (required) HTTP status code for REST API responses
http_code: 401

# (optional, defaults to EINVAL) POSIX error number 
# (full list: `ERRNOS` in `generators/erlang/constants.py`, see POSIX Error Codes)
errno: EACCES
```

### Examples

#### Simple Error

```yaml
id: serviceUnavailable
http_code: 503
description: The service is temporarily unavailable. Please try again later.
```

#### Complex Error

```yaml
id: tokenCaveatUnverified
args:
  - name: caveat
    type: UnverifiedCaveat
  - name: requiredPermission
    type: Binary
description: |-
  Token verification failed.
  Unverified caveat: {caveat}
  Required permissions: {requiredPermission}
http_code: 403
```

### Best Practices

#### Description Formatting

- **Preferred** Use `>-` for folding text block into a single line (newlines are converted to spaces).
- Use `|-` for multiline descriptions to preserve formatting (newlines are kept).
- Use `{argumentName}` for argument placeholders in descriptions. The actual values for these arguments will be inserted according to the `print_encoding_strategy`, which can be found in the respective argument type classes.
- Use `"` as quotes instead of `'`.
- Consider message readability.

## Type System

Each type must be implemented for all supported generators to work properly. 
For example, Erlang generator type implementations can be found in 
`./generators/erlang/error_args/types/`.

### Available Types

- `AaiService` - AAI (Authentication and Authorization Infrastructure) service type  
- `AaiSubject` - AAI (Authentication and Authorization Infrastructure) subject type
- `AtmDataType` - Automation data type
<!--- TODO VFS-12587 Replace with List<AtmDataType> -->
- `AtmDataTypes` - List of Automation data types
- `AtmStoreTypes` - List of Automation store types
- `AtmTaskArgumentValueBuilderType` - Automation task argument value builder type
<!--- TODO VFS-12587 Replace with List<AtmTaskArgumentValueBuilderType> -->
- `AtmTaskArgumentValueBuilderTypes` - List of Automation task argument value builder types
- `AtmWorkflowSchemaIds` - List of Automation workflow schema IDs
<!--- TODO VFS-12588 Replace with Enum type with concrete set of values -->
- `Atom` - Erlang atom
- `Binaries` - List of binary strings
- `Binary` - Binary string (default)
- `DnsServers` - List of DNS servers
- `GriEntityType` - GRI entity type
- `Integer` - Integer number
- `InviteTokenType` - Invite token type
- `Json` - JSON value
- `OnedataError` - Onedata error
<!--- TODO VFS-12589 Remove this type -->
- `Path` - File system path
- `ProviderSupportStage` - Provider support stage
- `StorageSupportStage` - Storage support stage
- `TokenType` - Token type
- `TscLayout` - Time series collection layout
- `TscMetricConfig` - Time series collection metric configuration
- `UnverifiedCaveat` - Unverified caveat

### Adding New Types

Each type must be implemented separately for every supported generator. 
Below is an example of implementing a new type for the Erlang generator.

To handle a new argument type in Erlang generator:

1. Create file in `generators/erlang/error_args/types/`
2. Define class inheriting from `ErrorArgType`:

```python
from __future__ import annotations

from typing import ClassVar

from ..base import ErrorArgType
from ..translation.expressions import SimpleExpression
from ..translation.strategies import CustomStrategy, JsonEncodingStrategy


class MyType(ErrorArgType):
    """My custom type."""

    fmt_control_sequence: ClassVar[str] = "~ts"
    json_encoding_strategy: ClassVar[JsonEncodingStrategy] = CustomStrategy(
        SimpleExpression("my_module:to_json({erl_var})")
    )
```

Types are discovered automatically — no registration is needed.

Required class variables:
- `fmt_control_sequence`: Erlang format string
- Optional strategies:
  - `json_encoding_strategy`
  - `json_decoding_strategy`
  - `print_encoding_strategy`

## POSIX Error Codes

`ERRNOS` in `generators/erlang/constants.py` is the single list of POSIX error codes
known to Onedata. Everything else on the Erlang side is generated from it:

- `errno.hrl` — a `?EXXX` macro per code (plus aliases from `ERRNO_ALIASES`, e.g. `?ENOATTR`);
- `od_error:errno()` — the type of these codes (and `?OK`);
- `errors:is_posix_code/1` — `true` for exactly these codes;
- validation of the `errno` field in error definitions.

Adding a new code means adding it to `ERRNOS` and regenerating `ctool`. A code that has
to reach Oneclient must also be added to the `Status.Code` enum in `clproto`, which is
maintained separately.

## Code Generation

### Erlang

```bash
make erlang
```

The generator reads `definitions/` and writes to `generated/erlang/`, both relative to the
repository root. Its only dependency is PyYAML.

> [!IMPORTANT]
> The generated code is consumed by `ctool`, which keeps this repository as the
> `onedata_errors` submodule and regenerates the errors on every fresh build
> (`scripts/generate_errors.sh` → `make erlang`) with the system `python3` of the builder
> image — currently **Python 3.8** (`onedata/builder:25-1`), without uv. Hence:
> - `make erlang` runs plain `$(PYTHON)` (default `python3`), not `uv run`;
> - the code must stay runnable on Python 3.8 — modern typing syntax is fine thanks to
>   `from __future__ import annotations` (enforced by ruff), newer stdlib APIs are not;
> - no new runtime dependencies without adding them to the builder image first.
>
> `make builder-check` runs the generator in the builder image and compares its output
> with the one produced in the dev environment.

Generated components:
- `errno.hrl`
  - POSIX error code macros (?EXXX)
- `errors.hrl`
  - Error macros (?ERR_*)
  - Record definitions
- `errors.erl`
  - Error interface module
- `od_error.erl`
  - Behaviour specification
  - Common types
  - Utility functions
- `types/*.erl`
  - Type-specific handling
  - Custom formatting

## Development

The generator follows the Onedata Python project conventions (uv, ruff, mypy, pytest) —
see the `handbook/python` section of `onedata-dev-documentation`.

```bash
make sync            # create .venv (uv sync)
make format          # autofix + format — run before committing
make check           # lint + test — the full gate
make builder-check   # generator output on the builder's Python 3.8 (requires docker)
```

`make help` lists all targets. The tests (`tests/`) check the consistency of error
definitions (unique ids and names, known HTTP codes, resolvable description placeholders)
and run the generator end to end.

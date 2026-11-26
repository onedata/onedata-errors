"""Constants used in Erlang code generation."""

from __future__ import annotations

__author__ = "Bartosz Walkowicz"
__copyright__ = "Copyright (C) 2024-2026 Onedata (onedata.org)"
__license__ = "This software is released under the MIT license cited in LICENSE.txt"

import os
from typing import Final, NamedTuple

# Directory paths
ERROR_DEFINITIONS_ROOT_DIR: Final[str] = "definitions"
ERROR_DEFINITION_FILE_EXTENSION: Final[str] = ".yaml"
TEMPLATES_DIR: Final[str] = os.path.join(os.path.dirname(__file__), "templates")

# Output file paths
OUTPUT_DIR: Final[str] = "generated/erlang"
ERRORS_HRL_FILE_PATH: Final[str] = os.path.join(OUTPUT_DIR, "errors.hrl")
ERROR_ATTRS_HRL_FILE_PATH: Final[str] = os.path.join(OUTPUT_DIR, "error_attrs.hrl")
ERRORS_ERL_FILE_PATH: Final[str] = os.path.join(OUTPUT_DIR, "errors.erl")
ERRNO_HRL_FILE_PATH: Final[str] = os.path.join(OUTPUT_DIR, "errno.hrl")
OD_ERROR_FILE_PATH: Final[str] = os.path.join(OUTPUT_DIR, "od_error.erl")
ERROR_TYPES_DIR: Final[str] = os.path.join(OUTPUT_DIR, "types")

# Formatting
INDENT: Final[str] = 4 * " "
HORIZONTAL_COMMENT_LINE: Final[str] = "%%" + 68 * "-"

# HTTP status code mapping to Erlang macros
HTTP_CODE_TO_MACRO: Final[dict[int, str]] = {
    400: "?HTTP_400_BAD_REQUEST",
    401: "?HTTP_401_UNAUTHORIZED",
    403: "?HTTP_403_FORBIDDEN",
    404: "?HTTP_404_NOT_FOUND",
    405: "?HTTP_405_METHOD_NOT_ALLOWED",
    409: "?HTTP_409_CONFLICT",
    413: "?HTTP_413_PAYLOAD_TOO_LARGE",
    415: "?HTTP_415_UNSUPPORTED_MEDIA_TYPE",
    416: "?HTTP_416_RANGE_NOT_SATISFIABLE",
    426: "?HTTP_426_UPGRADE_REQUIRED",
    429: "?HTTP_429_TOO_MANY_REQUESTS",
    500: "?HTTP_500_INTERNAL_SERVER_ERROR",
    501: "?HTTP_501_NOT_IMPLEMENTED",
    503: "?HTTP_503_SERVICE_UNAVAILABLE",
    507: "?HTTP_507_INSUFFICIENT_STORAGE",
}


class ErrorClass(NamedTuple):
    """The HTTP status code and the default POSIX error code of a class of errors."""

    http_code: int
    errno: str


# Classes of errors by what the client is to do about them, named as gRPC's status
# codes. An error of a class gets the class's HTTP status code and POSIX error code,
# unless its definition overrides one of them with a reason.
ERROR_CLASSES: Final[dict[str, ErrorClass]] = {
    "INVALID_ARGUMENT": ErrorClass(400, "EINVAL"),
    "FAILED_PRECONDITION": ErrorClass(409, "EPERM"),
    "ABORTED": ErrorClass(409, "EAGAIN"),
    "NOT_FOUND": ErrorClass(404, "ENOENT"),
    "ALREADY_EXISTS": ErrorClass(409, "EEXIST"),
    "UNAUTHENTICATED": ErrorClass(401, "EACCES"),
    "PERMISSION_DENIED": ErrorClass(403, "EACCES"),
    "RESOURCE_EXHAUSTED": ErrorClass(409, "ENOSPC"),
    "UNAVAILABLE": ErrorClass(503, "EAGAIN"),
    "UNIMPLEMENTED": ErrorClass(501, "ENOTSUP"),
    "INTERNAL": ErrorClass(500, "EIO"),
    "UNKNOWN": ErrorClass(500, "EIO"),
}

# POSIX error codes known to Onedata: a name for every error number of Linux, and the
# second names EWOULDBLOCK and ENOTSUP. The single source of the errno.hrl macros, the
# od_error:errno() type, errors:is_posix_code/1 and errors:posix_codes/0 — adding a code
# here is enough on the Erlang side (the clproto wire enum is maintained separately).
ERRNOS: Final[tuple[str, ...]] = (
    "E2BIG",
    "EACCES",
    "EADDRINUSE",
    "EADDRNOTAVAIL",
    "EADV",
    "EAFNOSUPPORT",
    "EAGAIN",
    "EALREADY",
    "EBADE",
    "EBADF",
    "EBADFD",
    "EBADMSG",
    "EBADR",
    "EBADRQC",
    "EBADSLT",
    "EBFONT",
    "EBUSY",
    "ECANCELED",
    "ECHILD",
    "ECHRNG",
    "ECOMM",
    "ECONNABORTED",
    "ECONNREFUSED",
    "ECONNRESET",
    "EDEADLK",
    "EDESTADDRREQ",
    "EDOM",
    "EDOTDOT",
    "EDQUOT",
    "EEXIST",
    "EFAULT",
    "EFBIG",
    "EHOSTDOWN",
    "EHOSTUNREACH",
    "EHWPOISON",
    "EIDRM",
    "EILSEQ",
    "EINPROGRESS",
    "EINTR",
    "EINVAL",
    "EIO",
    "EISCONN",
    "EISDIR",
    "EISNAM",
    "EKEYEXPIRED",
    "EKEYREJECTED",
    "EKEYREVOKED",
    "EL2HLT",
    "EL2NSYNC",
    "EL3HLT",
    "EL3RST",
    "ELIBACC",
    "ELIBBAD",
    "ELIBEXEC",
    "ELIBMAX",
    "ELIBSCN",
    "ELNRNG",
    "ELOOP",
    "EMEDIUMTYPE",
    "EMFILE",
    "EMLINK",
    "EMSGSIZE",
    "EMULTIHOP",
    "ENAMETOOLONG",
    "ENAVAIL",
    "ENETDOWN",
    "ENETRESET",
    "ENETUNREACH",
    "ENFILE",
    "ENOANO",
    "ENOBUFS",
    "ENOCSI",
    "ENODATA",
    "ENODEV",
    "ENOENT",
    "ENOEXEC",
    "ENOKEY",
    "ENOLCK",
    "ENOLINK",
    "ENOMEDIUM",
    "ENOMEM",
    "ENOMSG",
    "ENONET",
    "ENOPKG",
    "ENOPROTOOPT",
    "ENOSPC",
    "ENOSR",
    "ENOSTR",
    "ENOSYS",
    "ENOTBLK",
    "ENOTCONN",
    "ENOTDIR",
    "ENOTEMPTY",
    "ENOTNAM",
    "ENOTRECOVERABLE",
    "ENOTSOCK",
    "ENOTSUP",
    "ENOTTY",
    "ENOTUNIQ",
    "ENXIO",
    "EOPNOTSUPP",
    "EOVERFLOW",
    "EOWNERDEAD",
    "EPERM",
    "EPFNOSUPPORT",
    "EPIPE",
    "EPROTO",
    "EPROTONOSUPPORT",
    "EPROTOTYPE",
    "ERANGE",
    "EREMCHG",
    "EREMOTE",
    "EREMOTEIO",
    "ERESTART",
    "ERFKILL",
    "EROFS",
    "ESHUTDOWN",
    "ESOCKTNOSUPPORT",
    "ESPIPE",
    "ESRCH",
    "ESRMNT",
    "ESTALE",
    "ESTRPIPE",
    "ETIME",
    "ETIMEDOUT",
    "ETOOMANYREFS",
    "ETXTBSY",
    "EUCLEAN",
    "EUNATCH",
    "EUSERS",
    "EWOULDBLOCK",
    "EXDEV",
    "EXFULL",
)

# Extra errno.hrl macro names that resolve to one of ERRNOS.
ERRNO_ALIASES: Final[dict[str, str]] = {
    "ENOATTR": "ENODATA",
}

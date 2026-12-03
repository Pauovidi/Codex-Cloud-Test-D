"""Validate JSON text and UTF-8 files with the Python standard library."""

import json
import re
import sys
from dataclasses import asdict, dataclass
from enum import Enum
from os import PathLike
from pathlib import Path
from typing import NoReturn


@dataclass(frozen=True)
class ValidationError:
    """A diagnostic with 1-based line and column and a 0-based character offset."""

    message: str
    line: int | None = None
    column: int | None = None
    position: int | None = None


class FileValidationStatus(str, Enum):
    """The outcome of reading, decoding, and validating a JSON file."""

    VALID = "valid"
    READ_ERROR = "read_error"
    ENCODING_ERROR = "encoding_error"
    FORMAT_ERROR = "format_error"


@dataclass(frozen=True)
class FileValidationResult:
    """A status and optional diagnostic from validate_json_file.

    A valid file has no error. A format error uses validate_json's diagnostic.
    Read and encoding errors have no text coordinates. For an encoding error,
    byte_position gives the 0-based offset of the first invalid UTF-8 sequence.
    """

    status: FileValidationStatus
    error: ValidationError | None = None
    byte_position: int | None = None

    @property
    def is_valid(self) -> bool:
        return self.status == FileValidationStatus.VALID


class _InvalidConstant(ValueError):
    pass


_STRING_OR_CONSTANT = re.compile(r'"(?:[^"\\]|\\.)*"|(-?Infinity|NaN)', re.DOTALL)


def _reject_constant(token: str) -> NoReturn:
    raise _InvalidConstant(token)


def _decode_error(error: json.JSONDecodeError) -> ValidationError:
    return ValidationError(error.msg, error.lineno, error.colno, error.pos)


def validate_json(text: str) -> ValidationError | None:
    """Return None for valid JSON or a diagnostic for the first error."""
    if not isinstance(text, str):
        return ValidationError("Expected a string")

    try:
        # Validation needs only the numeric syntax, so leave numeric values as text.
        json.loads(text, parse_int=str, parse_float=str, parse_constant=_reject_constant)
    except json.JSONDecodeError as error:
        return _decode_error(error)
    except _InvalidConstant as error:
        constant = str(error)
        message = f"{constant} is not a valid JSON constant"
        # The decoder supplies the token only. Skip quoted strings to locate it.
        for token in _STRING_OR_CONSTANT.finditer(text):
            if token.group(1) == constant:
                return _decode_error(json.JSONDecodeError(message, text, token.start()))
        return ValidationError(message)
    except RecursionError:
        return ValidationError("JSON nesting exceeds the parser limit")

    return None


def validate_json_file(path: str | PathLike[str]) -> FileValidationResult:
    """Read a path as UTF-8 and return the outcome of validate_json on its text.

    The decoded text is passed through verbatim, so a UTF-8 BOM is a format
    error and diagnostic character offsets include the original line endings.
    """
    try:
        data = Path(path).read_bytes()
    except (OSError, ValueError) as error:
        return FileValidationResult(
            FileValidationStatus.READ_ERROR, ValidationError(str(error))
        )

    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        return FileValidationResult(
            FileValidationStatus.ENCODING_ERROR,
            ValidationError(error.reason),
            byte_position=error.start,
        )

    diagnostic = validate_json(text)
    if diagnostic is not None:
        return FileValidationResult(FileValidationStatus.FORMAT_ERROR, diagnostic)

    return FileValidationResult(FileValidationStatus.VALID)


def _print_cli_result(
    status: str, error: ValidationError | None, byte_position: int | None = None
) -> None:
    diagnostic = None
    if error is not None:
        diagnostic = {
            field: value for field, value in asdict(error).items() if value is not None
        }
        if byte_position is not None:
            diagnostic["byte_position"] = byte_position

    print(json.dumps({"status": status, "diagnostic": diagnostic}))


def _main(args: list[str]) -> int:
    if len(args) != 1:
        _print_cli_result(
            "usage_error", ValidationError("Usage: python -m json_validator <file>")
        )
        return 2

    result = validate_json_file(args[0])
    _print_cli_result(result.status.value, result.error, result.byte_position)
    if result.is_valid:
        return 0
    if result.status == FileValidationStatus.FORMAT_ERROR:
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))

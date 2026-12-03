"""Validate JSON text with the Python standard library."""

import json
import re
from dataclasses import dataclass
from typing import NoReturn


@dataclass(frozen=True)
class ValidationError:
    """A diagnostic with 1-based line and column and a 0-based character offset."""

    message: str
    line: int | None = None
    column: int | None = None
    position: int | None = None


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

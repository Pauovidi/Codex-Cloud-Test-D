import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from json_validator import (
    FileValidationResult,
    FileValidationStatus,
    ValidationError,
    validate_json,
    validate_json_file,
)


class JsonValidatorTests(unittest.TestCase):
    def test_object(self):
        self.assertIsNone(validate_json('{"name": "Pau", "items": [1, 2]}'))

    def test_nested_array_with_unicode_and_whitespace(self):
        self.assertIsNone(validate_json('\n [null, {"ciudad": "Bogotá"}, [true]] \t'))

    def test_scalar_values(self):
        for text in ('"text"', "42", "-2.5e+4", "true", "false", "null"):
            with self.subTest(text=text):
                self.assertIsNone(validate_json(text))

    def test_empty_containers_and_string(self):
        for text in ("{}", "[]", '""'):
            with self.subTest(text=text):
                self.assertIsNone(validate_json(text))

    def test_large_numbers(self):
        self.assertIsNone(validate_json("9" * 5000))
        self.assertIsNone(validate_json("1e10000"))

    def test_empty_document(self):
        self.assertEqual(validate_json(""), ValidationError("Expecting value", 1, 1, 0))

    def test_whitespace_only_document(self):
        self.assertEqual(
            validate_json(" \n\t"), ValidationError("Expecting value", 2, 2, 3)
        )

    def test_missing_value_coordinates(self):
        self.assertEqual(
            validate_json('{\n  "a":\n}'),
            ValidationError("Expecting value", 3, 1, 9),
        )

    def test_trailing_data_coordinates(self):
        self.assertEqual(
            validate_json('"é" false'), ValidationError("Extra data", 1, 5, 4)
        )

    def test_unterminated_string(self):
        self.assertEqual(
            validate_json('"text'),
            ValidationError("Unterminated string starting at", 1, 1, 0),
        )

    def test_unescaped_control_character(self):
        error = validate_json('"line\nbreak"')
        self.assertIsNotNone(error)
        self.assertIn("Invalid control character", error.message)
        self.assertEqual((error.line, error.column, error.position), (1, 6, 5))

    def test_nonfinite_constants(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                self.assertEqual(
                    validate_json(constant),
                    ValidationError(f"{constant} is not a valid JSON constant", 1, 1, 0),
                )

    def test_nonfinite_constant_after_escaped_string(self):
        text = '["-Infinity", "escaped \\"-Infinity\\"",\n -Infinity]'
        self.assertEqual(
            validate_json(text),
            ValidationError(
                "-Infinity is not a valid JSON constant", 2, 2, text.rindex("-Infinity")
            ),
        )

    def test_non_string_input(self):
        self.assertEqual(validate_json(b"null"), ValidationError("Expected a string"))

    def test_nested_arrays(self):
        self.assertIsNone(validate_json("[" * 50 + "0" + "]" * 50))

    def test_parser_recursion_error(self):
        with patch("json_validator.json.loads", side_effect=RecursionError):
            self.assertEqual(
                validate_json("[0]"),
                ValidationError("JSON nesting exceeds the parser limit"),
            )


class JsonFileValidatorTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "document.json"

    def test_utf8_file_with_path_or_string(self):
        self.path.write_bytes('{"ciudad": "Bogotá", "emoji": "🌎"}'.encode("utf-8"))
        for path in (self.path, str(self.path)):
            with self.subTest(path_type=type(path)):
                result = validate_json_file(path)
                self.assertEqual(
                    result, FileValidationResult(FileValidationStatus.VALID)
                )
                self.assertTrue(result.is_valid)

    def test_missing_file(self):
        result = validate_json_file(self.path)
        self.assertEqual(result.status, FileValidationStatus.READ_ERROR)
        self.assertFalse(result.is_valid)
        self.assertTrue(result.error.message)
        self.assertEqual(result.error, ValidationError(result.error.message))
        self.assertIsNone(result.byte_position)

    def test_directory(self):
        self.assertEqual(
            validate_json_file(self.path.parent).status, FileValidationStatus.READ_ERROR
        )

    def test_path_with_nul_byte(self):
        result = validate_json_file(str(self.path) + "\x00")
        self.assertEqual(result.status, FileValidationStatus.READ_ERROR)

    def test_permission_denied(self):
        with patch(
            "json_validator.Path.read_bytes", side_effect=PermissionError("denied")
        ):
            result = validate_json_file(self.path)
        self.assertEqual(
            result,
            FileValidationResult(
                FileValidationStatus.READ_ERROR, ValidationError("denied")
            ),
        )

    def test_invalid_utf8_reports_byte_offset(self):
        prefix = '"é'.encode("utf-8")
        self.path.write_bytes(prefix + b'\xff"')
        result = validate_json_file(self.path)
        self.assertEqual(
            result,
            FileValidationResult(
                FileValidationStatus.ENCODING_ERROR,
                ValidationError("invalid start byte"),
                byte_position=len(prefix),
            ),
        )
        self.assertFalse(result.is_valid)

    def test_syntax_reports_character_coordinates(self):
        text = '[\r\n  "é" true]'
        self.path.write_bytes(text.encode("utf-8"))
        result = validate_json_file(self.path)
        self.assertEqual(
            result,
            FileValidationResult(
                FileValidationStatus.FORMAT_ERROR,
                ValidationError("Expecting ',' delimiter", 2, 7, 9),
            ),
        )
        self.assertFalse(result.is_valid)

    def test_isolated_carriage_return_preserves_text_diagnostic(self):
        text = "[\r 1,\r]"
        self.path.write_bytes(text.encode("utf-8"))

        diagnostic = validate_json(text)
        self.assertEqual(diagnostic, ValidationError("Expecting value", 1, 7, 6))
        self.assertEqual(
            validate_json_file(self.path),
            FileValidationResult(FileValidationStatus.FORMAT_ERROR, diagnostic),
        )

    def test_incomplete_exponent_preserves_text_diagnostic(self):
        for text in ("1e", "1e+", "1e-"):
            with self.subTest(text=text):
                self.path.write_bytes(text.encode("utf-8"))
                diagnostic = validate_json(text)
                self.assertEqual(diagnostic, ValidationError("Extra data", 1, 2, 1))

                result = validate_json_file(self.path)
                self.assertEqual(
                    result,
                    FileValidationResult(FileValidationStatus.FORMAT_ERROR, diagnostic),
                )
                self.assertFalse(result.is_valid)

    def test_utf8_bom_is_a_format_error(self):
        text = "\ufeffnull"
        self.path.write_bytes(text.encode("utf-8"))
        self.assertEqual(
            validate_json_file(self.path),
            FileValidationResult(FileValidationStatus.FORMAT_ERROR, validate_json(text)),
        )

    def test_nonfinite_constant_is_a_format_error(self):
        self.path.write_bytes(b"[NaN]")
        self.assertEqual(
            validate_json_file(self.path),
            FileValidationResult(
                FileValidationStatus.FORMAT_ERROR,
                ValidationError("NaN is not a valid JSON constant", 1, 2, 1),
            ),
        )

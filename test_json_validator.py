import unittest
from unittest.mock import patch

from json_validator import ValidationError, validate_json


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

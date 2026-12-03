import unittest

from json_validator import ValidationError, validate_json


class JsonValidatorAuditTests(unittest.TestCase):
    def assert_error_at(self, text, line, column, position):
        error = validate_json(text)
        self.assertIsInstance(error, ValidationError)
        self.assertEqual(
            (error.line, error.column, error.position), (line, column, position)
        )

    def test_valid_number_forms(self):
        for text in ("-0", "0.0", "-0.50e-003", "0E+0", "10e5"):
            with self.subTest(text=text):
                self.assertIsNone(validate_json(text))

    def test_incomplete_or_non_json_numbers(self):
        for token in ("+1", "01", "-01", ".5", "1.", "1e", "1e-", "１"):
            for text in (token, f"[{token}]"):
                with self.subTest(text=text):
                    self.assertIsInstance(validate_json(text), ValidationError)

    def test_json_whitespace_between_tokens(self):
        for space in (" ", "\t", "\r", "\n", "\r\n"):
            with self.subTest(space=space):
                self.assertIsNone(validate_json(f"[0,{space}1]"))
        for space in ("\v", "\f", "\u00a0", "\u2003"):
            with self.subTest(space=space):
                self.assert_error_at(f"[0,{space}1]", 1, 4, 3)

    def test_string_escapes(self):
        for text in (r'"\u00E9"', r'"\uD83C\uDF50"', r'"\"\\\/\b\f\n\r\t"'):
            with self.subTest(text=text):
                self.assertIsNone(validate_json(text))
        for text in (r'"\q"', r'"\u12G4"', r'"\u123"'):
            with self.subTest(text=text):
                self.assertIsInstance(validate_json(text), ValidationError)

    def test_missing_keys_and_separators(self):
        cases = (("{1:2}", 1), ('{"a" 2}', 5), ("[1 2]", 3), ('{"a":1,}', 7))
        for text, offset in cases:
            with self.subTest(text=text):
                self.assert_error_at(text, 1, offset + 1, offset)

    def test_extra_document_after_crlf(self):
        self.assert_error_at("[]\r\n{}", 2, 1, 4)

    def test_unicode_character_offset_across_crlf(self):
        self.assert_error_at('["🍐",\r\n ?]', 2, 2, 8)

    def test_constants_after_quoted_names_values_and_escapes(self):
        prefix = r'{"NaN":"fin\\","Infinity":"\"NaN\"","-Infinity":0,' + '\r\n "🍐": '
        for token in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(token=token):
                self.assertIsNone(validate_json(prefix + '"' + token + '"}'))
                self.assert_error_at(prefix + token + "}", 2, 7, len(prefix))

    def test_reports_first_error_when_syntax_and_constants_mix(self):
        self.assert_error_at("[0, , NaN]", 1, 5, 4)
        self.assert_error_at("[NaN, ]", 1, 2, 1)

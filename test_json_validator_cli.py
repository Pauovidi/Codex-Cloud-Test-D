import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class JsonValidatorCliTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "mi documento.json"

    def run_cli(self, *arguments, exit_code):
        completed = subprocess.run(
            [sys.executable, "-m", "json_validator", *arguments],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(completed.stderr, "")
        self.assertEqual(completed.returncode, exit_code, completed.stdout)
        self.assertEqual(len(completed.stdout.splitlines()), 1, completed.stdout)
        return json.loads(completed.stdout)

    def test_valid_utf8_file(self):
        self.path.write_bytes('{"ciudad": "Bogotá"}'.encode("utf-8"))
        self.assertEqual(
            self.run_cli(str(self.path), exit_code=0),
            {"status": "valid", "diagnostic": None},
        )

    def test_invalid_json_reports_character_location(self):
        self.path.write_bytes('[\r\n  "é" true]'.encode("utf-8"))
        self.assertEqual(
            self.run_cli(str(self.path), exit_code=1),
            {
                "status": "format_error",
                "diagnostic": {
                    "message": "Expecting ',' delimiter",
                    "line": 2,
                    "column": 7,
                    "position": 9,
                },
            },
        )

    def test_missing_file_reports_read_error(self):
        payload = self.run_cli(str(self.path), exit_code=2)
        self.assertEqual(payload["status"], "read_error")
        self.assertEqual(set(payload["diagnostic"]), {"message"})
        self.assertIsInstance(payload["diagnostic"]["message"], str)
        self.assertTrue(payload["diagnostic"]["message"])

    def test_invalid_utf8_reports_byte_location(self):
        for data, offset in ((b"\xff", 0), ('"é'.encode("utf-8") + b'\xff"', 3)):
            with self.subTest(offset=offset):
                self.path.write_bytes(data)
                self.assertEqual(
                    self.run_cli(str(self.path), exit_code=2),
                    {
                        "status": "encoding_error",
                        "diagnostic": {
                            "message": "invalid start byte",
                            "byte_position": offset,
                        },
                    },
                )

    def test_incorrect_argument_count_reports_usage_error(self):
        for arguments in ((), (str(self.path), "extra.json")):
            with self.subTest(arguments=arguments):
                self.assertEqual(
                    self.run_cli(*arguments, exit_code=2),
                    {
                        "status": "usage_error",
                        "diagnostic": {"message": "Usage: python -m json_validator <file>"},
                    },
                )

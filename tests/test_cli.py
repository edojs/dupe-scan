import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import dedupe


class CliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.root / 'a.txt').write_bytes(b'same content\n')
        (self.root / 'b.txt').write_bytes(b'same content\n')

    def run_cli(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = dedupe.main(argv)
        return code, buffer.getvalue()

    def test_text_output_lists_both_paths(self):
        code, output = self.run_cli([str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn('a.txt', output)
        self.assertIn('b.txt', output)

    def test_json_output_parses(self):
        code, output = self.run_cli([str(self.root), '--json'])
        self.assertEqual(code, 0)
        report = json.loads(output)
        self.assertEqual(report['group_count'], 1)
        self.assertEqual(report['reclaimable_bytes'], len(b'same content\n'))

    def test_missing_directory_exits_two(self):
        code, _ = self.run_cli([str(self.root / 'missing')])
        self.assertEqual(code, 2)

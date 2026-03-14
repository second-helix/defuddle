import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from defuddle import Defuddle


REPO_ROOT = Path(__file__).resolve().parent


class DefuddleTests(unittest.TestCase):
    def test_clean_line_keeps_last_carriage_return_segment(self):
        cleaner = Defuddle()

        self.assertEqual(cleaner.clean_line('abc\rdef'), 'def')
        self.assertEqual(cleaner.clean_line('start\rmid\rend'), 'end')
        self.assertEqual(cleaner.clean_line('abc\r'), 'abc')

    def test_clean_line_removes_tilde_terminated_csi_sequences(self):
        cleaner = Defuddle()

        self.assertEqual(cleaner.clean_line('\x1b[200~paste\x1b[201~'), 'paste')

    def test_clean_file_uses_non_utf8_fallback_without_replacement(self):
        cleaner = Defuddle()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            input_path = tmp_path / 'sample.log'
            output_path = tmp_path / 'sample.log.clean'

            input_path.write_bytes('café'.encode('cp1252'))

            lines = cleaner.clean_file(input_path, output_path)

            self.assertEqual(lines, 1)
            self.assertEqual(output_path.read_text(encoding='utf-8'), 'café\n')

    def test_cli_returns_nonzero_when_batch_has_failures(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            (tmp_path / 'ok.log').write_text('hello\n', encoding='utf-8')
            (tmp_path / 'bad.log').mkdir()

            result = subprocess.run(
                [sys.executable, 'defuddle.py', '-d', str(tmp_path), '-p', '*.log'],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn('OK ok.log: 1 lines', result.stdout)
            self.assertIn('ERROR bad.log: failed', result.stdout)


if __name__ == '__main__':
    unittest.main()

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.clang_index import probe_value_copies
from occtwrap.model import Record


class CopyBodyVerification(unittest.TestCase):
    def test_failed_body_is_isolated_and_requires_a_successful_header_control(self):
        records = {name: Record(name, name, name + '.hxx', 'Foundation').json() for name in ('Good', 'Bad')}
        def compiler(command, **kwargs):
            source = Path(command[-1]).read_text()
            return subprocess.CompletedProcess(command, int('new ::Bad(source)' in source))
        with tempfile.TemporaryDirectory() as directory, patch('occtwrap.clang_index.subprocess.run', side_effect=compiler):
            report = probe_value_copies(records, 'clang', [], Path(directory))
        self.assertTrue(records['Good']['copyable'])
        self.assertFalse(records['Bad']['copyable'])
        self.assertEqual(['Bad'], [row['type'] for row in report['rejected']])
        self.assertTrue(any(row['kind'] == 'headers_only_control' and row['exit_code'] == 0 for row in report['attempts']))

    def test_broken_header_or_environment_is_not_reclassified_as_noncopyability(self):
        record = Record('Broken', 'Broken', 'Missing.hxx', 'Foundation').json()
        with tempfile.TemporaryDirectory() as directory, patch('occtwrap.clang_index.subprocess.run', return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaisesRegex(RuntimeError, 'header/environment control failed'):
                probe_value_copies({'Broken': record}, 'clang', [], Path(directory))
        self.assertTrue(record['copyable'])

    def test_header_failure_still_checks_independent_types_and_fails_the_stage(self):
        records = {name: Record(name, name, name + '.hxx', 'Foundation').json() for name in ('Broken', 'Good')}
        def compiler(command, **kwargs):
            return subprocess.CompletedProcess(command, int('Broken.hxx' in Path(command[-1]).read_text()))
        with tempfile.TemporaryDirectory() as directory, patch('occtwrap.clang_index.subprocess.run', side_effect=compiler):
            with self.assertRaisesRegex(RuntimeError, 'header/environment control failed'):
                probe_value_copies(records, 'clang', [], Path(directory))
            from occtwrap.model import read_json
            report = read_json(Path(directory) / 'copy-traits.json')
        self.assertEqual('failed', report['status'])
        self.assertEqual(['Good'], report['verified'])
        self.assertEqual([], report['rejected'])
        self.assertEqual(['Broken'], [row['type'] for row in report['header_failures']])
        self.assertTrue(records['Broken']['copyable'])


if __name__ == '__main__':
    unittest.main()

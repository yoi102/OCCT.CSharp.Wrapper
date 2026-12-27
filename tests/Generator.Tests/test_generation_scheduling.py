from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.__main__ import generate
from occtwrap.model import read_json


class GenerationScheduling(unittest.TestCase):
    def test_wrong_publication_path_is_rejected_before_any_generation_work(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            with patch('occtwrap.__main__.subprocess.run') as process:
                with self.assertRaisesRegex(ValueError, 'generated/production'):
                    generate(workspace, workspace/'output', {}, {}, {'modules': []},
                             SimpleNamespace(swig_jobs=1, publish='artifacts/wrong-output'))
                process.assert_not_called()
            self.assertEqual([], list(workspace.iterdir()))

    def test_parallel_failure_waits_for_both_receipts_and_preserves_active_output(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            output = workspace / 'artifacts/bindings'
            output.mkdir(parents=True)
            active = workspace / 'generated/production'
            active.mkdir(parents=True)
            (active / 'existing.txt').write_text('retained', encoding='utf-8')
            barrier = threading.Barrier(2)
            paths = []
            lock = threading.Lock()

            def invoke(command, **kwargs):
                cs = Path(command[command.index('-outdir') + 1])
                cpp = Path(command[command.index('-o') + 1])
                self.assertTrue(cs.is_dir())
                self.assertTrue(cpp.parent.is_dir())
                with lock:
                    paths.append((cs, cpp))
                barrier.wait(timeout=5)
                return SimpleNamespace(returncode=1 if cs.name == 'Foundation' else 0)

            arguments = SimpleNamespace(swig='swig.exe', swig_lib='lib', swig_jobs=2)
            plan = {'modules': [{'name': name, 'bridge': name, 'interface': name+'.i'}
                                for name in ('Foundation', 'Geometry')], 'members': []}
            with patch('occtwrap.__main__.subprocess.run', side_effect=invoke):
                with self.assertRaisesRegex(RuntimeError, 'Foundation'):
                    generate(workspace, output, {'namespace': 'OCCT'}, {}, plan, arguments)
            self.assertEqual(2, len(paths))
            self.assertNotEqual(paths[0][0], paths[1][0])
            self.assertNotEqual(paths[0][1], paths[1][1])
            failure = read_json(output / 'generation-failure.json')
            self.assertEqual([1, 0], [r['exit_code'] for r in failure['commands']])
            self.assertEqual(['Foundation'], failure['failed_modules'])
            self.assertFalse(failure['active_output_replaced'])
            self.assertEqual('retained', (active / 'existing.txt').read_text(encoding='utf-8'))
            self.assertFalse((output / 'generation.json').exists())
            self.assertEqual(0, barrier.n_waiting)

    def test_invalid_process_count_or_duplicate_module_cannot_start_a_process(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            for workers, modules in [(0, []), (3, []), (2, [{'name': 'Same'}, {'name': 'Same'}])]:
                arguments = SimpleNamespace(swig_jobs=workers)
                with patch('occtwrap.__main__.subprocess.run') as process:
                    with self.assertRaises(ValueError):
                        generate(workspace, workspace / 'output', {}, {}, {'modules': modules}, arguments)
                    process.assert_not_called()


if __name__ == '__main__':
    unittest.main()

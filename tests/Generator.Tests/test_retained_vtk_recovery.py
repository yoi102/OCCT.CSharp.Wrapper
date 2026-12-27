"""Retained VTK evidence checks, independent of the source-recovery cases."""
from pathlib import Path
import runpy
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.model import read_json, sha256, write_json
from occtwrap.provenance import inventory


RECOVER = runpy.run_path(str(ROOT / 'tools/Rebuild-LocalDependencies.py'))['recover_vtk']


class RetainedDependencyRecovery(unittest.TestCase):
    def fixture(self, root):
        output, installed = root / 'recovery', root / 'retained-vtk'
        output.mkdir()
        installed.mkdir()
        (installed / 'vtk.dll').write_bytes(b'frozen native image')
        write_json(output / 'toolchain.lock.json', {})
        archive, log, command, inputs = (root / name for name in ('source.tar.gz', 'build.log', 'build.command.json', 'inputs.json'))
        archive.write_bytes(b'frozen source archive')
        log.write_text('successful original build', encoding='utf-8')
        write_json(command, {'exit_code': 0, 'log': str(log)})
        write_json(inputs, {'source': 'frozen source input'})
        dependency = {'id': 'vtk', 'install_root': str(installed), 'inventory': inventory(installed),
                      'source': {'archive': str(archive), 'sha256': sha256(archive)},
                      'build': {'status': 'built_installed', 'tool_lock_sha256': sha256(output / 'toolchain.lock.json'),
                                'commands': [{'path': str(command), 'sha256': sha256(command)}],
                                'input_records': [{'path': str(inputs), 'sha256': sha256(inputs)}]}}
        return output, installed, dependency

    def test_current_frozen_install_is_retained_without_recopying_or_claiming_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            output, installed, dependency = self.fixture(Path(directory))
            RECOVER(dependency, output)
            self.assertEqual(str(installed), dependency['install_root'])
            self.assertFalse((output / 'install/vtk').exists())
            receipt = read_json(output / 'logs/vtk/recovery.json')
            self.assertTrue(receipt['retained_without_copy'])
            self.assertEqual('identical_tool_lock', receipt['native_tool_qualification']['status'])
            self.assertIn('no rebuild claimed', receipt['scope'])

    def test_changed_image_cannot_be_recovered_with_old_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            output, installed, dependency = self.fixture(Path(directory))
            (installed / 'vtk.dll').write_bytes(b'changed native image')
            with self.assertRaisesRegex(ValueError, 'installation differs'):
                RECOVER(dependency, output)
            self.assertFalse((output / 'logs/vtk/recovery.json').exists())

    def test_missing_build_log_or_changed_source_receipt_cannot_be_recovered(self):
        for missing in ('build.log', 'inputs.json'):
            with self.subTest(missing=missing), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                output, _, dependency = self.fixture(root)
                (root / missing).unlink()
                with self.assertRaises((ValueError, FileNotFoundError)):
                    RECOVER(dependency, output)
                self.assertFalse((output / 'logs/vtk/recovery.json').exists())

    def test_changed_archive_or_unqualified_native_tool_cannot_be_reused(self):
        for changed in ('archive', 'tool'):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                output, _, dependency = self.fixture(root)
                if changed == 'archive':
                    (root / 'source.tar.gz').write_bytes(b'changed archive')
                else:
                    dependency['build']['tool_lock_sha256'] = '0' * 64
                with self.assertRaises(ValueError):
                    RECOVER(dependency, output)
                self.assertFalse((output / 'logs/vtk/recovery.json').exists())

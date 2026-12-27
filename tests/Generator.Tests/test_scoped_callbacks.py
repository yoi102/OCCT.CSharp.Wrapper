"""Protect source admission and staged payload identity, not callback runtime claims."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))

from occtwrap import scoped_callbacks as callbacks
from occtwrap.model import sha256
from occtwrap.projects import emit_native_plan


class ScopedCallbackAdmissionTests(unittest.TestCase):
    def fixture(self, root):
        originals, records, headers = [], [], []
        for _, native, _, _ in callbacks.FAMILY:
            record = dict(qualified_name=native, module='Modeling', bases=[], storage_bases=[],
                          storage_complete=True, storage_fields=[], methods=[])
            path = root / (native + '.hxx')
            path.write_text('// source', encoding='utf-8')
            originals.append(dict(type=native, snapshot=callbacks.snapshot(record),
                                  sources=[dict(file=path.name, sha256=sha256(path))]))
            records.append(record)
            headers.append(dict(include=path.name, path=str(path), package='ShapeUpgrade'))
        (root / 'FILES.cmake').write_text('set(OCCT_ShapeUpgrade_FILES\n' + '\n'.join(r['include'] for r in headers) + '\n)', encoding='utf-8')
        return dict(originals=originals, family=[dict(zip(('category', 'type', 'geometry', 'kind'), row)) for row in callbacks.FAMILY]), dict(records=records), dict(headers=headers)

    def test_rejects_changed_virtual_or_protected_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, index, discovery = self.fixture(Path(directory))
            with patch.object(callbacks, 'read_json', return_value=manifest):
                self.assertEqual(len(callbacks.qualify(index, discovery, dict(scoped_virtual_callbacks=True))), 3)
                index['records'][0]['storage_fields'] = [dict(name='myNewField', canonical_type='int')]
                with self.assertRaisesRegex(ValueError, 'layout/inheritance/virtual'):
                    callbacks.qualify(index, discovery, dict(scoped_virtual_callbacks=True))

    def test_rejects_changed_source_even_with_same_declarations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, index, discovery = self.fixture(root)
            (root / 'ShapeUpgrade_SplitCurve2d.hxx').write_text('// modified implementation', encoding='utf-8')
            with patch.object(callbacks, 'read_json', return_value=manifest), self.assertRaisesRegex(ValueError, 'lifecycle source changed'):
                callbacks.qualify(index, discovery, dict(scoped_virtual_callbacks=True))

    def test_rejects_source_outside_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest, index, discovery = self.fixture(root)
            # The package list exists but no longer names the qualified sources.
            (root / 'FILES.cmake').write_text('set(OCCT_ShapeUpgrade_FILES ShapeUpgrade_Other.hxx)', encoding='utf-8')
            with patch.object(callbacks, 'read_json', return_value=manifest), self.assertRaisesRegex(ValueError, 'lifecycle source changed'):
                callbacks.qualify(index, discovery, dict(scoped_virtual_callbacks=True))

    def test_rejects_dispatch_identity_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest, index, discovery = self.fixture(Path(directory))
            manifest['family'][0]['kind'] = 99
            with patch.object(callbacks, 'read_json', return_value=manifest), self.assertRaisesRegex(ValueError, 'dispatch identities'):
                callbacks.qualify(index, discovery, dict(scoped_virtual_callbacks=True))

    def test_staging_rejects_changed_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'input.hxx'
            source.write_text('// qualified', encoding='utf-8')
            support = dict(filename='support.hxx', path=str(source), sha256=sha256(source))
            source.write_text('// tampered', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'support input changed'):
                emit_native_plan(root / 'generated/modules.cmake', dict(modules=[], scoped_callback_support=dict(native_headers=[support])), dict(headers=[]))


if __name__ == '__main__':
    unittest.main()

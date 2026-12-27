from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.projects import emit_support_headers
from occtwrap.model import read_json, sha256


class SupportHeaders(unittest.TestCase):
    def test_only_manifest_implementation_headers_are_copied_with_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'source'
            source.mkdir()
            (source / 'FILES.cmake').write_text('set(OCCT_Package_FILES Public.hxx Helper.pxx)')
            (source / 'Helper.pxx').write_bytes(b'// unchanged native source\r\n')
            (source / 'Unlisted.pxx').write_text('not an input')
            discovery = {'headers': [dict(path=str(source / 'Public.hxx'), toolkit='Toolkit', package='Package')]}
            output = root / 'output'
            emit_support_headers(output, discovery)
            self.assertEqual((source / 'Helper.pxx').read_bytes(), (output / 'Helper.pxx').read_bytes())
            self.assertFalse((output / 'Unlisted.pxx').exists())
            self.assertEqual([dict(path='Helper.pxx', source='Toolkit/Package/Helper.pxx', sha256=sha256(source / 'Helper.pxx'))],
                             read_json(output / 'source-inputs.json')['files'])
            (source / 'Helper.pxx').unlink()
            with self.assertRaises(FileNotFoundError):
                emit_support_headers(root / 'missing', discovery)

    def test_duplicate_native_include_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            headers = []
            for package in ('First', 'Second'):
                source = root / package
                source.mkdir()
                (source / 'FILES.cmake').write_text(f'set(OCCT_{package}_FILES Helper.pxx)')
                (source / 'Helper.pxx').write_text('same bytes still have ambiguous ownership')
                headers.append(dict(path=str(source / 'Public.hxx'), toolkit='Toolkit', package=package))
            with self.assertRaisesRegex(ValueError, 'Ambiguous implementation header'):
                emit_support_headers(root / 'output', {'headers': headers})

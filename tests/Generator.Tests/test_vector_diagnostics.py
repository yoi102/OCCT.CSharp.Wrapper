from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import sha256
from occtwrap.vector_diagnostics import reviewed


class VectorDiagnostics(unittest.TestCase):
    def fixture(self, root):
        source, install = root/'source', root/'install'
        source.mkdir(); (install/'include/opencascade').mkdir(parents=True)
        header = source/'NCollection_Vec3.hxx'; header.write_text('frozen native header')
        installed = install/'include/opencascade'/header.name; installed.write_bytes(header.read_bytes())
        message = "'/': unsafe use of type 'bool' in operation"
        rules = {'win-x64': [{'header': header.name, 'header_sha256': sha256(header), 'rules': [
            {'line': 361, 'code': 'C4804', 'message': message, 'selected_elements': ['bool']}]}]}
        config = {'rid': 'win-x64', 'concrete_template_types': ['NCollection_Vec3<bool>']}
        return source, install, header, installed, message, rules, config

    def test_exact_original_or_installed_header_diagnostic_is_reviewed(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, install, header, installed, message, rules, config = self.fixture(Path(tmp))
            with patch('occtwrap.vector_diagnostics.read_json', return_value=rules):
                for path in (header, installed):
                    self.assertTrue(reviewed(str(path)+'(361)', 'C4804', message, config, source, install))

    def test_changed_message_line_code_or_path_stays_unreviewed(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, install, header, installed, message, rules, config = self.fixture(Path(tmp))
            with patch('occtwrap.vector_diagnostics.read_json', return_value=rules):
                for location, code, text in ((str(header)+'(362)', 'C4804', message),
                    (str(header)+'(361)', 'C4146', message), (str(header)+'(361)', 'C4804', 'different warning'),
                    (str(source/'Other.hxx')+'(361)', 'C4804', message), ('unparsed location', 'C4804', message)):
                    with self.subTest(location=location, code=code, text=text):
                        self.assertFalse(reviewed(location, code, text, config, source, install))

    def test_either_header_hash_drift_is_rejected(self):
        for which in ('source', 'install'):
            with self.subTest(which=which), tempfile.TemporaryDirectory() as tmp:
                source, install, header, installed, message, rules, config = self.fixture(Path(tmp))
                (header if which == 'source' else installed).write_text('changed source')
                with patch('occtwrap.vector_diagnostics.read_json', return_value=rules), self.assertRaises(ValueError):
                    reviewed(str(header)+'(361)', 'C4804', message, config, source, install)

    def test_signed_or_different_dimension_selection_does_not_approve_bool_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, install, header, installed, message, rules, config = self.fixture(Path(tmp))
            with patch('occtwrap.vector_diagnostics.read_json', return_value=rules):
                for selection in ([], ['NCollection_Vec3<int>'], ['NCollection_Vec4<bool>']):
                    self.assertFalse(reviewed(str(header)+'(361)', 'C4804', message,
                                             {**config, 'concrete_template_types': selection}, source, install))


if __name__ == '__main__': unittest.main()

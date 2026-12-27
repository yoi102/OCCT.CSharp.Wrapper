from pathlib import Path
from unittest.mock import patch
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap import exception_diagnostics as diagnostics


class ExceptionDiagnostics(unittest.TestCase):
    def test_review_preserves_exact_deprecated_api_and_source_identity(self):
        discovery = {'headers': [{'include': diagnostics.HEADER, 'path': '/fixture/header', 'sha256': diagnostics.HEADER_SHA256}]}
        with patch.object(diagnostics, 'sha256', return_value=diagnostics.HEADER_SHA256):
            rows = diagnostics.review('wrapper.cxx:1:2: warning: '+diagnostics.MESSAGE+'\n', discovery)
        self.assertEqual(1, rows[0]['count'])
        self.assertEqual('keep_API_and_original_diagnostics_no_suppression', rows[0]['policy'])

    def test_other_warning_and_changed_header_remain_failures(self):
        discovery = {'headers': [{'include': diagnostics.HEADER, 'path': '/fixture/header', 'sha256': diagnostics.HEADER_SHA256}]}
        for message, hash_value in [('different diagnostic', diagnostics.HEADER_SHA256), (diagnostics.MESSAGE, 'changed')]:
            with patch.object(diagnostics, 'sha256', return_value=hash_value), self.assertRaises(ValueError):
                diagnostics.review('file:1:1: warning: '+message, discovery)
        self.assertEqual([], diagnostics.review('', {'headers': []}))

    def test_deprecated_getter_needs_exact_source_hash_and_original_declaration_note(self):
        discovery = {'headers': [{'include': 'Standard_Failure.hxx', 'path': '/fixture/Standard_Failure.hxx',
                                  'sha256': diagnostics.FAILURE_HEADER_SHA256}]}
        warning = 'wrapper.cxx:1:2: warning: '+diagnostics.GET_MESSAGE+'\n'
        note = "/fixture/Standard_Failure.hxx:59:3: note: 'GetMessageString' has been explicitly marked deprecated here\n"
        with patch.object(diagnostics, 'sha256', return_value=diagnostics.FAILURE_HEADER_SHA256):
            self.assertEqual(1, diagnostics.review(warning+note, discovery)[0]['count'])
            for log in (warning, warning+note.replace(':59:', ':60:')):
                with self.assertRaises(ValueError): diagnostics.review(log, discovery)

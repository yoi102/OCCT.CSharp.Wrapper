"""Windows report readers must not turn a transient share lock into lost data."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import read_json,write_json


@unittest.skipUnless(os.name=='nt','Windows share/delete semantics')
class JsonReportPublication(unittest.TestCase):
    def test_transient_share_violation_retries_without_exposing_a_partial_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'report.json';write_json(path,{'version':'old'})
            original=os.replace;attempts=[]
            error=PermissionError('simulated Windows share lock');error.winerror=32
            def replace(source,target):
                self.assertEqual({'version':'old'},read_json(path))
                attempts.append(source)
                if len(attempts)<3:raise error
                original(source,target)
            with patch('occtwrap.model.os.replace',side_effect=replace),patch('occtwrap.model.time.sleep') as pause:
                write_json(path,{'version':'new','items':list(range(128))})
            self.assertEqual(3,len(attempts));self.assertEqual(2,pause.call_count)
            self.assertEqual('new',read_json(path)['version'])
            self.assertEqual([path],list(Path(directory).iterdir()))

    def test_persistent_access_denied_remains_an_error_and_preserves_the_old_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'report.json';write_json(path,{'version':'old'})
            error=PermissionError('persistent Windows access denial');error.winerror=5
            with patch('occtwrap.model.os.replace',side_effect=error) as replace,patch('occtwrap.model.time.sleep'):
                with self.assertRaises(PermissionError):write_json(path,{'version':'new'})
            self.assertEqual(7,replace.call_count)
            self.assertEqual({'version':'old'},read_json(path))
            self.assertEqual([path],list(Path(directory).iterdir()))


if __name__=='__main__':unittest.main()

"""Reject silent tool changes while retaining qualified native-only provenance."""
from pathlib import Path
import copy
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.provenance import fingerprint, verify_tools
from occtwrap.toolchain_migration import verify_native_input_lock


class NativeInputToolMigration(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        identity = {'rid': 'win-x64', 'abi': {'crt': 'MD'}, 'environment': {'INCLUDE': ['sdk']},
                    'tools': {'python': {'sha256': 'old-python'}, 'cxx': {'sha256': 'same-compiler'},
                              'sdk_roots': {'python': {'fingerprint': 'old-sdk'}, 'msvc': {'fingerprint': 'same-msvc'}}}}
        self.previous = {'status': 'frozen', 'identity': identity, 'fingerprint': fingerprint(identity),
                         'source_inventory': {'fingerprint': 'same-source'}}
        self.current = copy.deepcopy(self.previous)
        self.current['identity']['tools']['python']['sha256'] = 'new-python'
        self.current['identity']['tools']['sdk_roots']['python']['fingerprint'] = 'new-sdk'
        self.current['native_input_migrations'] = ['migration.json']
        self.original_path = self.root/'previous.json'
        self.current_path = self.root/'current.json'
        write_json(self.original_path, self.previous)
        self.commands = []
        for stage in ('generator-tests', 'swig', 'native-build', 'managed-build', 'runtime', 'metadata'):
            log = self.root/(stage+'.log'); log.write_text('synthetic unit test evidence')
            self.commands.append({'log': str(log), 'exit_code': 0})
        self.fixture = {'status': 'passed', 'commands': self.commands,
                        'runtime_counts': {'fixture': {'complete_members': 1, 'complete_variants': 1}}}
        self.fixture_path = self.root/'fixture.json'
        self.qualification_path = self.root/'qualification.json'
        self.refresh()

    def refresh(self):
        self.current['fingerprint'] = fingerprint(self.current['identity'])
        write_json(self.current_path, self.current)
        write_json(self.fixture_path, self.fixture)
        qualification = {'status': 'passed', 'scope': 'python_runtime_migration', 'python_sha256': 'new-python',
                         'fixture': {'path': str(self.fixture_path), 'sha256': sha256(self.fixture_path)},
                         'logs': [{'path': row['log'], 'sha256': sha256(Path(row['log']))} for row in self.commands]}
        write_json(self.qualification_path, qualification)
        self.receipt = {'schema_version': 1, 'kind': 'python_runtime_replacement', 'status': 'qualified_for_native_input_reuse',
                        'previous_lock': 'previous.json', 'previous_lock_sha256': sha256(self.original_path),
                        'current_lock_sha256': sha256(self.current_path),
                        'previous_fingerprint': self.previous['fingerprint'], 'current_fingerprint': self.current['fingerprint'],
                        'qualification': {'path': str(self.qualification_path), 'sha256': sha256(self.qualification_path)}}
        write_json(self.root/'migration.json', self.receipt)

    def check(self):
        return verify_native_input_lock(self.root, self.current_path, sha256(self.original_path))

    def test_identical_lock_needs_no_migration(self):
        self.assertEqual('identical_tool_lock', verify_native_input_lock(self.root, self.original_path, sha256(self.original_path))['status'])

    def evidence_refresh(self):
        self.previous = copy.deepcopy(self.current)
        self.previous.pop('native_input_migrations',None)
        write_json(self.original_path,self.previous)
        self.current = copy.deepcopy(self.previous)
        self.current['native_input_migrations'] = ['migration.json']
        self.current['freeze_note'] = 'New retained execution, same complete frozen identities.'
        self.refresh()
        self.receipt['kind'] = 'qualification_evidence_refresh'
        write_json(self.root/'migration.json',self.receipt)

    def test_unchanged_identity_evidence_refresh_still_requires_actual_bound_qualification(self):
        self.evidence_refresh()
        result = self.check()
        self.assertEqual('explicit_evidence_refresh_verified_for_native_inputs',result['status'])
        self.assertEqual('not_reusable',result['wrapper_outputs'])
        Path(self.commands[0]['log']).write_text('changed')
        with self.assertRaisesRegex(ValueError,'command log'): self.check()

    def test_evidence_refresh_cannot_change_python_native_inputs_or_other_frozen_metadata(self):
        for category in ('python','compiler','source','frozen_metadata'):
            with self.subTest(category=category):
                self.setUp()
                self.evidence_refresh()
                if category == 'python': self.current['identity']['tools']['python']['sha256'] = 'different'
                elif category == 'compiler': self.current['identity']['tools']['cxx']['sha256'] = 'different'
                elif category == 'source': self.current['source_inventory']['fingerprint'] = 'different'
                else: self.current['frozen_at'] = 'different'
                self.refresh()
                self.receipt['kind'] = 'qualification_evidence_refresh'
                write_json(self.root/'migration.json',self.receipt)
                with self.assertRaisesRegex(ValueError,'identical full tool identities|only evidence metadata'):
                    self.check()

    def test_explicit_qualified_python_transition_never_reuses_wrapper_outputs(self):
        result = self.check()
        self.assertEqual('explicit_python_migration_verified_for_native_inputs', result['status'])
        self.assertEqual('not_reusable', result['wrapper_outputs'])
        self.assertEqual('required', result['current_reader_and_traits'])

    def test_compiler_sdk_environment_and_source_changes_are_rejected_even_with_a_rebound_receipt(self):
        unchanged = copy.deepcopy(self.current)
        for category in ('compiler', 'sdk', 'environment', 'source', 'abi'):
            with self.subTest(category=category):
                self.current = copy.deepcopy(unchanged)
                if category == 'compiler': self.current['identity']['tools']['cxx']['sha256'] = 'changed'
                elif category == 'sdk': self.current['identity']['tools']['sdk_roots']['msvc']['fingerprint'] = 'changed'
                elif category == 'environment': self.current['identity']['environment']['INCLUDE'] = ['different']
                elif category == 'source': self.current['source_inventory']['fingerprint'] = 'different'
                else: self.current['identity']['abi']['crt'] = 'MT'
                self.refresh()
                with self.assertRaisesRegex(ValueError, 'beyond Python'): self.check()

    def test_old_lock_current_lock_and_qualification_hashes_cannot_be_silently_changed(self):
        self.original_path.write_text(self.original_path.read_text()+' ')
        with self.assertRaisesRegex(ValueError, 'without an explicit'): self.check()
        write_json(self.original_path, self.previous); self.refresh()
        self.current_path.write_text(self.current_path.read_text()+' ')
        with self.assertRaisesRegex(ValueError, 'receipt'): self.check()
        self.refresh(); self.qualification_path.write_text(self.qualification_path.read_text()+' ')
        with self.assertRaisesRegex(ValueError, 'qualification evidence changed'): self.check()

    def test_failed_missing_native_and_empty_runtime_qualifications_are_rejected(self):
        for category in ('failed', 'missing_native', 'empty_runtime'):
            with self.subTest(category=category):
                self.fixture = {'status': 'passed', 'commands': self.commands[:],
                                'runtime_counts': {'fixture': {'complete_members': 1, 'complete_variants': 1}}}
                if category == 'failed': self.fixture['status'] = 'failed'
                elif category == 'missing_native': self.fixture['commands'] = [row for row in self.commands if Path(row['log']).stem != 'native-build']
                else: self.fixture['runtime_counts'] = {}
                self.refresh()
                with self.assertRaisesRegex(ValueError, 'requires real SWIG'): self.check()

    def test_log_tampering_and_unlisted_migrations_are_rejected(self):
        Path(self.commands[0]['log']).write_text('changed')
        with self.assertRaisesRegex(ValueError, 'command log'): self.check()
        self.refresh(); self.current.pop('native_input_migrations'); self.refresh()
        with self.assertRaisesRegex(ValueError, 'without an explicit'): self.check()

    def test_production_tool_verification_still_requires_the_complete_current_python_identity(self):
        self.check()  # A qualified native input transition exists.
        observed = {'identity': self.previous['identity'], 'fingerprint': self.previous['fingerprint']}
        with patch('occtwrap.provenance.capture_tools', return_value=observed):
            with self.assertRaisesRegex(ValueError, 'Toolchain differs'):
                verify_tools({}, self.current, self.root)


if __name__ == '__main__': unittest.main()

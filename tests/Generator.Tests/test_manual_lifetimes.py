from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap import manual_lifetimes as ml
from occtwrap.model import Record, Method
from occtwrap.policy import Policy
from occtwrap.member_evidence import variants
from occtwrap.emit import _handle


class ManualLifetimes(unittest.TestCase):
    def fixture(self, root):
        record = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation')
        for name, (signature, symbol, result, const) in ml.RULES.items():
            record.methods.append(Method(name, 'CXXMethodDecl', result, [], signature, const=const,
                native_symbol=symbol, definition_available=True, linkage='visible_definition', virtual_method=name == 'Delete'))
        derived = Record('Derived', 'Derived', 'Derived.hxx', 'Geometry', bases=['Standard_Transient'])
        config = {'manual_transient_lifetime': True, 'manual_handle_header_sha256': 'HANDLE', 'rid': 'win-x64',
                  'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}
        discovery = {'headers': [{'include': 'Standard_Transient.hxx', 'path': str(root/'Standard_Transient.hxx'), 'sha256': ml.ROOT_HEADER},
                                 {'include': 'Standard_Handle.hxx', 'path': str(root/'Standard_Handle.hxx'), 'sha256': 'HANDLE'}]}
        return record, derived, config, discovery

    def hash(self, path):
        return 'HANDLE' if path.name == 'Standard_Handle.hxx' else ml.ROOT_HEADER

    def test_original_three_slots_use_traced_operations_on_an_exclusive_lifetime(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(ml, 'sha256', side_effect=self.hash):
            root, derived, config, discovery = self.fixture(Path(directory))
            policy = Policy(config, [root, derived], [])
            before = deepcopy(root.json())
            contracts = ml.qualify(policy, discovery, config)
            self.assertEqual(2, len(contracts))
            support = []
            code = '\n'.join(ml.emit(contracts[1], support))
            self.assertEqual(3, len(variants({'members': support})))
            self.assertEqual({'Derived'}, {m['receiver'] for m in support})
            self.assertTrue(all(m['signature'].startswith('Standard_Transient::') for m in support))
            self.assertIn('lifetime.Increment<Derived>()', code)
            self.assertIn('return lifetime.Decrement<Derived>()', code)
            self.assertIn('lifetime.Delete<Derived>()', code)
            self.assertNotIn('IntPtr', code)
            self.assertNotIn('delete $self', code)
            policy.manual_lifetime_types = {'Derived'}
            handle = '\n'.join(_handle(derived, [], policy, [], 'OCCTBinding::DefaultOwnerPolicy'))
            self.assertIn('TakeExact<Derived>', handle)
            self.assertEqual(before, root.json())

    def test_custom_delete_hidden_counter_and_explicit_exclusions_do_not_enter_default_family(self):
        for mutation in ('override', 'hidden', 'excluded'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory, patch.object(ml, 'sha256', side_effect=self.hash):
                root, derived, config, discovery = self.fixture(Path(directory))
                if mutation == 'override':
                    derived.methods = [Method('Delete', 'CXXMethodDecl', 'void', [], 'Derived::Delete() const', const=True)]
                elif mutation == 'hidden': derived.hidden_names = ['IncrementRefCounter']
                else: config['exclude_types'] = ['Derived']
                rows = ml.qualify(Policy(config, [root, derived], []), discovery, config)
                self.assertEqual(['Standard_Transient'], [r['record'].qualified_name for r in rows])

    def test_native_declaration_and_original_Handle_storage_drift_fail_closed(self):
        for mutation in ('header', 'handle', 'result', 'const', 'symbol', 'virtual', 'linkage', 'static'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root, derived, config, discovery = self.fixture(Path(directory))
                method = root.methods[0]
                if mutation == 'header': discovery['headers'][0]['sha256'] = 'changed'
                elif mutation == 'handle': config['manual_handle_header_sha256'] = 'changed'
                elif mutation == 'result': method.result = 'int'
                elif mutation == 'const': method.const = True
                elif mutation == 'symbol': method.native_symbol = '?Other'
                elif mutation == 'virtual': method.virtual_method = True
                elif mutation == 'linkage': method.linkage = 'missing_native_definition'
                elif mutation == 'static': method.static = True
                with patch.object(ml, 'sha256', side_effect=self.hash), self.assertRaises(ValueError):
                    ml.qualify(Policy(config, [root, derived], []), discovery, config)


if __name__ == '__main__': unittest.main()

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap import transient_bridges as tb
from occtwrap.model import Record, Method, Parameter
from occtwrap.policy import Policy
from occtwrap.emit import _handle


class TransientBridges(unittest.TestCase):
    def fixture(self, directory):
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation')
        for signature, rule in tb.RULES.items():
            name = 'This' if not rule['parameters'] else 'operator='
            root.methods.append(Method(name, 'CXXMethodDecl', rule['result'],
                [Parameter('argument0', p) for p in rule['parameters']], signature, const=rule['const'],
                native_symbol=rule['symbol'], definition_available=rule['definition'], linkage=rule['linkage']))
        derived = Record('Derived', 'Derived', 'Derived.hxx', 'Geometry', bases=['Standard_Transient'])
        config = {'exclude_types': [], 'rid': 'win-x64', 'type_policy': {'transient_root': 'Standard_Transient'},
                  'transient_handle_bridges': True}
        discovery = {'headers': [{'include': root.header, 'path': str(directory/root.header), 'sha256': tb.HEADER}]}
        return root, derived, config, discovery

    def test_original_this_and_base_assignment_keep_receiver_and_shared_result(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(tb, 'sha256', side_effect=lambda p: tb.HEADER if p.suffix == '.hxx' else tb.SOURCE):
            root, derived, config, discovery = self.fixture(Path(directory))
            policy = Policy(config, [root, derived], [])
            before = deepcopy(root.json())
            policy.transient_bridges = tb.qualify(policy, discovery, config)
            self.assertEqual(4, len(policy.transient_bridges))
            self.assertEqual(before, root.json())
            bindings = [policy.method(derived, m) for m in policy.visible_methods(derived)]
            self.assertTrue(all(b.reason is None for b in bindings))
            self.assertTrue(all(b.result == tb.HANDLE for b in bindings))
            support = []
            code = '\n'.join(_handle(derived, bindings, policy, support, 'OCCTBinding::DefaultOwnerPolicy'))
            self.assertIn('->Standard_Transient::This()', code)
            self.assertIn('static_cast<Standard_Transient&>(**$self).Standard_Transient::operator=(*argument0)', code)
            self.assertIn('if (argument0.IsNull())', code)
            self.assertIn('opencascade::handle<Standard_Transient>(&original)', code)
            self.assertNotIn('new Standard_Transient', code)
            self.assertEqual({'Derived'}, {r['receiver'] for r in support})

    def test_changed_source_symbol_access_virtual_dispatch_and_argument_shape_are_rejected(self):
        for mutation in ('header', 'source', 'symbol', 'private', 'virtual', 'static', 'result', 'parameters', 'definition'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root, derived, config, discovery = self.fixture(Path(directory))
                method = root.methods[0]
                if mutation == 'symbol': method.native_symbol = '?Different'
                elif mutation == 'private': method.access = 'private'
                elif mutation == 'virtual': method.virtual_method = True
                elif mutation == 'static': method.static = True
                elif mutation == 'result': method.result = 'void*'
                elif mutation == 'parameters': method.parameters.append(Parameter('other', 'int'))
                elif mutation == 'definition': method.definition_available = True
                def hashed(path):
                    return '0'*64 if mutation == ('header' if path.suffix == '.hxx' else 'source') else tb.HEADER if path.suffix == '.hxx' else tb.SOURCE
                with patch.object(tb, 'sha256', side_effect=hashed), self.assertRaises(ValueError):
                    tb.qualify(Policy(config, [root, derived], []), discovery, config)

    def test_hidden_derived_assignment_and_manual_refcount_are_not_admitted_by_name(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(tb, 'sha256', side_effect=lambda p: tb.HEADER if p.suffix == '.hxx' else tb.SOURCE):
            root, derived, config, discovery = self.fixture(Path(directory))
            derived.hidden_names = ['operator=']
            policy = Policy(config, [root, derived], [])
            policy.transient_bridges = tb.qualify(policy, discovery, config)
            self.assertEqual(3, len(policy.transient_bridges))
            for name, result in [('Delete', 'void'), ('IncrementRefCounter', 'void'), ('DecrementRefCounter', 'int')]:
                method = Method(name, 'CXXMethodDecl', result, [], 'Derived::'+name+'()')
                self.assertIsNotNone(policy.method(derived, method).reason)


if __name__ == '__main__': unittest.main()

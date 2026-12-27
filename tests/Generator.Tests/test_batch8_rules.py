"""D179 batch 8: borrowed template-instance references and undestroyable reference results. Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from occtwrap import auto_borrowed_transients as abt
from test_batch6_rules import method, record
from test_batch7_rules import ON, policy


class BorrowedInstances(unittest.TestCase):
    def test_reference_to_a_shared_container_instance_is_borrowed(self):
        shared = record('NCollection_Shared<NCollection_PackedMap<int>>', transient=True)
        shared.bases = ['Standard_Transient']
        call = method('Tool', 'Erase', ['const NCollection_Shared<NCollection_PackedMap<int>> &'])
        tool = record('Tool', methods=[call])
        rules = policy(shared, tool)
        contract = abt.qualify(rules, tool, call)
        self.assertIsInstance(contract, dict)
        self.assertEqual('NCollection_Shared<NCollection_PackedMap<int>>', contract['parameters'][0]['target'])
        self.assertIsNone(rules.method(tool, call).reason)

    def test_plain_reference_helper_is_unchanged(self):
        self.assertIsNone(abt._reference_target('const NCollection_Shared<X> &'))
        self.assertEqual(('NCollection_Shared<X>', True), abt._instance_reference_target('const NCollection_Shared<X> &'))
        self.assertIsNone(abt._instance_reference_target('const NCollection_Shared<X> *&'))


class UndestroyableReferences(unittest.TestCase):
    def test_reference_result_is_a_non_owning_proxy(self):
        interp = record('Interp', methods=[method('Interp', 'Interp', [], kind='CXXConstructorDecl')])
        get = method('Draw', 'GetInterpretor', [], result='Interp &', static=True)
        value = method('Draw', 'Copy', [], result='Interp', static=True)
        draw = record('Draw', methods=[get, value])
        rules = policy(interp, draw, config={**ON, 'process_terminating_destructors': {'Interp': 'calls Tcl_Exit(0)'}})
        binding = rules.method(draw, get)
        self.assertEqual((None, 'Interp &', True), (binding.reason, binding.result, binding.reference_result))
        self.assertIsNotNone(rules.method(draw, value).reason)  # A copy would run the destructor.


class DefectiveMembers(unittest.TestCase):
    def test_reviewed_defect_is_not_callable(self):
        from occtwrap.surface import exclusion_class
        call = method('Factory', 'Factory', [], kind='CXXConstructorDecl')
        factory = record('Factory', methods=[call])
        rules = policy(factory, config={**ON, 'defective_members': {'Factory::Factory()': 'deletes itself'}})
        reason = rules.method(factory, call).reason
        self.assertEqual('OCCT 8.0.1 defect: deletes itself', reason)
        self.assertEqual('cpp_noncallable', exclusion_class([{'reason': reason}]))
        self.assertIsNone(policy(factory).method(factory, call).reason)

    def test_defective_default_constructor_has_no_fallback_create(self):
        from occtwrap.emit import _handle
        call = method('Factory', 'Factory', [], kind='CXXConstructorDecl')
        factory = record('Factory', methods=[call])
        factory.bases = ['Standard_Transient']
        factory.transient = True
        rules = policy(factory, config={**ON, 'defective_members': {'Factory::Factory()': 'deletes itself'}})
        self.assertFalse(factory.default_constructible)
        self.assertNotIn('Create()', '\n'.join(_handle(factory, [], rules, [], 'Policy')))

    def test_destructor_alias_is_left_to_dispose(self):
        from occtwrap.surface import exclusion_class
        destroy = method('Data', 'Destroy', [])
        data = record('Data', methods=[destroy, method('Data', 'Size', [], result='int')])
        rules = policy(data, config={**ON, 'destructor_aliases': {'Data::Destroy()': 'Data.hxx'}})
        reason = rules.method(data, destroy).reason
        self.assertTrue(reason.startswith('OCCT 8.0.1 destructor alias: ') and 'Data.hxx' in reason)
        self.assertEqual('cpp_noncallable', exclusion_class([{'reason': reason}]))
        self.assertIsNone(rules.method(data, data.methods[1]).reason)

    def test_scope_bound_type_has_no_construction_but_keeps_static_members(self):
        # D179 batch 12: Standard_ErrorHandler links itself into a thread_local stack in its constructor.
        from occtwrap.surface import exclusion_class
        construct = method('Handler', 'Handler', [], kind='CXXConstructorDecl')
        query = method('Handler', 'IsInTryBlock', [], result='bool', static=True)
        handler = record('Handler', methods=[construct, query])
        rules = policy(handler, config={**ON, 'scope_bound_types': {'Handler': 'thread_local stack'}})
        reason = rules.method(handler, construct).reason
        self.assertEqual('OCCT 8.0.1 scope-bound type: thread_local stack', reason)
        self.assertEqual('cpp_noncallable', exclusion_class([{'reason': reason}]))
        self.assertFalse(handler.default_constructible or handler.copyable)  # No implicit default or copy construction.
        self.assertIsNone(rules.method(handler, query).reason)
        plain = record('Handler', methods=[method('Handler', 'Handler', [], kind='CXXConstructorDecl')])
        self.assertIsNone(policy(plain).method(plain, plain.methods[0]).reason)


if __name__ == '__main__':
    unittest.main()

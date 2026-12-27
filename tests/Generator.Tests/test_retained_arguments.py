"""Arguments that a receiver's storage may keep are held by its proxy (D179 batch 4). Synthetic records only."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.emit import _handle, _value, retained_call_typemap, retained_statement
from occtwrap.model import Field, Method, Parameter, Record
from occtwrap.overloads import select
from occtwrap.policy import Policy

POINTER = [Field('myCurve', 'const Curve *', canonical_type='const Curve *')]
POLICY = 'OCCTBinding::DefaultOwnerPolicy'


def configuration(enabled=True):
    return {"exclude_types": [], "type_policy": {"transient_root": "Standard_Transient"}, "rid": "win-x64",
            "auto_call_borrowed_transients": True, "auto_value_pointer_parameters": True, "auto_retained_arguments": enabled,
            "auto_stream_arguments": True, "native_memory_streams": True}


def record(name, fields=(), transient=False):
    bases = ['Standard_Transient'] if transient else []
    return Record(name, name, name + '.hxx', 'Geometry', bases=bases, storage_bases=list(bases), storage_fields=list(fields),
                  storage_complete=True, default_constructible=True)


def method(owner, name, parameters, kind='CXXMethodDecl', result='void', static=False):
    text = ', '.join(p.type for p in parameters)
    return Method(name, kind, '' if kind == 'CXXConstructorDecl' else result, parameters, f'{owner}::{name}({text})',
                  static=static, native_symbol='?' + name + text, definition_available=True)


def world(owner, enabled=True):
    root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
    policy = Policy(configuration(enabled), [root, record('Curve', transient=True), record('Point', [Field('x', 'double')]), owner], [])
    return policy, [policy.method(owner, m) for m in owner.methods]


class RetainedArguments(unittest.TestCase):
    CURVE = Parameter('theCurve', 'const Curve &')

    def test_value_receiver_holds_a_shared_handle_for_methods_constructors_and_copies(self):
        owner = record('Tool', POINTER)
        owner.methods = [method('Tool', 'Init', [self.CURVE], result='bool'), method('Tool', 'Tool', [self.CURVE], kind='CXXConstructorDecl'),
                         method('Tool', 'Tool', [Parameter('theOther', 'const Tool &')], kind='CXXConstructorDecl')]
        policy, bindings = world(owner)
        self.assertEqual([None, None, None], [b.reason for b in bindings])
        self.assertEqual([['theCurve'], ['theCurve'], None], [b.retained_shares for b in bindings])
        text = '\n'.join(_value(owner, select(bindings, 'Geometry', 'Tool', 'win-x64', []), policy.config, [], POLICY))
        self.assertIn('global::OCCT.BorrowedDependents.Hold(this, theCurve?.Share());', text)
        self.assertIn('$typemap(csout, bool)', text)
        self.assertIn('global::OCCT.BorrowedDependents.Hold(ret, theCurve?.Share());', text)
        self.assertIn('global::OCCT.BorrowedDependents.Depend(theOther, ret);', text)
        self.assertEqual(2, text.count('%rename(Create) Tool::OCCT_Retain_'))
        # Typemaps of renamed adapters precede the class that SWIG merges %extend members into.
        self.assertLess(text.index('%typemap(csout, excode=SWIGEXCODE) bool Tool::'), text.index('class Tool'))

    def test_handle_receiver_uses_uniquely_named_adapters_before_the_template(self):
        owner = record('Node', POINTER, transient=True)
        owner.methods = [method('Node', 'Set', [self.CURVE]), method('Node', 'Node', [self.CURVE], kind='CXXConstructorDecl')]
        policy, bindings = world(owner)
        lines = _handle(owner, select(bindings, 'Geometry', 'Node', 'win-x64', [], handle=True), policy, [], POLICY)
        text = '\n'.join(lines)
        self.assertIn('%rename(Set) opencascade::handle<Node>::OCCT_Retain_', text)
        self.assertIn('%rename(Create) opencascade::handle<Node>::OCCT_Retain_', text)
        self.assertLess(text.index('OCCT_Retain_'), text.index('%extend opencascade::handle<Node>'))
        self.assertIn('global::OCCT.BorrowedDependents.Hold(ret, theCurve?.Share());', text)

    def test_value_pointer_kept_by_the_receiver_stays_pending(self):
        node = Record('Node', 'Node', 'Node.hxx', 'Geometry', storage_complete=True, default_constructible=True,
                      storage_fields=[Field('myName', 'TCollection_AsciiString')])
        owner = record('Tool', [Field('myNode', 'const Node *', canonical_type='const Node *')])
        owner.methods = [method('Tool', 'Load', [Parameter('theNode', 'const Node *')])]
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
        binding = Policy(configuration(), [root, node, owner], []).method(owner, owner.methods[0])
        self.assertIn('needs a receiver-held copy', binding.reason)

    def test_retained_call_registers_before_the_ordinary_result_code(self):
        owner = record('Tool', POINTER)
        owner.methods = [method('Tool', 'Init', [self.CURVE])]
        _, (binding,) = world(owner)
        self.assertEqual([], retained_statement(binding, [], 'this'))
        self.assertIn('$typemap(csout, void)', retained_call_typemap(binding, binding.parameters, 'Tool::X'))

    def test_other_writable_objects_static_calls_and_the_disabled_rule_stay_pending(self):
        keeper = record('Keeper', POINTER)
        keeper.methods = [method('Keeper', 'Fill', [self.CURVE, Parameter('theOut', 'Keeper &')], static=True)]
        self.assertIn('needs a receiver-held Handle', world(keeper)[1][0].reason)
        owner = record('Tool', POINTER)
        owner.methods = [method('Tool', 'Init', [self.CURVE])]
        self.assertIn('needs a receiver-held Handle', world(owner, enabled=False)[1][0].reason)
        clean = record('Clean', [Field('myCount', 'int')])
        clean.methods = [method('Clean', 'Init', [self.CURVE])]
        self.assertIsNone(world(clean)[1][0].retained_shares)

    def test_stream_kept_by_the_receiver_is_held_through_its_shared_stream(self):
        owner = record('Writer', [Field('myStream', 'std::ostream *', canonical_type='std::ostream *')])
        owner.methods = [method('Writer', 'Open', [Parameter('theStream', 'std::ostream &'), Parameter('theMode', 'int')], result='bool')]
        _, (binding,) = world(owner)
        self.assertIsNone(binding.reason)
        self.assertEqual(['theStream'], binding.retained_shares)


if __name__ == '__main__':
    unittest.main()

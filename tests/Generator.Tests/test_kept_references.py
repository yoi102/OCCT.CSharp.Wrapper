"""Reviewed arguments, copies and results whose native address outlives the call (D186). Synthetic records only."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "generator"))
from occtwrap.emit import _handle, _value
from occtwrap.kept_references import KeptReferences, SECTIONS, matches, spelling
from occtwrap.model import Field, Method, Parameter, Record
from occtwrap.overloads import select
from occtwrap.policy import Policy

POLICY = 'OCCTBinding::DefaultOwnerPolicy'


def configuration():
    return {"exclude_types": [], "type_policy": {"transient_root": "Standard_Transient"}, "rid": "win-x64",
            "auto_call_borrowed_transients": True, "auto_value_pointer_parameters": True, "auto_retained_arguments": True,
            "auto_stream_arguments": True, "native_memory_streams": True}


def pointer(name, target):
    return Field(name, f'{target} *', canonical_type=f'{target} *')


def record(name, fields=(), transient=False, copyable=False):
    bases = ['Standard_Transient'] if transient else []
    return Record(name, name, name + '.hxx', 'Geometry', bases=bases, storage_bases=list(bases), storage_fields=list(fields),
                  storage_complete=True, default_constructible=True, copyable=copyable)


def method(owner, name, parameters=(), kind='CXXMethodDecl', result='void', static=False, const=False):
    parameters = list(parameters)
    text = ', '.join(p.type for p in parameters)
    return Method(name, kind, '' if kind == 'CXXConstructorDecl' else result, parameters, f'{owner}::{name}({text})' + (' const' if const else ''),
                  static=static, const=const, native_symbol='?' + name + text, definition_available=True)


def world(owners, rules):
    root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation', transient=True, storage_complete=True)
    policy = Policy(configuration(), [root, *owners], [])
    policy.kept_references = KeptReferences({'schema_version': 1, **rules})
    for item in owners:
        item.copy_shares_addresses = policy.kept_references.shares_addresses(policy, item.qualified_name)
    return policy


def emitted(policy, owner, handle=False):
    bindings = [policy.method(owner, m) for m in owner.methods]
    chosen = select(bindings, 'Geometry', owner.name, 'win-x64', [], handle=True) if handle else select(bindings, 'Geometry', owner.name, 'win-x64', [])
    return bindings, '\n'.join(_handle(owner, chosen, policy, [], POLICY) if handle else _value(owner, chosen, policy.config, [], POLICY))


class KeptReferenceRules(unittest.TestCase):
    EVALUATOR = Parameter('theEvaluator', 'const Evaluator &')

    def tool(self, *methods, name='Tool', **options):
        owner = record(name, [pointer('myEvaluator', 'void')], **options)
        owner.methods = list(methods)
        return owner

    def test_a_kept_argument_turns_the_constructor_into_a_registered_factory(self):
        owner = self.tool(method('Tool', 'Tool', [self.EVALUATOR], kind='CXXConstructorDecl'), method('Tool', 'Load', [self.EVALUATOR]))
        policy = world([owner, record('Evaluator')], {'arguments': [{'type': 'Tool', 'methods': ['new', 'Load'], 'names': ['theEvaluator']}]})
        bindings, text = emitted(policy, owner)
        self.assertEqual([None, None], [b.reason for b in bindings])
        self.assertIn('%rename(Create) Tool::OCCT_Retain_', text)
        self.assertIn('global::OCCT.BorrowedDependents.Depend(theEvaluator, ret);', text)
        self.assertIn('global::OCCT.BorrowedDependents.Depend(theEvaluator, this);', text)
        policy.kept_references.finish(policy)

    def test_an_unreviewed_argument_stops_the_generation_and_an_entry_clears_it(self):
        owner = self.tool(method('Tool', 'Load', [self.EVALUATOR]))
        policy = world([owner, record('Evaluator')], {})
        emitted(policy, owner)
        with self.assertRaisesRegex(ValueError, '1 reference arguments could be kept.*Tool::Load'):
            policy.kept_references.finish(policy)
        policy = world([owner, record('Evaluator')], {'not_kept': [{'type': 'Tool', 'arguments': ['Evaluator'], 'reason': 'x'}]})
        emitted(policy, owner)
        policy.kept_references.finish(policy)
        self.assertEqual({}, policy.kept_references.report(policy)['unreviewed'])

    def test_a_rule_that_matches_nothing_stops_the_generation(self):
        owner = self.tool(method('Tool', 'Load', [self.EVALUATOR]))
        rules = {'arguments': [{'type': 'Tool', 'methods': ['Load', 'Renamed'], 'names': ['theEvaluator']}]}
        policy = world([owner, record('Evaluator')], rules)
        emitted(policy, owner)
        with self.assertRaisesRegex(ValueError, 'match nothing: arguments: Tool method Renamed'):
            policy.kept_references.finish(policy)

    def test_rows_for_another_platform_or_an_absent_type_are_only_reported(self):
        owner = self.tool(method('Tool', 'Load', [self.EVALUATOR]))
        rules = {'arguments': [{'type': 'Tool', 'methods': ['Load'], 'names': ['theEvaluator']},
                               {'type': 'Tool', 'methods': ['new'], 'names': ['theOther'], 'platforms': ['linux-x64']},
                               {'type': 'D3DHost_View', 'methods': ['new'], 'names': ['theDriver']}],
                 'not_kept': [{'type': 'Tool', 'arguments': ['gp_Pnt'], 'reason': 'x'}]}
        policy = world([owner, record('Evaluator')], rules)
        emitted(policy, owner)
        policy.kept_references.finish(policy)
        report = policy.kept_references.report(policy)
        self.assertEqual(['D3DHost_View'], report['unbound_types'])
        self.assertIn('not_kept: Tool', report['unused'])
        self.assertFalse([row for row in report['unused'] if 'Tool method new' in row])

    def test_an_implicit_copy_of_a_value_with_an_object_pointer_depends_on_its_source(self):
        owner = self.tool(copyable=True)
        owner.storage_fields = [pointer('myNode', 'Evaluator')]
        owner.public_destructor = True
        _, text = emitted(world([owner, record('Evaluator')], {}), owner)
        self.assertIn('%rename(Create) Tool::OCCT_BorrowCopy;', text)
        policy = world([owner, record('Evaluator')], {'independent': {'Tool': 'only compared'}})
        _, text = emitted(policy, owner)
        self.assertNotIn('OCCT_BorrowCopy', text)
        policy.kept_references.finish(policy)

    def test_an_address_in_an_unnamed_union_is_declared(self):
        text = record('Text', [Field('myVal', 'union (unnamed)')])
        self.assertFalse(world([text], {}).kept_references.shares_addresses(world([text], {}), 'Text'))
        policy = world([text], {'addresses': {'Text': 'myVal.ptr'}})
        self.assertTrue(policy.kept_references.shares_addresses(policy, 'Text'))

    def test_a_value_result_with_an_object_pointer_depends_on_the_receiver(self):
        view = record('View', [pointer('myNode', 'Evaluator')], copyable=True)
        owner = self.tool(method('Tool', 'Current', result='View', const=True))
        bindings, text = emitted(world([owner, view, record('Evaluator')], {}), owner)
        self.assertTrue(bindings[0].borrowed_result)
        self.assertIn('BorrowedDependents.Register(this, ret)', text)

    def test_a_static_result_depends_on_the_named_argument(self):
        view = record('View', [pointer('myNode', 'Evaluator')], copyable=True)
        owner = self.tool(method('Tool', 'Start', [self.EVALUATOR], result='View', static=True))
        policy = world([owner, view, record('Evaluator')], {'results': [{'type': 'Tool', 'methods': ['Start'], 'names': ['theEvaluator']}]})
        bindings, text = emitted(policy, owner)
        self.assertEqual(['theEvaluator'], bindings[0].result_owners)
        self.assertIn('BorrowedDependents.Register(new object[] { theEvaluator }, ret);', text)

    def test_a_copy_of_the_arguments_pointers_inherits_its_dependencies(self):
        owner = self.tool(method('Tool', 'Assign', [Parameter('theRange', 'const Evaluator &')]))
        policy = world([owner, record('Evaluator')], {'inherited': [{'type': 'Tool', 'methods': ['Assign'], 'names': ['theRange']}]})
        _, text = emitted(policy, owner)
        self.assertIn('global::OCCT.BorrowedDependents.Inherit(theRange, this);', text)
        self.assertNotIn('Depend(theRange', text)
        policy.kept_references.finish(policy)

    def test_a_mutual_argument_depends_on_the_receiver_as_well(self):
        owner = self.tool(method('Tool', 'Connect', [Parameter('theOther', 'Evaluator &')]))
        policy = world([owner, record('Evaluator')], {'arguments': [{'type': 'Tool', 'methods': ['Connect'], 'names': ['theOther'], 'mutual': True}]})
        _, text = emitted(policy, owner)
        self.assertIn('global::OCCT.BorrowedDependents.Depend(theOther, this);', text)
        self.assertIn('global::OCCT.BorrowedDependents.Depend(this, theOther);', text)

    def test_handles_to_a_weakly_kept_object_are_shared_in_both_directions(self):
        argument = Parameter('theView', 'const opencascade::handle<View> &')
        owner = record('Scene', [pointer('myOwner', 'View')], transient=True)
        owner.methods = [method('Scene', 'SetOwner', [argument]), method('Scene', 'AddChild', [argument])]
        policy = world([owner, record('View', transient=True)], {'shares': [{'type': 'Scene', 'methods': ['SetOwner'], 'names': ['theView']}],
                                                                'argument_shares': [{'type': 'Scene', 'methods': ['AddChild'], 'names': ['theView']}],
                                                                'not_kept': [{'type': 'Scene', 'arguments': ['opencascade::handle<*>'], 'reason': 'x'}]})
        _, text = emitted(policy, owner, handle=True)
        self.assertIn('global::OCCT.BorrowedDependents.Hold(this, theView?.Share());', text)
        self.assertIn('if (theView is not null) global::OCCT.BorrowedDependents.Hold(theView, this.Share());', text)
        policy.kept_references.finish(policy)

    def test_every_proxy_of_an_arena_object_takes_over_what_the_first_one_holds(self):
        # D191: a part built in the memory of its owner's allocator; its destructor still reads it after that memory is released.
        model = record('Model', transient=True)
        model.methods = [method('Model', 'GetPart', [Parameter('theIndex', 'const int')], result='const opencascade::handle<Part> &', const=True)]
        part = record('Part', transient=True)
        part.methods = [method('Part', 'Size', result='int', const=True)]
        rules = {'result_shares': [{'type': 'Model', 'methods': ['GetPart']}], 'arena_objects': {'Part': 'new (myAllocator)'}}
        policy = world([model, part], rules)
        _, text = emitted(policy, model, handle=True)
        self.assertIn('return global::OCCT.BorrowedDependents.Hold(ret, Share());', text)
        self.assertNotIn('Inherit', text)
        _, text = emitted(policy, part, handle=True)
        for target, source in (('Share', 'this'), ('DownCast', 'value'), ('AsStandard_Transient', 'this')):
            start = text.index(f'opencascade::handle<Part>::{target} {{')
            self.assertIn(f'global::OCCT.BorrowedDependents.Inherit({source}, ret);', text[start:text.index('  }', start)])
        policy.kept_references.finish(policy)
        with self.assertRaisesRegex(ValueError, 'arena_objects: Size'):
            unmatched = world([model, part], {**rules, 'arena_objects': {'Part': 'x', 'Size': 'y'}})
            unmatched.records['Size'] = record('Size')
            emitted(unmatched, model, handle=True); emitted(unmatched, part, handle=True)
            unmatched.kept_references.finish(unmatched)

    def test_a_returned_object_of_raw_storage_depends_on_the_receiver_unless_it_is_reviewed_as_shared(self):
        # D189: IntTools_Context constructs and frees its surface adaptors; AIS_InteractiveObject only points to its context.
        for rules, registered in (({}, True), ({'shared_results': [{'type': 'Tool', 'methods': ['View']}]}, False)):
            owner = self.tool(method('Tool', 'View', result='View &'))
            policy = world([owner, record('View', transient=True)], rules)
            policy.config = {**policy.config, 'auto_pinned_member_returns': True}
            bindings, text = emitted(policy, owner)
            self.assertIsNone(bindings[0].reason)
            self.assertEqual(registered, bindings[0].borrowed_result)
            self.assertEqual(registered, 'pinned' in bindings[0].transient_reference_return)
            self.assertEqual(registered, 'BorrowedDependents.Register(this, ret)' in text)
            self.assertIn('OCCTBinding::HandleOfMember<View>', text)
            policy.kept_references.finish(policy)
        member = record('Holder', [Field('myView', 'View')])
        member.methods = [method('Holder', 'View', result='View &')]
        policy = world([member, record('View', transient=True)], {'shared_results': [{'type': 'Holder', 'methods': ['View']}]})
        policy.config = {**policy.config, 'auto_pinned_member_returns': True}
        with self.assertRaisesRegex(ValueError, 'by-value member'):
            policy.method(member, member.methods[0])

    def test_a_shared_receiver_keeps_an_argument_and_returns_its_own_member(self):
        # D189: BRepMeshData_Edge::GetPCurves takes a raw face pointer and returns a list that its map stores by value.
        owner = record('Edge', [Field('myView', 'View'), pointer('myOwner', 'Face')], transient=True)
        owner.methods = [method('Edge', 'View', [Parameter('theFace', 'const opencascade::handle<Face> &')], result='View &')]
        policy = world([owner, record('View', transient=True), record('Face', transient=True)],
                       {'shares': [{'type': 'Edge', 'methods': ['View'], 'names': ['theFace']}]})
        policy.config = {**policy.config, 'auto_pinned_member_returns': True}
        bindings, text = emitted(policy, owner, handle=True)
        self.assertIsNone(bindings[0].reason)
        held = text.index('global::OCCT.BorrowedDependents.Hold(this, theFace?.Share());')
        self.assertIn('return global::OCCT.BorrowedDependents.Register(this, ret);', text[held:])

    def test_a_weakly_kept_object_behind_a_handle_needs_a_review(self):
        owner = record('Scene', [pointer('myOwner', 'View')], transient=True)
        owner.methods = [method('Scene', 'SetOwner', [Parameter('theView', 'const opencascade::handle<View> &')])]
        policy = world([owner, record('View', transient=True)], {})
        emitted(policy, owner, handle=True)
        with self.assertRaisesRegex(ValueError, 'Scene::SetOwner'):
            policy.kept_references.finish(policy)

    def test_a_kept_output_stream_is_an_argument_instead_of_a_captured_text(self):
        owner = record('Writer', [Field('myStream', 'std::ostream *', canonical_type='std::basic_ostream<char> *')])
        owner.methods = [method('Writer', 'SetStream', [Parameter('theStream', 'Standard_OStream &')])]
        captured = world([owner], {}).method(owner, owner.methods[0])
        self.assertTrue(captured.stream_capture)
        policy = world([owner], {'streams': [{'type': 'Writer', 'methods': ['SetStream'], 'names': ['theStream']}]})
        kept = policy.method(owner, owner.methods[0])
        self.assertFalse(kept.stream_capture)
        self.assertEqual(['theStream'], kept.retained_shares)

    def test_spelling_and_patterns(self):
        self.assertEqual('NCollection_List<TopoDS_Shape>', spelling('const NCollection_List<TopoDS_Shape> &'))
        self.assertTrue(matches('NCollection_LinearVector<*>', 'NCollection_LinearVector<gp_Pnt>'))
        self.assertFalse(matches('NCollection_LinearVector', 'NCollection_LinearVector<gp_Pnt>'))


class ProductionRules(unittest.TestCase):
    def test_every_row_names_its_source_and_every_platform_uses_the_same_file(self):
        rules = json.loads((ROOT / 'generator/config/kept-references.json').read_text(encoding='utf-8'))
        self.assertEqual(1, rules['schema_version'])
        self.assertLessEqual(set(rules), {'schema_version', 'description', 'uncopyable', 'addresses', 'independent', 'arena_objects', 'not_kept', *SECTIONS})
        for section in SECTIONS:
            for row in rules[section]:
                self.assertTrue(row['source'] and row['type'] and row['methods'], row)
        for section in ('uncopyable', 'addresses', 'independent', 'arena_objects'):
            self.assertTrue(all(rules[section].values()), section)
        self.assertTrue(all(row['reason'] and row['arguments'] for row in rules['not_kept']))
        for name in ('production', 'production-gles', 'production-linux-x64'):
            config = json.loads((ROOT / f'generator/config/{name}.json').read_text(encoding='utf-8'))
            self.assertEqual('generator/config/kept-references.json', config['kept_references'])

    def test_the_evaluator_of_cp99_01_is_kept(self):
        rules = json.loads((ROOT / 'generator/config/kept-references.json').read_text(encoding='utf-8'))
        row = next(row for row in rules['arguments'] if row['type'] == 'AdvApprox_SimpleApprox')
        self.assertIn('new', row['methods'])


class DisposeOrder(unittest.TestCase):
    def test_finalizers_dispose_dependents_first(self):
        for name in ('Safety.i', 'AutoSafety.i'):
            text = (ROOT / 'generator/interfaces/common' / name).read_text(encoding='utf-8')
            self.assertIn('    global::OCCT.BorrowedDependents.InvalidateChildren(this, disposing);', text)
            self.assertNotIn('if (disposing) global::OCCT.BorrowedDependents', text)


if __name__ == '__main__':
    unittest.main()

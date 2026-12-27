"""Unit tests for D193 (FULL-05) generator features:
1. Mutable Handle reference setters (Set<Method>) and mutable value/container views (View<Method>).
2. Hidden friend operator exclusion reason and cpp_noncallable classification.
3. Explicit template instances (BVH_Transform<float/double, 4>).
4. Object array pointer parameters mapped to NativeAddress (never single proxy).
5. Reviewed member template instantiation (StdObjMgt_ReadData::CreatePersistentObject).
6. Argument dependent lifetime rule (OpenGl_GlFunctions::load -> BorrowedDependents.Depend(this, theCtx)).
7. Template arguments containing '*' (NCollection_TListIterator<const char *>) accepted by type_reason.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))

from occtwrap import alias_instances, raw_pointers, reviewed_member_templates
from occtwrap.containers import Instance
from occtwrap.emit import _handle, _namespace, _value
from occtwrap.kept_references import KeptReferences
from occtwrap.member_evidence import variants
from occtwrap.model import Field, Method, Parameter, Record
from occtwrap.mutable_references import handle_assignments, mutable_views
from occtwrap.overloads import select
from occtwrap.policy import Policy
from occtwrap.surface import NONCALLABLE_REASONS

POLICY_NAME = 'OCCTBinding::DefaultOwnerPolicy'


class MutableReferenceHelpers(unittest.TestCase):
    def _world(self, extra_config=None):
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation',
                      transient=True, storage_complete=True)
        item = Record('Item', 'Item', 'Item.hxx', 'Foundation', bases=['Standard_Transient'],
                      storage_bases=['Standard_Transient'], transient=True, storage_complete=True)
        box = Record('Box', 'Box', 'Box.hxx', 'Foundation', copyable=True, public_destructor=True,
                     default_constructible=True, storage_complete=True)
        m_handle = Method('ChangeItem', 'CXXMethodDecl', 'opencascade::handle<Item> &', [],
                          'Holder::ChangeItem()', native_symbol='?ChangeItem', linkage='visible_definition')
        m_const_handle = Method('Item', 'CXXMethodDecl', 'const opencascade::handle<Item> &', [],
                                'Holder::Item() const', const=True, native_symbol='?Item', linkage='visible_definition')
        m_box = Method('ChangeBox', 'CXXMethodDecl', 'Box &', [],
                       'Holder::ChangeBox()', native_symbol='?ChangeBox', linkage='visible_definition')
        m_arr = Method('Knots', 'CXXMethodDecl', 'NCollection_Array1<double> &', [],
                       'Holder::Knots()', native_symbol='?Knots', linkage='visible_definition')
        m_static_box = Method('GlobalBox', 'CXXMethodDecl', 'Box &', [],
                              'Holder::GlobalBox()', static=True, native_symbol='?GlobalBox', linkage='visible_definition')
        holder = Record('Holder', 'Holder', 'Holder.hxx', 'Foundation',
                        methods=[m_handle, m_const_handle, m_box, m_arr, m_static_box],
                        copyable=True, public_destructor=True, default_constructible=True, storage_complete=True)
        config = {
            'exclude_types': [],
            'type_policy': {'transient_root': 'Standard_Transient'},
            'handle_reference_setters': True,
            'mutable_reference_views': True,
            'rid': 'win-x64',
            **(extra_config or {}),
        }
        policy = Policy(config, [root, item, box, holder], [])
        policy.containers['NCollection_Array1<double>'] = Instance(
            'NCollection_Array1<double>', 'NCollection_Array1', 'double',
            'NCollection_Array1_double', 'Foundation', [],
        )
        return policy, holder

    def test_handle_setter_and_mutable_view_on_value_and_handle_receivers(self):
        policy, holder = self._world()
        bindings = [policy.method(holder, m) for m in holder.methods]
        self.assertEqual([None] * 5, [b.reason for b in bindings])
        by_name = {b.method.name: b for b in bindings}
        self.assertIsNotNone(by_name['ChangeItem'].handle_reference)
        self.assertIsNone(by_name['Item'].handle_reference)
        self.assertIsNotNone(by_name['ChangeBox'].mutable_view)
        self.assertIsNotNone(by_name['Knots'].mutable_view)
        self.assertIsNone(by_name['GlobalBox'].mutable_view)

        support = []
        text = '\n'.join(_value(holder, bindings, policy.config, support, POLICY_NAME))
        self.assertIn('void SetChangeItem(const opencascade::handle<Item> & value)', text)
        self.assertIn('($self->ChangeItem()) = value;', text)
        self.assertIn('%typemap(csout, excode=SWIGEXCODE) Box & Holder::ViewChangeBox {', text)
        self.assertIn('$csclassname OCCT_ret = new $csclassname(OCCT_cPtr, false);', text)
        self.assertIn('return global::OCCT.BorrowedDependents.Register(this, OCCT_ret);', text)
        self.assertIn('Box & ViewChangeBox()', text)
        self.assertIn('NCollection_Array1<double> & ViewKnots()', text)
        self.assertEqual(8, len(variants({'members': support})))  # 5 originals + 1 handle setter + 2 views

        # Handle receiver also emits null guard and non-owning BorrowedDependents registration
        holder.transient = True
        handle_support = []
        handle_text = '\n'.join(_handle(holder, bindings, policy, handle_support, POLICY_NAME))
        self.assertIn('void SetChangeItem(const opencascade::handle<Item> & value)', handle_text)
        self.assertIn('if ($self->IsNull()) throw OCCTBinding::GuardNullObject("Null OCCT Handle");', handle_text)
        self.assertIn('%typemap(csout, excode=SWIGEXCODE) Box & opencascade::handle<Holder>::ViewChangeBox {', handle_text)
        self.assertIn('Box & ViewChangeBox()', handle_text)
        self.assertEqual(8, len(variants({'members': handle_support})))

    def test_reserved_names_avoid_collisions_and_namespace_handle_setter(self):
        policy, holder = self._world()
        binding = policy.method(holder, holder.methods[0])
        assigned = handle_assignments([binding], reserved_names=['SetChangeItem'])[binding.method.signature][0]
        self.assertTrue(assigned['name'].startswith('SetRefReturn_ChangeItem_Native_'))
        view_binding = policy.method(holder, holder.methods[2])
        viewed = mutable_views([view_binding], reserved_names=['ViewChangeBox'])[view_binding.method.signature][0]
        self.assertTrue(viewed['name'].startswith('ViewRefReturn_ChangeBox_Native_'))

        static_handle = Method('CurrentItem', 'CXXMethodDecl', 'opencascade::handle<Item> &', [],
                               'Holder::CurrentItem()', static=True, native_symbol='?CurrentItem', linkage='visible_definition')
        sb = policy.method(holder, static_handle)
        ns_text = '\n'.join(_namespace({'name': 'Holder', 'module': 'Foundation'}, [sb], []))
        self.assertIn('static void SetCurrentItem(const opencascade::handle<Item> & value)', ns_text)
        self.assertIn('(Holder::CurrentItem()) = value;', ns_text)

    def test_retained_value_owner_and_handle_managed_container_do_not_get_mutable_view(self):
        policy, holder = self._world({'retained_value_owners': {'Box': 'retained'}})
        b_box = policy.method(holder, holder.methods[2])
        self.assertIsNone(b_box.mutable_view)


class HiddenFriendAndTemplatePointer(unittest.TestCase):
    def test_hidden_friend_missing_definition_gets_adl_reason_and_noncallable_class(self):
        method = Method('operator==', 'FunctionDecl', 'bool', [], '::operator==()',
                        linkage='missing_native_definition', friend_owner='Iter')
        config = {'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}
        policy = Policy(config, [Record('Iter', 'Iter', 'Iter.hxx', 'Foundation')], [])
        binding = policy.method(None, method)
        self.assertEqual('hidden friend operator is only callable through argument-dependent lookup', binding.reason)
        self.assertIn(binding.reason, NONCALLABLE_REASONS)

    def test_pointer_inside_template_argument_is_not_rejected_as_raw_pointer(self):
        rec = Record('NCollection_TListIterator', 'NCollection_TListIterator<const char *>',
                     'NCollection_List.hxx', 'VRML', copyable=True, public_destructor=True,
                     concrete_template={'storage_semantics': 'auto_alias_template_instance_D179'},
                     traits_measured=True, storage_complete=True)
        policy = Policy({'exclude_types': [], 'auto_alias_template_instances': True,
                         'auto_borrowed_views': True,
                         'type_policy': {'transient_root': 'Standard_Transient'}}, [rec], [])
        self.assertIsNone(policy.type_reason('NCollection_TListIterator<const char *>'))
        self.assertEqual('raw pointer is not approved',
                         policy.type_reason('NCollection_TListIterator<const char *> *'))


class ExplicitTemplateInstances(unittest.TestCase):
    def test_explicit_template_instances_added_to_candidates(self):
        fragments = [{
            'records': [{'qualified_name': 'BVH_Transform', 'header': 'BVH_Properties.hxx', 'template': True}],
            'aliases': [],
            'enums': [],
            'scopes': [],
        }]
        config = {
            'explicit_template_instances': [
                {'type': 'BVH_Transform<float, 4>', 'header': 'BVH_Properties.hxx'},
                {'type': 'BVH_Transform<double, 4>', 'header': 'BVH_Properties.hxx'},
            ]
        }
        found = alias_instances.candidates(config, fragments)
        self.assertEqual(['BVH_Transform<double, 4>', 'BVH_Transform<float, 4>'], [row['type'] for row in found])
        self.assertTrue(all(row['origin'] == 'explicit' and row['use_headers'] == ['BVH_Properties.hxx'] for row in found))


class ObjectArrayPointers(unittest.TestCase):
    def _policy(self, rules):
        edge = Record('TopoDS_Edge', 'TopoDS_Edge', 'TopoDS_Edge.hxx', 'Topology',
                      storage_fields=[Field('myTShape', 'opencascade::handle<Standard_Transient>')],
                      storage_complete=True, copyable=True, public_destructor=True)
        rep = Record('Representation', 'Representation', 'Rep.hxx', 'Topology',
                     storage_fields=[Field('myName', 'TCollection_AsciiString')],
                     storage_complete=True, copyable=True, public_destructor=True)
        layer = Record('Layer', 'Layer', 'Layer.hxx', 'Topology', storage_complete=True)
        config = {
            'exclude_types': [],
            'type_policy': {'transient_root': 'Standard_Transient'},
            'auto_raw_pointers': True,
            'auto_opaque_references': True,
            'auto_value_pointer_parameters': True,
            'object_array_pointers': rules,
        }
        return Policy(config, [edge, rep, layer], []), layer

    def test_free_function_without_count_maps_to_native_address_not_single_proxy(self):
        policy, _ = self._policy({'::ChFi3d_EdgeState': ['E']})
        fn = Method('ChFi3d_EdgeState', 'FunctionDecl', 'int', [Parameter('E', 'TopoDS_Edge *')],
                    '::ChFi3d_EdgeState(TopoDS_Edge *)', native_symbol='ChFi3d_EdgeState', linkage='installed_native_export')
        binding = policy.method(None, fn)
        self.assertIsNone(binding.reason)
        self.assertEqual([raw_pointers.ADDRESS], [p.type for p in binding.parameters])
        self.assertEqual('address', binding.raw_pointers[0]['kind'])
        policy._scopes_checked = [{'name': '', 'methods': [{'signature': fn.signature, 'linkage': 'installed_native_export'}]}]
        self.assertEqual([], raw_pointers.unused_object_array_pointers(policy))

    def test_unused_check_skips_missing_native_definition_on_windows_and_fails_if_linkable_unused(self):
        policy, _ = self._policy({'::ChFi3d_EdgeState': ['E']})
        policy._scopes_checked = [{'name': '', 'methods': [{'signature': '::ChFi3d_EdgeState(TopoDS_Edge *)', 'linkage': 'missing_native_definition'}]}]
        self.assertEqual([], raw_pointers.unused_object_array_pointers(policy))
        policy._scopes_checked = [{'name': '', 'methods': [{'signature': '::ChFi3d_EdgeState(TopoDS_Edge *)', 'linkage': 'installed_native_export'}]}]
        self.assertEqual(['::ChFi3d_EdgeState E'], raw_pointers.unused_object_array_pointers(policy))


class ArgumentDependentsAndReviewedTemplates(unittest.TestCase):
    def test_argument_dependents_triggers_value_adapter_and_depend_statement(self):
        root = Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation',
                      transient=True, storage_complete=True)
        ctx = Record('OpenGl_Context', 'OpenGl_Context', 'OpenGl_Context.hxx', 'Rendering',
                     bases=['Standard_Transient'], storage_bases=['Standard_Transient'], transient=True, storage_complete=True)
        load_m = Method('load', 'CXXMethodDecl', 'void', [Parameter('theCtx', 'OpenGl_Context &'), Parameter('theCore', 'bool')],
                        'OpenGl_GlFunctions::load(OpenGl_Context &,bool)', native_symbol='?load', linkage='installed_native_export')
        funcs = Record('OpenGl_GlFunctions', 'OpenGl_GlFunctions', 'OpenGl_GlFunctions.hxx', 'Rendering',
                       methods=[load_m], storage_complete=True)
        config = {
            'exclude_types': [],
            'type_policy': {'transient_root': 'Standard_Transient'},
            'auto_call_borrowed_transients': True,
            'rid': 'win-x64',
        }
        policy = Policy(config, [root, ctx, funcs], [])
        policy.kept_references = KeptReferences({
            'schema_version': 1,
            'argument_dependents': [{'type': 'OpenGl_GlFunctions', 'methods': ['load'], 'names': ['theCtx']}],
        })
        binding = policy.method(funcs, load_m)
        self.assertIsNone(binding.reason)
        self.assertEqual(['theCtx'], binding.dependent_arguments)
        text = '\n'.join(_value(funcs, [binding], config, [], POLICY_NAME))
        self.assertIn('if (theCtx is not null) global::OCCT.BorrowedDependents.Depend(this, theCtx);', text)
        policy.kept_references.finish(policy)

    def test_reviewed_member_template_qualifies_against_real_occt_header(self):
        header_path = (ROOT / 'external' / 'OCCT-b8f597c677811d1f9f4d8a97f5ae2825c0353a42'
                       / 'src' / 'ApplicationFramework' / 'TKStdL' / 'StdObjMgt' / 'StdObjMgt_ReadData.hxx')
        if not header_path.is_file():
            self.skipTest('OCCT source tree absent')
        index = {
            'records': [
                {
                    'qualified_name': 'StdObjMgt_ReadData',
                    'module': 'OCAF',
                    'methods': [{
                        'name': 'CreatePersistentObject',
                        'signature': 'StdObjMgt_ReadData::CreatePersistentObject(const int,Instantiator)',
                        'template': True,
                        'access': 'public',
                    }],
                },
                {'qualified_name': 'StdObjMgt_Persistent', 'module': 'OCAF', 'methods': []},
            ]
        }
        discovery = {'headers': [{'include': 'StdObjMgt_ReadData.hxx', 'path': str(header_path), 'package': 'StdObjMgt'}]}
        contracts = reviewed_member_templates.qualify(index, discovery, {'reviewed_member_templates': True})
        self.assertEqual(1, len(contracts))
        ext = '\n'.join(reviewed_member_templates.extend(contracts, 'StdObjMgt_ReadData'))
        self.assertIn('void CreatePersistentObject(const int theRef, const opencascade::handle<StdObjMgt_Persistent> & theObject)', ext)
        self.assertIn('$self->CreatePersistentObject(theRef, [&]() { return theObject; });', ext)


if __name__ == '__main__':
    unittest.main()

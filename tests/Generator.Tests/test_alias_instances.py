"""D179 alias template instances, fixed-width template-argument spelling and char16_t/char32_t scalars."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap import alias_instances
from occtwrap.clang_index import canonical
from occtwrap.concrete_templates import valid_subject
from occtwrap.overloads import managed_parameter
from occtwrap.policy import PRIMITIVES


def alias(name, target, header='X.hxx', nested=False):
    return {'name': name, 'type': target, 'header': header, 'module': 'Topology', 'nested': nested}


def fragments(*aliases, records=()):
    return [{'records': [*records], 'aliases': [*aliases]}]


TEMPLATE = {'qualified_name': 'BVH_Box', 'template': True}
SCOPE = {'qualified_name': 'BRepGraph_NodeId', 'template': False}


class AliasInstanceCandidates(unittest.TestCase):
    def test_public_alias_of_indexed_template_is_a_candidate(self):
        rows = alias_instances.candidates({}, fragments(
            alias('Graphic3d_BndBox3d', 'BVH_Box<double, 3>', 'Graphic3d_BndBox3d.hxx'),
            alias('Select3D_BndBox3d', 'BVH_Box<double, 3>', 'Select3D_BndBox3d.hxx'), records=[TEMPLATE]))
        self.assertEqual([row['type'] for row in rows], ['BVH_Box<double, 3>'])
        self.assertEqual(rows[0]['aliases'], ['Graphic3d_BndBox3d', 'Select3D_BndBox3d'])
        self.assertEqual(rows[0]['semantics'], alias_instances.SEMANTICS)

    def test_nested_template_of_an_indexed_scope_is_a_candidate(self):
        rows = alias_instances.candidates({}, fragments(
            alias('BRepGraph_EdgeId', 'BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::Edge>'), records=[SCOPE]))
        self.assertEqual(rows[0]['template'], 'BRepGraph_NodeId::Typed')

    def test_reviewed_families_std_handles_nested_and_indexed_targets_are_left_alone(self):
        config = {'concrete_template_types': ['NCollection_Vec4<float>']}
        rows = alias_instances.candidates(config, fragments(
            alias('A', 'NCollection_Array1<double>'), alias('B', 'NCollection_Vec4<double>'),
            alias('C', 'std::vector<int>'), alias('D', 'opencascade::handle<Geom_Curve>'),
            alias('X::E', 'BVH_Box<float, 3>', nested=True), alias('F', 'BVH_Box<float, 2>'),
            alias('G', 'Unknown_Template<int>'), alias('H', 'BVH_Box<float, 4>'),
            records=[TEMPLATE, {'qualified_name': 'BVH_Box<float, 2>', 'template': False}]))
        self.assertEqual([row['type'] for row in rows], ['BVH_Box<float, 4>'])

    def test_unbalanced_or_unsafe_spelling_is_rejected(self):
        rows = alias_instances.candidates({}, fragments(
            alias('A', 'BVH_Box<double, 3>>'), alias('B', 'BVH_Box<double; 3>'), records=[TEMPLATE]))
        self.assertEqual(rows, [])

    def test_instance_is_selected_by_the_probe_alias_record_link(self):
        row = {'template': 'BRepGraph_NodeId::Typed'}
        nodes = [{'kind': 'TypeAliasDecl', 'name': 'Typed_OCCTAliasInstance', 'inner': [
            {'kind': 'TemplateSpecializationType', 'inner': [
                {'kind': 'RecordType', 'decl': {'id': '0x2', 'kind': 'ClassTemplateSpecializationDecl'}}]}]},
            {'kind': 'ClassTemplateSpecializationDecl', 'id': '0x1'}]
        self.assertEqual(alias_instances.instance_id(nodes, row), '0x2')
        self.assertIsNone(alias_instances.instance_id(nodes[1:], row))

    def test_trait_subject_identity_requires_the_recorded_recipe(self):
        name = 'BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::Edge>'
        proof = {'storage_semantics': alias_instances.SEMANTICS, 'template': 'BRepGraph_NodeId::Typed', 'recipe': {'type': name}}
        self.assertTrue(valid_subject({'qualified_name': name, 'concrete_template': proof}))
        self.assertFalse(valid_subject({'qualified_name': name, 'concrete_template': proof | {'recipe': {'type': 'Other<int>'}}}))
        self.assertFalse(valid_subject({'qualified_name': name + ';', 'concrete_template': proof | {'recipe': {'type': name + ';'}}}))


class FixedWidthTemplateArguments(unittest.TestCase):
    def test_8_16_32_bit_typedefs_inside_template_arguments_are_one_spelling(self):
        self.assertEqual(canonical('const NCollection_Vec4<uint8_t> &'), 'const NCollection_Vec4<unsigned char> &')
        self.assertEqual(canonical('NCollection_Array1<std::int32_t>'), 'NCollection_Array1<int>')
        self.assertEqual(canonical('std::pair<uint16_t, int16_t>'), 'std::pair<unsigned short, short>')

    def test_top_level_64_bit_and_prefixed_names_keep_their_spelling(self):
        self.assertEqual(canonical('uint8_t *'), 'uint8_t *')
        self.assertEqual(canonical('std::pair<uint64_t, int64_t>'), 'std::pair<uint64_t, int64_t>')
        self.assertEqual(canonical('Foo<my_uint8_t>'), 'Foo<my_uint8_t>')


class UnicodeCharacterScalars(unittest.TestCase):
    def test_char16_and_char32_are_scalars_with_their_csharp_overload_keys(self):
        self.assertTrue({'char16_t', 'char32_t'} <= PRIMITIVES)
        self.assertEqual(managed_parameter('char16_t', 'win-x64'), 'char')
        self.assertEqual(managed_parameter('const char16_t &', 'win-x64'), 'char')
        self.assertEqual(managed_parameter('char16_t &', 'win-x64'), 'ref char')
        self.assertEqual(managed_parameter('char32_t', 'linux-x64'), 'uint')



class OptionalValues(unittest.TestCase):
    def test_std_optional_of_scalars_and_copyable_values_is_an_owning_container(self):
        from occtwrap.containers import discover_instances, emit_instance
        from occtwrap.model import Record
        from occtwrap.policy import Policy
        config = {"exclude_types": [], "type_policy": {"transient_root": "Standard_Transient"},
                  "container_families": ["std::optional"]}
        point = Record('gp_Pnt', 'gp_Pnt', 'gp_Pnt.hxx', 'Geometry', copyable=True, public_destructor=True)
        policy = Policy(config, [point], [])
        found = discover_instances(policy, {"aliases": [{"name": "A", "type": "std::optional<double>"},
                                                        {"name": "B", "type": "std::optional<gp_Pnt>"},
                                                        {"name": "C", "type": "std::optional<const gp_Pnt &>"}]})
        self.assertEqual(sorted(found), ['std::optional<double>', 'std::optional<gp_Pnt>'])
        self.assertEqual(found['std::optional<gp_Pnt>'].name, 'std_optional_gp_Pnt')
        self.assertEqual(found['std::optional<gp_Pnt>'].module, 'Geometry')
        text = '\n'.join(emit_instance(found['std::optional<gp_Pnt>'], 'Policy'))
        self.assertIn('throw OCCTBinding::GuardNullObject("Empty std::optional")', text)
        self.assertIn('optional(const gp_Pnt& value)', text)
        self.assertIn('%template(std_optional_gp_Pnt) std::optional<gp_Pnt>;', text)


class AmbiguousDefaultForms(unittest.TestCase):
    def test_default_omission_that_makes_one_native_call_from_two_overloads_is_not_emitted(self):
        from occtwrap.model import Method, Parameter
        from occtwrap.overloads import select, AMBIGUOUS_DEFAULT_FORM
        from occtwrap.policy import BindingMethod
        one = Method('IntPolyh_Array', 'CXXConstructorDecl', '', [Parameter('aIncrement', 'const int', '256')],
                     'IntPolyh_Array<P>::IntPolyh_Array(const int)')
        two = Method('IntPolyh_Array', 'CXXConstructorDecl', '', [Parameter('aN', 'const int'), Parameter('aIncrement', 'const int', '256')],
                     'IntPolyh_Array<P>::IntPolyh_Array(const int,const int)')
        bindings = [BindingMethod(one, '', list(one.parameters)),
                    BindingMethod(two, '', list(two.parameters))]
        excluded = []
        result = select(bindings, 'Modeling', 'IntPolyh_Array<P>', 'win-x64', excluded)
        forms = sorted((b.method.signature, [len(p) for p in b.parameter_alternatives]) for b in result)
        self.assertEqual(forms, [('IntPolyh_Array<P>::IntPolyh_Array(const int)', [0]),
                                 ('IntPolyh_Array<P>::IntPolyh_Array(const int,const int)', [2])])
        self.assertEqual(sorted(row['parameter_count'] for row in excluded if row['reason'] == AMBIGUOUS_DEFAULT_FORM), [1, 1])


    def test_rvalue_form_mapped_to_const_reference_is_not_ambiguous(self):
        from occtwrap.model import Method, Parameter
        from occtwrap.overloads import select, AMBIGUOUS_DEFAULT_FORM
        from occtwrap.policy import BindingMethod
        copy = Method('SetArguments', 'CXXMethodDecl', 'void', [Parameter('args', 'const NCollection_List<TopoDS_Shape> &')],
                      'X::SetArguments(const NCollection_List<TopoDS_Shape> &)')
        move = Method('SetArguments', 'CXXMethodDecl', 'void', [Parameter('args', 'NCollection_List<TopoDS_Shape> &&')],
                      'X::SetArguments(NCollection_List<TopoDS_Shape> &&)')
        mapped = [Parameter('args', 'const NCollection_List<TopoDS_Shape> &')]
        bindings = [BindingMethod(copy, 'void', list(copy.parameters)), BindingMethod(move, 'void', mapped)]
        excluded = []
        result = select(bindings, 'Modeling', 'X', 'win-x64', excluded)
        self.assertEqual(len(result), 2)
        self.assertFalse([row for row in excluded if row['reason'] == AMBIGUOUS_DEFAULT_FORM])


    def test_captured_stream_arguments_are_not_a_default_omission_prefix(self):
        from occtwrap.model import Method, Parameter
        from occtwrap.overloads import select, AMBIGUOUS_DEFAULT_FORM
        from occtwrap.policy import BindingMethod
        plain = Method('Show', 'CXXMethodDecl', 'void', [], 'OSD_Timer::Show() const', const=True)
        stream = Method('Show', 'CXXMethodDecl', 'void', [Parameter('os', 'Standard_OStream &')], 'OSD_Timer::Show(Standard_OStream &) const', const=True)
        bindings = [BindingMethod(plain, 'void', []), BindingMethod(stream, 'std::string', [], managed_name='ShowToString')]
        excluded = []
        select(bindings, 'Foundation', 'OSD_Timer', 'win-x64', excluded)
        self.assertFalse([row for row in excluded if row['reason'] == AMBIGUOUS_DEFAULT_FORM])



def record(name, header='U.hxx', bases=(), methods=(), fields=(), template=False):
    return {'qualified_name': name, 'header': header, 'template': template, 'bases': [*bases],
            'methods': [*methods], 'field_declarations': [*fields]}


def method(result='void', *types, access='public'):
    return {'result': result, 'parameters': [{'type': item} for item in types], 'access': access}


class UsedTemplateInstances(unittest.TestCase):
    CONFIG = {'auto_used_template_instances': True}

    def test_bases_parameters_results_and_fields_name_candidates(self):
        rows = alias_instances.candidates(self.CONFIG, fragments(records=[
            TEMPLATE, {'qualified_name': 'BVH_BaseBox', 'template': True},
            record('Graphic3d_X', 'Graphic3d_X.hxx', bases=['BVH_BaseBox<double, 3, BVH_Box>'],
                   methods=[method('const BVH_Box<float, 2> &', 'opencascade::handle<BVH_Box<double, 4>>')],
                   fields=[{'type': 'BVH_Box<float, 3>'}])]))
        self.assertEqual([row['type'] for row in rows],
                         ['BVH_BaseBox<double, 3, BVH_Box>', 'BVH_Box<double, 4>', 'BVH_Box<float, 2>', 'BVH_Box<float, 3>'])
        self.assertEqual({row['origin'] for row in rows}, {alias_instances.USED_ORIGIN})
        self.assertEqual(rows[0]['use_headers'], ['Graphic3d_X.hxx'])
        self.assertEqual(rows[0]['alias_headers'], [])

    def test_disabled_flag_template_users_private_members_and_reviewed_families_are_ignored(self):
        users = [TEMPLATE, record('BVH_Tree', template=True, methods=[method('BVH_Box<float, 2>')]),
                 record('A', methods=[method('BVH_Box<float, 5>', access='private'), method('NCollection_Array1<BVH_Box<float, 6>>'),
                                      method('std::vector<int>')])]
        self.assertEqual(alias_instances.candidates({}, fragments(records=users)), [])
        self.assertEqual(alias_instances.candidates(self.CONFIG, fragments(records=users)), [])

    def test_public_alias_replaces_the_use_site_candidate(self):
        rows = alias_instances.candidates(self.CONFIG, fragments(
            alias('Graphic3d_BndBox3d', 'BVH_Box<double, 3>', 'Graphic3d_BndBox3d.hxx'),
            records=[TEMPLATE, record('User', methods=[method('BVH_Box<double, 3>')])]))
        self.assertEqual(len(rows), 1)
        self.assertNotIn('origin', rows[0])
        self.assertEqual(rows[0]['alias_headers'], ['Graphic3d_BndBox3d.hxx'])

    def test_unqualified_scoped_template_use_resolves_to_the_enclosing_namespace(self):
        rows = alias_instances.candidates(self.CONFIG, fragments(records=[
            {'qualified_name': 'MathSys::NewtonBoundsN', 'template': True},
            record('MathSys::Solver', methods=[method('NewtonBoundsN<2>')])]))
        self.assertEqual([row['type'] for row in rows], ['MathSys::NewtonBoundsN<2>'])

    def test_alias_arguments_are_resolved_like_the_bindings_see_them(self):
        vector = {'qualified_name': 'NCollection_LinearVector', 'template': True}
        rows = alias_instances.candidates(self.CONFIG, fragments(
            alias('BRepGraph_EdgeId', 'BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::Edge>', 'BRepGraph_NodeId.hxx'),
            alias('GLuint64', 'unsigned long long', 'OpenGl_GlTypes.hxx'),
            records=[vector, record('A', methods=[method('NCollection_LinearVector<BRepGraph_EdgeId>')]),
                     record('B', methods=[method('NCollection_LinearVector<GLuint64>',
                                                 'const NCollection_LinearVector<BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::Edge>> &'),
                                          {**method('NCollection_LinearVector<uint64_t>'),
                                           'canonical_result': 'NCollection_LinearVector<unsigned long long>'}])]))
        self.assertEqual([row['type'] for row in rows],
                         ['NCollection_LinearVector<BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::Edge>>',
                          'NCollection_LinearVector<unsigned long long>'])

    def test_native_identity_uses_canonical_arguments(self):
        def nodes(written):
            name = 'NCollection_LinearVector' + alias_instances.PROBE_SUFFIX
            return [{'kind': 'ClassTemplateSpecializationDecl', 'id': '0x1', 'inner': [
                        {'kind': 'TemplateArgument', 'type': {'qualType': 'unsigned long long'}}]},
                    {'kind': 'TypeAliasDecl', 'name': name, 'inner': [
                        {'kind': 'RecordType', 'decl': {'id': '0x1', 'kind': 'ClassTemplateSpecializationDecl'}}]}]
        rows = [{'type': 'NCollection_LinearVector<%s>' % item, 'template': 'NCollection_LinearVector'} for item in ('GLuint64', 'uint64_t')]
        identities = {alias_instances.native_identity(nodes(row['type']), row) for row in rows}
        self.assertEqual(identities, {('NCollection_LinearVector', 'unsigned long long')})

    def test_used_type_removes_cv_references_pointers_and_handles(self):
        self.assertEqual(alias_instances.used_type('const opencascade::handle<BVH_Geometry<float,3>> &'), 'BVH_Geometry<float, 3>')
        self.assertEqual(alias_instances.used_type('BVH_Box<double, 3> *const'), 'BVH_Box<double, 3>')


class ScopedSpellings(unittest.TestCase):
    def test_split_scopes_keeps_template_arguments(self):
        self.assertEqual(alias_instances.split_scopes('A::B<C::D, E<F::G>>::H'), ['A', 'B<C::D, E<F::G>>', 'H'])
        self.assertEqual(alias_instances.enclosing_scopes('MathOpt::GlobalConfig'), ['MathOpt::GlobalConfig', 'MathOpt'])

    def test_unqualified_base_resolves_to_the_innermost_declaring_scope(self):
        records = {'MathOpt::NDimConfig': {'bases': []}, 'NDimConfig2': {'bases': []},
                   'MathOpt::GlobalConfig': {'bases': ['NDimConfig'], 'storage_bases': ['NDimConfig']},
                   'MathOpt::Other': {'bases': ['NDimConfig2', 'Unknown'], 'storage_bases': []},
                   'Inst<int>': {'bases': ['NDimConfig'], 'storage_bases': [], 'concrete_template': {}}}
        changes = alias_instances.qualify_scoped_bases(records, {})
        self.assertEqual(records['MathOpt::GlobalConfig']['bases'], ['MathOpt::NDimConfig'])
        self.assertEqual(records['MathOpt::GlobalConfig']['storage_bases'], ['MathOpt::NDimConfig'])
        self.assertEqual(records['MathOpt::Other']['bases'], ['NDimConfig2', 'Unknown'])
        self.assertEqual(records['Inst<int>']['bases'], ['NDimConfig'])
        self.assertEqual([item['record'] for item in changes], ['MathOpt::GlobalConfig', 'MathOpt::GlobalConfig'])

    def test_using_directive_base_is_replaced_only_by_the_one_proven_base(self):
        records = {'MathUtils::Config': record('MathUtils::Config', 'C.hxx'), 'ExtremaPC::Config': record('ExtremaPC::Config', 'E.hxx'),
                   'Outer': record('Outer', 'O.hxx'), 'Outer::Config': record('Outer::Config', 'O.hxx'),
                   'MathOpt::NewtonConfig': record('MathOpt::NewtonConfig', 'N.hxx', bases=['Config'])}
        # A nested class of the same name is not reachable through a using-directive.
        self.assertEqual(alias_instances.directive_base_candidates(records),
                         [('MathOpt::NewtonConfig', 'Config', 'ExtremaPC::Config'),
                          ('MathOpt::NewtonConfig', 'Config', 'MathUtils::Config')])

        def run(accepted):
            rows = {name: {**row, 'bases': list(row['bases']), 'storage_bases': list(row['bases'])} for name, row in records.items()}

            def compile_source(command, **_):
                text = Path(command[-1]).read_text(encoding='utf-8')
                return mock.Mock(returncode=0 if any('(::' + name + ',' in text for name in accepted) else 1, stderr=b'')
            with tempfile.TemporaryDirectory() as folder, mock.patch.object(alias_instances.subprocess, 'run', compile_source):
                changes = alias_instances.prove_directive_bases(rows, 'clang', {'N.hxx': []}, Path(folder))
            return rows['MathOpt::NewtonConfig'], changes
        row, changes = run(['MathUtils::Config'])
        self.assertEqual((row['bases'], row['storage_bases'], len(changes)), (['MathUtils::Config'], ['MathUtils::Config'], 2))
        for accepted in ([], ['MathUtils::Config', 'ExtremaPC::Config']):
            row, changes = run(accepted)
            self.assertEqual((row['bases'], changes), (['Config'], []))

    def test_instance_spells_a_size_container_like_ordinary_declarations(self):
        def build():
            return {'User': record('User', methods=[method('const NCollection_Array1<size_t> &', 'NCollection_Vec3<size_t>')]),
                    'V<int>': {**record('V<int>', methods=[
                        {**method('NCollection_Array1<unsigned long long>', 'const NCollection_List<unsigned long long> &',
                                  'const NCollection_DataMap<unsigned long long, int> &', 'NCollection_Vec3<unsigned long long>'),
                         'signature': 'V<int>::ToArray1()'}]),
                        'concrete_template': {'template': 'V'}}}
        rows = build()
        changes = alias_instances.size_container_spellings(rows, 'win-x64')
        self.assertEqual(rows['V<int>']['methods'][0]['result'], 'NCollection_Array1<size_t>')
        # No ordinary declaration names List<size_t>, and map keys keep their measured spelling.
        self.assertEqual([item['type'] for item in rows['V<int>']['methods'][0]['parameters']],
                         ['const NCollection_List<unsigned long long> &', 'const NCollection_DataMap<unsigned long long, int> &',
                          'NCollection_Vec3<unsigned long long>'])
        self.assertEqual([item['record'] for item in changes], ['V<int>'])
        self.assertEqual(rows['V<int>']['methods'][0]['signature'], 'V<int>::ToArray1()')
        # On LP64 unsigned long long is a different type than size_t.
        self.assertEqual(alias_instances.size_container_spellings(build(), 'linux-x64'), [])

    def test_injected_class_name_of_a_nested_instance_is_qualified(self):
        from occtwrap.model import Field, Method, Parameter, Record
        name = 'BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::Edge>'
        own = 'Typed<BRepGraph_NodeId::Kind::Edge>'
        item = Record('Typed', name, 'BRepGraph_NodeId.hxx', 'Modeling')
        item.methods.append(Method(name='operator!=', kind='CXXMethodDecl', result='bool',
                                   parameters=[Parameter('theOther', 'const ' + own + ' &')],
                                   signature=name + '::operator!=(const ' + own + ' &) const'))
        item.methods.append(Method(name='Invalid', kind='CXXMethodDecl', result=own, parameters=[],
                                   signature=name + '::Invalid()'))
        item.field_declarations.append(Field('Index', 'unsigned int'))
        alias_instances.injected_class_name(item)
        self.assertEqual(item.methods[0].parameters[0].type, 'const ' + name + ' &')
        self.assertEqual(item.methods[0].signature, name + '::operator!=(const ' + name + ' &) const')
        self.assertEqual(item.methods[1].result, name)
        top = Record('BVH_Box', 'BVH_Box<double, 3>', 'BVH_Box.hxx', 'Modeling')
        top.methods.append(Method(name='Size', kind='CXXMethodDecl', result='BVH_Box<double, 3>', parameters=[], signature='BVH_Box<double, 3>::Size()'))
        alias_instances.injected_class_name(top)
        self.assertEqual(top.methods[0].result, 'BVH_Box<double, 3>')


class TypedGapInstances(unittest.TestCase):
    """D187: specializations named only through member or namespace aliases, and partial instances."""
    CONFIG = {'auto_used_template_instances': True}

    def test_member_and_namespace_aliases_name_their_specializations(self):
        shared = {'qualified_name': 'NCollection_Shared', 'template': True}
        instance = {'qualified_name': 'BRepGraphInc::Instance', 'template': True}
        rows = alias_instances.candidates(self.CONFIG, fragments(
            alias('BRepGraph_Tool::CoEdgeUsage', 'BRepGraphInc::Instance<BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::CoEdge>>',
                  'BRepGraph_Tool.hxx', nested=True),
            alias('IMeshData::VectorOfInteger', 'NCollection_Shared<NCollection_DynamicArray<int>>', 'IMeshData_Types.hxx'),
            records=[shared, instance, record('BRepGraph_Tool', 'BRepGraph_Tool.hxx'),
                     record('BRepGraph_Tool::Edge', 'BRepGraph_Tool.hxx', methods=[method('void', 'const CoEdgeUsage &')]),
                     record('BRepMesh_Delaun', 'BRepMesh_Delaun.hxx', methods=[method('void', 'IMeshData::VectorOfInteger &')]),
                     record('Unrelated', methods=[method('Standard_Real', 'int')])]))
        self.assertEqual([row['type'] for row in rows],
                         ['BRepGraphInc::Instance<BRepGraph_NodeId::Typed<BRepGraph_NodeId::Kind::CoEdge>>',
                          'NCollection_Shared<NCollection_DynamicArray<int>>'])
        self.assertEqual(rows[0]['use_headers'], ['BRepGraph_Tool.hxx'])
        self.assertEqual(rows[1]['use_headers'], ['BRepMesh_Delaun.hxx'])

    def test_handle_argument_keeps_the_qualifiers_inside_its_type(self):
        self.assertEqual(alias_instances.used_type(
            'const opencascade::handle<NCollection_Shared<NCollection_Map<const Standard_Transient *>>> &'),
            'NCollection_Shared<NCollection_Map<const Standard_Transient *>>')
        self.assertEqual(alias_instances.used_type('opencascade::handle<const Geom_Curve> &'), 'Geom_Curve')

    def test_argument_class_headers_are_recorded(self):
        rows = alias_instances.candidates({}, fragments(
            alias('IntPolyh_ArrayOfTriangles', 'IntPolyh_Array<IntPolyh_Triangle>', 'IntPolyh_ArrayOfTriangles.hxx'),
            records=[{'qualified_name': 'IntPolyh_Array', 'template': True},
                     record('IntPolyh_Triangle', 'IntPolyh_Triangle.hxx')]))
        self.assertEqual(rows[0]['argument_headers'], ['IntPolyh_Triangle.hxx'])

    def test_member_body_failures_are_named_only_when_they_explain_every_error(self):
        source = Path('G:/probe/146/instantiate.cxx')
        header = 'G:/install/IntPolyh_Array.hxx'
        failing = '\n'.join([
            f"In file included from {source}:1:",
            f"{header}:209:23: error: too few arguments to function call, single argument 'v' was not specified",
            "  209 |       (*this)[i].Dump();",
            f"{source}:2:16: note: in instantiation of member function 'IntPolyh_Array<IntPolyh_Edge>::Dump' requested here",
            "G:/install/IntPolyh_Edge.hxx:76:24: note: 'Dump' declared here",
            "1 error generated."])
        self.assertEqual(alias_instances.member_failures(failing, source, 'IntPolyh_Array<IntPolyh_Edge>'), ['Dump'])
        self.assertEqual(alias_instances.member_failures(failing, source, 'IntPolyh_Array<IntPolyh_Point>'), [])
        unexplained = failing + f"\n{header}:20:1: error: incomplete type 'IntPolyh_Triangle' used in type trait expression"
        self.assertEqual(alias_instances.member_failures(unexplained, source, 'IntPolyh_Array<IntPolyh_Edge>'), [])
        warned = f"{source}:3:67: warning: 'Standard_Mutex' is deprecated"
        self.assertEqual(alias_instances.member_failures(warned, source, 'NCollection_Shared<Standard_Mutex>'), [])
        self.assertEqual(alias_instances.member_failures('', source, 'X<int>'), [])
        # At Clang's error limit the failing members are not all listed.
        limited = failing + '\nfatal error: too many errors emitted, stopping now [-ferror-limit=]'
        self.assertEqual(alias_instances.member_failures(limited, source, 'IntPolyh_Array<IntPolyh_Edge>'), [])

    def test_implicit_instance_is_used_like_the_wrapper_and_virtual_failures_reject_it(self):
        # lp35: BOPTools_PairSelector<2>::RejectNode overrides a virtual member and does not compile;
        # the wrapper's delete needs the vtable, so the class is not usable in C++ at all.
        probe = alias_instances.implicit_probe('BOPTools_PairSelector<2>')
        self.assertIn('static_assert(sizeof(::BOPTools_PairSelector<2>) > 0', probe)
        self.assertIn('delete object;', probe)
        self.assertIn('template void OCCT_ProbeObjectUse<::BOPTools_PairSelector<2>>(::BOPTools_PairSelector<2> *);', probe)
        selector = {'methods': [{'name': 'RejectNode', 'virtual_method': True}, {'name': 'Accept', 'virtual_method': True},
                                {'name': 'Pairs', 'virtual_method': False}]}
        self.assertEqual(alias_instances.virtual_failures(selector, ['RejectNode']), ['RejectNode'])
        self.assertEqual(alias_instances.virtual_failures(selector, ['Pairs']), [])
        self.assertEqual(alias_instances.virtual_failures({'methods': [{'name': 'Perform', 'abstract': True}]}, ['Perform']), ['Perform'])
        array = {'methods': [{'name': 'Dump', 'virtual_method': False}, {'name': 'NbItems'}]}
        self.assertEqual(alias_instances.virtual_failures(array, ['Dump']), [])

    def test_the_other_members_of_such_an_instance_are_instantiated_by_name(self):
        # D192: without this IntPolyh_Array<IntPolyh_Edge> kept its type but lost all 13 other members.
        method = lambda name, kind='CXXMethodDecl', result='int', types=(), **more: {
            'name': name, 'kind': kind, 'result': result, 'parameters': [{'type': item} for item in types], **more}
        record = {'qualified_name': 'IntPolyh_Array<IntPolyh_Edge>', 'methods': [
            method('IntPolyh_Array', 'CXXConstructorDecl', '', ['const int', 'const int']),
            method('~IntPolyh_Array', 'CXXDestructorDecl', ''),
            method('Value', result='const IntPolyh_Edge &', types=['const int'], const=True),
            method('Dump', result='void', const=True), method('Hidden', access='private'), method('Gone', deleted=True)]}
        self.assertEqual(alias_instances.member_instantiations(record, ['Dump']).splitlines(), [
            'template IntPolyh_Array<IntPolyh_Edge>::IntPolyh_Array(const int, const int);',
            'template const IntPolyh_Edge & IntPolyh_Array<IntPolyh_Edge>::Value(const int) const;'])

    def test_uninstantiable_members_are_excluded_as_not_callable(self):
        from occtwrap.model import Method, Record
        from occtwrap.policy import Policy, UNINSTANTIABLE_REASON
        from occtwrap.surface import exclusion_class
        name = 'IntPolyh_Array<IntPolyh_Edge>'
        item = Record('IntPolyh_Array', name, 'IntPolyh_ArrayOfEdges.hxx', 'Modeling', storage_complete=True,
                      concrete_template={'uninstantiable_members': ['Dump']})
        dump = Method('Dump', 'CXXMethodDecl', 'void', [], name + '::Dump() const', const=True, native_symbol='?Dump', definition_available=True)
        size = Method('NbItems', 'CXXMethodDecl', 'int', [], name + '::NbItems() const', const=True, native_symbol='?NbItems', definition_available=True)
        item.methods += [dump, size]
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}, [item], [])
        self.assertEqual(policy.method(item, dump).reason, UNINSTANTIABLE_REASON)
        self.assertIsNone(policy.method(item, size).reason)
        self.assertEqual(exclusion_class([{'reason': UNINSTANTIABLE_REASON}]), 'cpp_noncallable')


if __name__ == '__main__':
    unittest.main()

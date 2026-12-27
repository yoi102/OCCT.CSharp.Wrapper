"""Regressions found by real Windows clang++ probes."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.clang_index import AstReader, compiler_flags, context_batches, header_batches, merge_alias, merge_fragments, type_name
from occtwrap.projects import bridge_compile_context
from occtwrap.model import Header, write_json, sha256
from occtwrap.ast_replay import AstReplay


class ClangInputs(unittest.TestCase):
    def test_allocation_functions_are_implicitly_static_without_a_storage_class_token(self):
        reader = AstReader({})
        for name in ('operator new', 'operator new[]', 'operator delete', 'operator delete[]'):
            method = reader.method({'kind': 'CXXMethodDecl', 'name': name, 'type': {'qualType': 'void *(size_t)'}}, 'public', 'Owner')
            self.assertTrue(method.static, name)
        self.assertFalse(reader.method({'kind': 'CXXMethodDecl', 'name': 'operator+', 'type': {'qualType': 'int (int)'}}, 'public', 'Owner').static)

    def test_macro_physical_spelling_location_survives_elision_without_replacing_owner_location(self):
        owner, macro = str(Path('Owner.hxx').resolve()), str(Path('AllocationMacro.hxx').resolve())
        point = {'spellingLoc': {'offset': 32, 'col': 5}, 'expansionLoc': {'file': owner, 'offset': 64, 'col': 3}}
        method = {'kind': 'CXXMethodDecl', 'name': 'operator new', 'loc': point}
        tree = {'kind': 'TranslationUnitDecl', 'inner': [
            {'kind': 'CXXRecordDecl', 'loc': {'file': owner, 'offset': 1},
             'range': {'begin': {'file': macro, 'offset': 2}, 'end': {'offset': 16}}}, method]}
        reader = AstReader({}); reader.prepare_locations(tree)
        self.assertEqual({'file': macro, 'offset': 32, 'col': 5}, reader.spelling_location(point))
        self.assertEqual(owner, reader.source_file(method, None))
        self.assertIsNone(reader.spelling_location({'offset': 1}))

    def test_inaccessible_nested_declarations_are_implementation_evidence_only(self):
        path = Path('Owner.hxx').resolve()
        header = Header(str(path), path.name, 'TKOpenGl', 'Owner', 'Rendering', 'hash')
        tree = {'kind': 'CXXRecordDecl', 'name': 'Owner', 'tagUsed': 'class', 'completeDefinition': True,
                'loc': {'file': str(path)}, 'inner': [
                    {'kind': 'CXXRecordDecl', 'name': 'Axis', 'tagUsed': 'class', 'completeDefinition': True,
                     'inner': [{'kind': 'AccessSpecDecl', 'access': 'public'},
                               {'kind': 'CXXDestructorDecl', 'name': '~Axis', 'mangledName': '?AxisDtor',
                                'type': {'qualType': 'void () noexcept'}}]},
                    {'kind': 'AccessSpecDecl', 'access': 'public'},
                    {'kind': 'CXXRecordDecl', 'name': 'Public', 'tagUsed': 'struct', 'completeDefinition': True}]}
        reader = AstReader({str(path): header}); reader.walk(tree)
        self.assertEqual({'Owner', 'Owner::Public'}, set(reader.records))
        self.assertEqual({'Owner::Axis'}, set(reader.implementation_records))
        axis = reader.implementation_records['Owner::Axis']
        self.assertEqual('private', axis['nested_access'])
        self.assertEqual('Owner', axis['enclosing_type'])
        self.assertEqual('Owner::Axis::~Axis()', axis['methods'][0]['signature'])
        self.assertEqual('public', axis['methods'][0]['access'])
        self.assertEqual('?AxisDtor', axis['methods'][0]['native_symbol'])

    def test_conversion_ref_qualifiers_are_retained_and_rvalue_calls_are_not_lvalue_calls(self):
        reader = AstReader({})
        for suffix in ('const &', '&&'):
            method = reader.method({'kind':'CXXConversionDecl', 'name':'operator bool',
                                    'type':{'qualType':'bool () '+suffix}}, 'public', 'Owner')
            self.assertEqual('&' if suffix.startswith('const') else '&&', method.ref_qualifier)
            self.assertTrue(method.signature.endswith(suffix))
    def test_boolean_enum_constants_are_read_from_evaluated_ast_values(self):
        path = Path('Boolean.hxx').resolve()
        header = Header(str(path), path.name, 'TKernel', 'Enums', 'Foundation', 'hash')
        enum = {'kind': 'EnumDecl', 'name': 'Switch', 'loc': {'file': str(path)},
                'fixedUnderlyingType': {'qualType': 'bool'}, 'scopedEnumTag': 'class',
                'inner': [{'kind': 'EnumConstantDecl', 'name': name,
                           'inner': [{'kind': 'ConstantExpr', 'value': value}]} for name, value in [('Off','false'),('On','true')]]}
        reader = AstReader({str(path): header}); reader.walk(enum)
        self.assertEqual([{'name':'Off','value':0},{'name':'On','value':1}], reader.enums['Switch']['members'])

    def test_nested_enums_keep_public_access_and_template_context(self):
        path = Path('Enums.hxx').resolve()
        header = Header(str(path), path.name, 'TKernel', 'Enums', 'Foundation', 'hash')
        owner = {'kind': 'CXXRecordDecl', 'name': 'Owner', 'tagUsed': 'class', 'completeDefinition': True,
                 'inner': [{'kind': 'EnumDecl', 'name': 'PrivateMode'},
                           {'kind': 'AccessSpecDecl', 'access': 'public'},
                           {'kind': 'EnumDecl', 'name': 'PublicMode'}]}
        tree = {'kind': 'TranslationUnitDecl', 'loc': {'file': str(path)}, 'inner': [
            owner, {'kind': 'ClassTemplateDecl', 'name': 'TemplateOwner', 'inner': [{**owner, 'name': 'TemplateOwner'}]}]}
        reader = AstReader({str(path): header})
        reader.walk(tree)
        self.assertEqual({'Owner::PublicMode', 'TemplateOwner::PublicMode'}, set(reader.enums))
        self.assertTrue(reader.enums['Owner::PublicMode']['nested'])
        self.assertFalse(reader.enums['Owner::PublicMode']['template'])
        self.assertTrue(reader.enums['TemplateOwner::PublicMode']['template'])

    def test_short_enum_spelling_resolves_to_the_nearest_ast_declaration(self):
        from occtwrap.type_names import TypeNames, normalize_index_types
        names = TypeNames([{'name': 'Mode', 'type': 'int'}], ['Owner::Mode', 'Other::Mode'])
        self.assertEqual('const Owner::Mode &', names.resolve('const Mode &', 'Owner'))
        self.assertEqual('int', names.resolve('Mode', 'Unrelated'))
        record = {'qualified_name': 'Owner', 'methods': [{'result': 'Mode', 'parameters': [{'type': 'const Mode &'}]}]}
        index = {'records': [record], 'enums': [{'name': 'Owner::Mode'}]}
        normalized = normalize_index_types(index)
        self.assertEqual('Owner::Mode', normalized['records'][0]['methods'][0]['result'])
        self.assertEqual('const Owner::Mode &', normalized['records'][0]['methods'][0]['parameters'][0]['type'])

    def test_private_using_and_nested_names_preserve_native_hiding(self):
        path = Path('Derived.hxx').resolve()
        header = Header(str(path), path.name, 'TKV3d', 'V3d', 'Visualization', 'hash')
        tree = {'kind': 'CXXRecordDecl', 'name': 'Derived', 'tagUsed': 'class', 'completeDefinition': True,
                'loc': {'file': str(path)}, 'inner': [
                    {'kind': 'UsingDecl', 'name': 'Base::Hidden'},
                    {'kind': 'AccessSpecDecl', 'access': 'public'},
                    {'kind': 'UsingDecl', 'name': 'Base::Exposed'},
                    {'kind': 'EnumDecl', 'name': 'DisplayMode', 'inner': [{'kind': 'EnumConstantDecl', 'name': 'Mode'}]}]}
        reader = AstReader({str(path): header});reader.walk(tree)
        self.assertEqual(['Base::Exposed'], reader.records['Derived'].public_using)
        self.assertEqual(['DisplayMode', 'Exposed', 'Hidden', 'Mode'], reader.records['Derived'].hidden_names)

    def test_anonymous_namespace_does_not_merge_with_public_types_or_aliases(self):
        path = Path('Internal.hxx').resolve()
        header = Header(str(path), path.name, 'TKMath', 'Math', 'Foundation', 'hash')
        record = {'kind': 'CXXRecordDecl', 'name': 'Helper', 'tagUsed': 'struct', 'completeDefinition': True}
        tree = {'kind': 'TranslationUnitDecl', 'inner': [
            {'id': 'internal', 'kind': 'NamespaceDecl', 'loc': {'file': str(path)}, 'inner': [
                record, {'kind': 'TypeAliasDecl', 'name': 'Scalar', 'type': {'qualType': 'int'}},
                {'kind': 'EnumDecl', 'name': 'Kind'},
                {'kind': 'FunctionDecl', 'name': 'Work', 'type': {'qualType': 'void ()'}}]},
            {**record, 'name': 'OutOfLine', 'parentDeclContextId': 'internal', 'loc': {'offset': 30}},
            {**record, 'loc': {'file': str(path)}}]}
        reader = AstReader({str(path): header});reader.walk(tree)
        self.assertEqual({'Helper'}, set(reader.records))
        self.assertEqual({}, reader.aliases)
        self.assertEqual({}, reader.enums)
        self.assertEqual({}, reader.scopes)
        self.assertEqual(5, len(reader.excluded_declarations))
        self.assertTrue(all('Internal.hxx::(anonymous namespace)::' in row['identity']
                            for row in reader.excluded_declarations))

    def test_out_of_line_nested_record_uses_decl_context_and_ignores_local_types(self):
        path = Path('Views.hxx').resolve()
        header = Header(str(path), path.name, 'TKBRep', 'BRepGraph', 'Topology', 'hash')
        tree = {'kind': 'TranslationUnitDecl', 'inner': [
            {'id': 'owner', 'kind': 'CXXRecordDecl', 'name': 'Graph', 'tagUsed': 'struct',
             'loc': {'file': str(path)}, 'completeDefinition': True,
             'inner': [{'id': 'view-decl', 'kind': 'CXXRecordDecl', 'name': 'View'}]},
            {'id': 'view-def', 'kind': 'CXXRecordDecl', 'name': 'View', 'completeDefinition': True,
             'parentDeclContextId': 'owner', 'loc': {'offset': 30}},
            {'kind': 'CXXMethodDecl', 'name': 'Run', 'parentDeclContextId': 'owner',
             'inner': [{'kind': 'CompoundStmt', 'inner': [{'kind': 'CXXRecordDecl', 'name': 'Local', 'completeDefinition': True}]}]}]}
        reader = AstReader({str(path): header});reader.walk(tree)
        self.assertEqual({'Graph', 'Graph::View'}, set(reader.records))
        self.assertTrue(reader.records['Graph::View'].nested)

    def test_typedef_names_an_anonymous_enum_without_creating_an_alias_cycle(self):
        from occtwrap.type_names import normalize_index_types
        path = Path('Owner.hxx').resolve()
        header = Header(str(path), path.name, 'TKMath', 'Math', 'Foundation', 'hash')
        tree = {'kind': 'CXXRecordDecl', 'name': 'Owner', 'tagUsed': 'struct', 'completeDefinition': True,
                'loc': {'file': str(path)}, 'inner': [
                    {'id': 'enum-id', 'kind': 'EnumDecl', 'inner': [{'kind': 'EnumConstantDecl', 'name': 'Value'}]},
                    {'kind': 'TypedefDecl', 'name': 'Kind', 'type': {'qualType': 'enum Kind'},
                     'inner': [{'kind': 'EnumType', 'isTagOwned': True, 'decl': {'id': 'enum-id', 'kind': 'EnumDecl', 'name': ''}}]},
                    {'kind': 'CXXMethodDecl', 'name': 'Set', 'type': {'qualType': 'void (Kind)'},
                     'inner': [{'kind': 'ParmVarDecl', 'name': 'kind', 'type': {'qualType': 'enum Kind'}}]}]}
        reader = AstReader({str(path): header}); reader.walk(tree)
        self.assertEqual([{'name': 'Value', 'value': 0}], reader.enums['Owner::Kind']['members'])
        self.assertTrue(reader.enums['Owner::Kind']['nested'])
        self.assertTrue(reader.enums['Owner::Kind']['anonymous_typedef'])
        normalized = normalize_index_types({'records': [reader.records['Owner'].json()],
                                            'aliases': list(reader.aliases.values()), 'enums': list(reader.enums.values())})
        self.assertEqual('Owner::Kind', normalized['records'][0]['methods'][0]['parameters'][0]['type'])

    def test_replayed_ast_checks_the_original_command_and_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original, previous, current = (root / name for name in ('original', 'previous', 'current'))
            for path in (original, previous, current):
                path.mkdir()
            config = {'install_root': 'install', 'compile_commands': 'build/compile_commands.json'}
            header = Header(str(original/'Point.hxx'), 'Point.hxx', 'TKernel', 'gp', 'Foundation', 'headerhash')
            first = original/'bindings/translation-units/key'
            second = previous/'bindings/translation-units/key'
            target = current/'bindings/translation-units/key'
            for path in (first, second, target):
                path.mkdir(parents=True)
                (path/'index.cxx').write_text('#include "Point.hxx"\n')
            (first/'ast.json.gz').write_bytes(b'lossless-test-fixture')
            (second/'ast.json.gz').write_bytes((first/'ast.json.gz').read_bytes())
            (second/'diagnostics.log').write_text('')
            command = ['clang', '-I'+str(original/'install'), str(first/'index.cxx')]
            raw = {'exit_code': 0, 'command': command, 'cwd': str(original), 'ast': 'ast.json.gz',
                   'headers': [header.__dict__], 'ast_sha256': sha256(first/'ast.json.gz')}
            write_json(first/'command.json', raw)
            saved = {'exit_code': 0, 'originating_record': str(first/'command.json'),
                     'originating_record_sha256': sha256(first/'command.json'), 'originating_command': raw,
                     'headers': [header.__dict__], 'ast': 'ast.json.gz', 'ast_sha256': raw['ast_sha256']}
            write_json(second/'command.json', saved)
            replay = AstReplay.__new__(AstReplay)
            replay.workspace, replay.config, replay.bindings = current, config, previous/'bindings'
            replay.origins = {original: config}
            arguments = ['clang', '-I'+str(current/'install'), str(target/'index.cxx')]
            self.assertTrue(replay.copy('key', arguments, target/'ast.json.gz', target, [header]))
            self.assertEqual(raw['ast_sha256'], sha256(target/'ast.json.gz'))
            # Downstream probes read the receipt like a fresh index: the verified
            # current-workspace command, never the originating workspace paths.
            receipt = json.loads((target/'command.json').read_text(encoding='utf-8'))
            self.assertEqual(('replayed_ast', arguments), (receipt['status'], receipt['command']))
            self.assertIn('not_executed', receipt['command_semantics'])
            # A replay of that replay still walks provenance to the original Clang record.
            third = root/'third'/'bindings/translation-units/key'
            third.mkdir(parents=True)
            (third/'index.cxx').write_text('#include "Point.hxx"\n')
            replay.bindings = current/'bindings'
            later = ['clang', '-I'+str(root/'third'/'install'), str(third/'index.cxx')]
            replay.workspace = root/'third'
            self.assertTrue(replay.copy('key', later, third/'ast.json.gz', third, [header]))
            replay.workspace, replay.bindings = current, previous/'bindings'
            write_json(first/'command.json', {**raw, 'command': ['untrusted-compiler']})
            with self.assertRaisesRegex(ValueError, 'provenance changed'):
                replay.copy('key', arguments, target/'ast.json.gz', target, [header])

    def test_canonical_printing_does_not_erase_explicit_template_arguments(self):
        self.assertEqual('math_VectorBase<double>', type_name({'type': {
            'qualType': 'math_VectorBase<double>', 'desugaredQualType': 'math_VectorBase<>'}}))
        self.assertEqual('int', type_name({'type': {'qualType': 'Standard_Integer', 'desugaredQualType': 'int'}}))
        self.assertEqual('Container<>', type_name({'type': {'qualType': 'Container<>'}}))

    def test_macro_filename_elision_tracks_spelling_ranges_and_skipped_bodies(self):
        root = Path.cwd()
        macro, user, next_header = (root / name for name in ('Macro.hxx', 'Error.hxx', 'Next.hxx'))
        headers = {str(path.resolve()): Header(str(path), path.name, 'TKernel', 'Standard', 'Foundation', 'hash')
                   for path in (macro, user, next_header)}
        node = {'kind': 'TranslationUnitDecl', 'inner': [
            {'kind': 'CXXRecordDecl', 'name': 'Error', 'completeDefinition': True,
             'loc': {'spellingLoc': {'file': str(user), 'offset': 10}, 'expansionLoc': {'offset': 2}},
             'range': {'begin': {'spellingLoc': {'file': str(macro), 'offset': 3},
                                 'expansionLoc': {'file': str(user), 'offset': 2}}},
             'inner': [{'kind': 'CXXMethodDecl', 'name': 'Hidden', 'type': {'qualType': 'void ()'},
                        'inner': [{'kind': 'CompoundStmt', 'range': {'begin': {'file': str(next_header), 'offset': 1}, 'end': {'offset': 3}}}]}]},
            {'kind': 'CXXRecordDecl', 'name': 'Next', 'completeDefinition': True, 'loc': {'offset': 6}}]}
        reader = AstReader(headers)
        reader.walk(node)
        self.assertEqual('Error.hxx', reader.records['Error'].header)
        self.assertEqual('Next.hxx', reader.records['Next'].header)

    def test_instantiated_templates_do_not_create_namespace_level_members(self):
        path = Path('Templates.hxx').resolve()
        header = Header(str(path), path.name, 'TKernel', 'NCollection', 'Foundation', 'hash')
        tree = {'kind': 'TranslationUnitDecl', 'inner': [{'kind': 'ClassTemplateDecl', 'name': 'Box', 'loc': {'file': str(path)}, 'inner': [
            {'kind': 'CXXRecordDecl', 'name': 'Box', 'completeDefinition': True, 'loc': {'offset': 1}},
            {'kind': 'ClassTemplateSpecializationDecl', 'name': 'Box', 'inner': [
                {'kind': 'TypeAliasDecl', 'name': 'element_type', 'type': {'qualType': 'int'}, 'loc': {'offset': 2}},
                {'kind': 'CXXRecordDecl', 'name': 'Node', 'completeDefinition': True, 'loc': {'offset': 3}}]}]}]}
        reader = AstReader({str(path): header})
        reader.walk(tree)
        self.assertEqual(['Box'], list(reader.records))
        self.assertEqual({}, reader.aliases)

    def test_partial_specialization_members_stay_inside_the_excluded_template(self):
        path = Path('Templates.hxx').resolve()
        header = Header(str(path), path.name, 'TKernel', 'NCollection', 'Foundation', 'hash')
        tree = {'kind': 'TranslationUnitDecl', 'inner': [
            {'kind': 'NamespaceDecl', 'name': 'BVH', 'inner': [
                {'kind': 'ClassTemplatePartialSpecializationDecl', 'name': 'Vector',
                 'loc': {'file': str(path)}, 'completeDefinition': True, 'inner': [
                     {'kind': 'TypeAliasDecl', 'name': 'Value', 'type': {'qualType': 'T'}, 'loc': {'offset': 2}},
                     {'kind': 'CXXRecordDecl', 'name': 'Nested', 'completeDefinition': True, 'loc': {'offset': 3}}]}]}]}
        reader = AstReader({str(path): header})
        reader.walk(tree)
        self.assertEqual({}, reader.records)
        self.assertEqual({}, reader.aliases)

    def test_repeated_alias_keeps_all_sites_and_rejects_a_different_target(self):
        aliases = {}
        original = {'name': 'math_Vector', 'type': 'math_VectorBase<double>', 'header': 'math_Vector.hxx',
                    'module': 'Foundation', 'nested': False}
        repeated = {**original, 'header': 'BRepGProp_Gauss.hxx', 'module': 'Modeling'}
        merge_alias(aliases, repeated)
        merge_alias(aliases, original)
        merge_alias(aliases, repeated)
        self.assertEqual('math_Vector.hxx', aliases['math_Vector']['header'])
        self.assertEqual(2, len(aliases['math_Vector']['declarations']))
        reverse = {}
        merge_alias(reverse, original)
        merge_alias(reverse, repeated)
        self.assertEqual(aliases, reverse)
        with self.assertRaisesRegex(ValueError, 'Conflicting AST alias'):
            merge_alias(aliases, {**repeated, 'type': 'math_VectorBase<float>'})

    def test_merge_retains_real_conflict_evidence(self):
        def fragment(header, alias_type):
            return {'header': {'include': header}, 'records': [], 'enums': [], 'scopes': [],
                    'aliases': [{'name': 'Alias', 'type': alias_type, 'header': header,
                                 'module': 'Foundation', 'nested': False}]}
        *_, conflicts = merge_fragments([fragment('B.hxx', 'float'), fragment('A.hxx', 'double')])
        self.assertEqual(1, len(conflicts))
        self.assertEqual('double', conflicts[0]['first']['type'])
        self.assertEqual('float', conflicts[0]['second']['type'])

    def test_batches_include_every_header_once_in_stable_package_order(self):
        headers = [Header(str(i), f"Type{i:03}.hxx", "Toolkit", "P" if i < 40 else "Q", "Foundation", "hash") for i in range(70)]
        batches = header_batches(list(reversed(headers)))
        self.assertEqual([32, 8, 30], [len(batch) for batch in batches])
        self.assertEqual(headers, [header for batch in batches for header in batch])

    def test_empty_ast_template_children_are_not_parameters(self):
        method = AstReader({}).method({"kind": "CXXMethodDecl", "name": "Call", "type": {"qualType": "void (int)"},
                                       "inner": [{}, {"kind": "ParmVarDecl", "name": "value", "type": {"qualType": "int"}}]}, "public", "Object")
        self.assertEqual(["int"], [p.type for p in method.parameters])

    def test_clang_gnu_driver_receives_explicit_sdk_roots(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = root / "compile_commands.json"
            database.write_text(json.dumps([{"file": "TKernel/Standard.cxx", "arguments": ["cl.exe", "/DNOMINMAX", "/c", "Standard.cxx"]}]))
            with patch.dict("os.environ", {"INCLUDE": "C:/SDK with spaces/include;C:/VC/include"}):
                flags = compiler_flags(database, root, True)
            self.assertNotIn("-imsvc", flags)
            self.assertIn("-isystem", flags)
            self.assertIn("C:/SDK with spaces/include", flags)

    def test_toolkit_specific_macros_and_external_headers_are_not_taken_from_tkernel(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = root / 'compile_commands.json'
            database.write_text(json.dumps([
                {'file': 'src/TKernel/Standard.cxx', 'arguments': ['cl.exe', '/DNOMINMAX', '/DTKernel_EXPORTS']},
                {'file': 'src/TKIVtk/IVtk.cxx', 'arguments': ['cl.exe', '/DNOMINMAX', '/DVTK_OPENGL2_BACKEND',
                     '/DTKIVtk_EXPORTS', '-external:IC:/VTK with spaces/include', '/I', 'C:/Tcl/include']}]))
            flags = compiler_flags(database, root, True, 'TKIVtk')
            self.assertIn('-DVTK_OPENGL2_BACKEND', flags)
            self.assertIn('C:/VTK with spaces/include', flags)
            self.assertNotIn('-DTKernel_EXPORTS', flags)
            with self.assertRaisesRegex(ValueError, 'no actual compilation context'):
                compiler_flags(database, root, True, 'TKMissing')
            context = bridge_compile_context(['TKIVtk'], {'TKIVtk': flags})
            self.assertIn('VTK_OPENGL2_BACKEND', context['definitions'])
            self.assertNotIn('TKIVtk_EXPORTS', context['definitions'])
            self.assertIn('C:/VTK with spaces/include', context['include_directories'])

    def test_traits_group_by_header_compilation_context_and_fail_on_unknown_owner(self):
        rows = [{'header': 'A.hxx'}, {'header': 'B.hxx'}, {'header': 'C.hxx'}]
        contexts = {'A.hxx': ['-DHAVE_OPENGL'], 'B.hxx': ['-DVTK_OPENGL2_BACKEND'], 'C.hxx': ['-DHAVE_OPENGL']}
        batches = context_batches(rows, [], contexts)
        self.assertEqual([(['A.hxx', 'C.hxx'], ['-DHAVE_OPENGL']),
                          (['B.hxx'], ['-DVTK_OPENGL2_BACKEND'])],
                         [([row['header'] for row in batch], flags) for batch, flags in batches])
        with self.assertRaises(KeyError):
            context_batches([{'header': 'Unknown.hxx'}], [], contexts)
        with self.assertRaisesRegex(ValueError, 'Conflicting Toolkit header macro'):
            bridge_compile_context(['A', 'B'], {'A': ['-DMODE=1'], 'B': ['-DMODE=2']})

    def test_same_package_name_cannot_merge_different_toolkit_flags(self):
        headers = [Header('A', 'A.hxx', 'TKOpenGl', 'OpenGl', 'Rendering', 'a'),
                   Header('B', 'B.hxx', 'TKOpenGles', 'OpenGl', 'Rendering', 'b')]
        self.assertEqual([1, 1], [len(batch) for batch in header_batches(headers)])

    def test_shared_backend_source_uses_actual_object_target_not_source_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);database=root/'compile_commands.json'
            gles={'file':'src/TKOpenGl/OpenGl/Shared.cxx','output':'src/TKOpenGles/CMakeFiles/TKOpenGles.dir/Shared.obj',
                  'arguments':['cl.exe','/DHAVE_GLES2','/c','Shared.cxx']}
            desktop={'file':gles['file'],'output':'src/TKOpenGl/CMakeFiles/TKOpenGl.dir/Shared.obj',
                     'arguments':['cl.exe','/DHAVE_OPENGL','/c','Shared.cxx']}
            write_json(database,[gles,desktop])
            self.assertIn('-DHAVE_GLES2',compiler_flags(database,root,True,'TKOpenGles'))
            self.assertIn('-DHAVE_OPENGL',compiler_flags(database,root,True,'TKOpenGl'))
            write_json(database,[gles])
            with self.assertRaisesRegex(ValueError,'no actual compilation context'):
                compiler_flags(database,root,True,'TKOpenGl')


if __name__ == "__main__":
    unittest.main()

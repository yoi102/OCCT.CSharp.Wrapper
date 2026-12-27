from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'generator'))
from occtwrap import support_bases, exception_storage
from occtwrap.clang_index import AstReader
from occtwrap.model import Header, Record, Method, Parameter, Field, read_json, write_json, sha256
from occtwrap.emit import emit
from occtwrap.policy import Policy
from occtwrap.class_evidence import summarize
from occtwrap.projects import emit_native_plan


class ExceptionSupport(unittest.TestCase):
    def fixture(self, root):
        include = root/'include'
        include.mkdir()
        for name in ('exception', 'vcruntime_exception.h'): (include/name).write_text(name)
        clang = root/'clang'
        clang.write_text('fixture compiler identity')
        flags = ['-std=c++17', '-isystem', str(include)]
        ast = {'kind': 'CXXRecordDecl', 'name': 'exception', 'completeDefinition': True,
               'tagUsed': 'class', 'loc': {'file': str(include/'vcruntime_exception.h')}, 'inner': []}
        write_json(root/'ast.json', ast)
        (root/'source.cxx').write_text(support_bases.PROBE_SOURCE)
        write_json(root/'command.json', {'exit_code': 0, 'command': [str(clang), *flags, str(root/'source.cxx')]})
        write_json(root/'semantic.json', {'status': 'canonical_returns_observed', 'records': {'std::exception': 'std::exception'},
                                         'results': {}, 'fields': {}})
        traits = dict(default_constructible=True, copyable=True, public_destructor=True, heap_deletable=True,
                      copy_assignable=True, nothrow_destructible=True)
        write_json(root/'traits.json', {'status': 'clang_traits_observed_not_swig_generated', 'types': {'std::exception': traits}})
        header = Header(str(include/'vcruntime_exception.h'), 'exception', 'toolchain_support', 'MSVC', 'Foundation', sha256(include/'vcruntime_exception.h'))
        record = AstReader({}).read_record(ast, ('std',), header.path, False, False, header).json()
        record.update(traits, traits_measured=True, support_kind='inheritance_base')
        bundle = {'kind': 'std_exception_inheritance_base', 'record': record, 'toolchain_fingerprint': 'fixture',
            'headers': [{'path': str(include/name), 'sha256': sha256(include/name)} for name in ('exception', 'vcruntime_exception.h')],
            **{name: {'path': str(root/(file+'.json')), 'sha256': sha256(root/(file+'.json'))}
               for name, file in [('ast','ast'), ('command','command'), ('semantic','semantic'), ('traits','traits')]}}
        config = {'rid': 'win-x64', 'standard_exception_support': True, 'production_toolchain': {'fingerprint': 'fixture', 'identity': {'tools': {
            'clang': {'sha256': sha256(clang)}, 'sdk_roots': {'msvc': {'files': [
                {'path': 'include/'+name, 'sha256': sha256(include/name)} for name in ('exception', 'vcruntime_exception.h')]}}}}}}
        index = {'records': [Record('Standard_Failure', 'Standard_Failure', 'Standard_Failure.hxx', 'Foundation', bases=['std::exception']).json()],
                 'toolkit_flags': {'TKernel': flags}, 'external_support_bases': [bundle]}
        return index, config

    def test_actual_external_base_is_reconstructed_without_touching_occt_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            index, config = self.fixture(Path(directory))
            original = deepcopy(index)
            result = support_bases.qualify(index, config)
            self.assertEqual('std::exception', result[0]['qualified_name'])
            self.assertEqual(original, index)
            code = '\n'.join(support_bases.emit(Record.from_json(result[0])))
            self.assertIn('~exception() { (void)$self; }', code)
            self.assertNotIn('delete', code)
            self.assertNotIn('what(', code)

    def test_header_compiler_ast_semantics_traits_and_source_drift_are_rejected(self):
        for drift in ('header', 'compiler', 'ast', 'semantic', 'traits', 'source', 'flags', 'OCCT-insertion'):
            with self.subTest(drift=drift), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                index, config = self.fixture(root)
                target = {'header': root/'include/exception', 'compiler': root/'clang', 'ast': root/'ast.json',
                    'semantic': root/'semantic.json', 'traits': root/'traits.json', 'source': root/'source.cxx'}.get(drift)
                if target: target.write_text('changed')
                elif drift == 'flags': index['toolkit_flags']['TKernel'] = ['-isystem', str(root/'include')]
                else: index['records'].append(deepcopy(index['external_support_bases'][0]['record']))
                with self.assertRaises((ValueError, KeyError, json.JSONDecodeError)):
                    support_bases.qualify(index, config)

    def test_storage_contract_requires_original_sources_runtime_and_all_family_traits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            recipe = read_json(ROOT/'generator/config/exception-storage.json')
            hashes = {}
            for row in recipe['sources']:
                (root/row['file']).write_text('fixture')
                hashes[str(root/row['file'])] = row['sha256']
            index = {'external_support_bases': [{}], 'records': [
                Record('Standard_Failure', 'Standard_Failure', 'Standard_Failure.hxx', 'Foundation',
                       bases=['std::exception'], storage_bases=['std::exception'], storage_complete=True,
                       storage_fields=[Field(name, spelling, canonical_type=spelling) for name, spelling in recipe['storage_fields']['Standard_Failure'].items()],
                       traits_measured=True, nothrow_destructible=True).json(),
                Record('Derived', 'Derived', 'Derived.hxx', 'Geometry', bases=['Standard_Failure'],
                       storage_bases=['Standard_Failure'], storage_complete=True,
                       traits_measured=True, nothrow_destructible=True).json()]}
            discovery = {'headers': [{'include': 'Standard_Failure.hxx', 'path': str(root/'Standard_Failure.hxx')}]}
            config = {'standard_exception_support': True, 'production_toolchain': {'identity': {'tools': {
                'swig_library': {'files': [{'path': 'swig.swg', 'sha256': recipe['swig_runtime']['sha256']}]}}}}}
            with patch.object(exception_storage, 'sha256', side_effect=lambda path: hashes[str(path)]):
                self.assertEqual(2, len(exception_storage.qualify(index, discovery, config)))
                for drift in ('source', 'runtime', 'destructor', 'traits', 'storage', 'storage-base', 'incomplete'):
                    bad, settings = deepcopy(index), deepcopy(config)
                    if drift == 'source': hashes[str(root/'Standard_Failure.cxx')] = 'changed'
                    elif drift == 'runtime': settings['production_toolchain']['identity']['tools']['swig_library']['files'] = []
                    elif drift == 'destructor': bad['records'][1]['nothrow_destructible'] = False
                    elif drift == 'traits': bad['records'][1]['traits_measured'] = False
                    elif drift == 'storage': bad['records'][1]['storage_fields'] = [Field('borrowed', 'char *', canonical_type='char *').__dict__]
                    elif drift == 'storage-base': bad['records'][1]['storage_bases'] = ['OtherBase']
                    else: bad['records'][1]['storage_complete'] = False
                    with self.subTest(drift=drift), self.assertRaises(ValueError):
                        exception_storage.qualify(bad, discovery, settings)
                    hashes[str(root/'Standard_Failure.cxx')] = recipe['sources'][1]['sha256']

    def test_guarded_constructors_assignments_outputs_and_external_support_accounting(self):
        failure = Record('Standard_Failure', 'Standard_Failure', 'Standard_Failure.hxx', 'Foundation',
            bases=['std::exception'], default_constructible=True, nothrow_destructible=True,
            methods=[Method('Standard_Failure', 'CXXConstructorDecl', '', [], 'Standard_Failure::Standard_Failure()'),
                     Method('operator=', 'CXXMethodDecl', 'Standard_Failure &', [Parameter('other','const Standard_Failure &')],
                            'Standard_Failure::operator=(const Standard_Failure &)')])
        support = Record('exception', 'std::exception', 'exception', 'Foundation', support_kind='inheritance_base')
        config = read_json(ROOT/'generator/config/production.json')
        config.update(type_owner_overrides={}, concrete_template_types=[], concrete_template_member_types=[],
                      exception_cstring_returns=False,
                      exact_native_type_queries=False,  # No Standard_Transient root in this bounded index; see test_native_type_queries.
                      modules=[m for m in config['modules'] if m['name'] == 'Foundation'])
        config.pop('required_surface')
        index = {'status': 'indexed_not_generated_or_compiled', 'records': [failure.json()], 'aliases': [], 'enums': [], 'scopes': []}
        contract = [{'type': 'Standard_Failure', 'module': 'Foundation'}]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # The bounded Standard_Failure declares no ExceptionType; origin admission is covered by test_native_type_queries.
            with patch('occtwrap.emit.qualify_support_bases', return_value=[support.json()]), patch('occtwrap.emit.qualify_exception_storage', return_value=contract), \
                    patch('occtwrap.emit.qualify_exception_origin', return_value=None):
                plan = emit(ROOT, config, {'modules': config['modules'], 'headers': []}, index, root/'inputs')
            self.assertEqual(1, plan['coverage']['candidate_classes'])
            self.assertEqual(2, plan['coverage']['candidate_public_members'])
            self.assertEqual(2, plan['coverage']['emitted_members'])
            self.assertEqual(1, len(index['records']))
            self.assertTrue(all(m['exception_storage_guard'] for m in plan['members']))
            code = (root/'inputs/interfaces/Foundation.i').read_text()
            for token in ('SwigValueWrapper<::Standard_Failure>', 'LockedExceptionValue<::Standard_Failure>',
                          'OCCT_EXCEPTION_CONSTRUCTOR_EXCEPTION', 'OCCT_EXCEPTION_DESTRUCTOR_EXCEPTION',
                          'OCCT_EXCEPTION_AUTO_EXCEPTION', 'ExceptionStorageGuard exceptionStorageGuard,',
                          'ExceptionStorageGuard exceptionStorageGuard;', '%feature("valuewrapper") Standard_Failure;'):
                self.assertIn(token, code)
            self.assertNotIn('new std::exception', code)
            for name in ('Standard_Failure', 'std_exception'):
                cs = root/'generated/csharp/Foundation'
                cs.mkdir(parents=True, exist_ok=True)
                (cs/(name+'.cs')).write_text('public class '+name+' {}')
            classes = summarize(plan, plan['coverage'], root/'generated', 'OCCT')
            self.assertEqual(1, classes['totals']['generated_classes'])
            self.assertEqual(['std::exception'], [r['native_type'] for r in classes['external_support_classes']])
            emit_native_plan(root/'plan.cmake', plan, {'headers': []})
            self.assertEqual(1, (root/'plan.cmake').read_text().count('BindingExceptionStorage.cxx'))

    def test_external_base_has_no_owning_value_api_and_reference_actions_are_guarded(self):
        support = Record('exception', 'std::exception', 'exception', 'Foundation', support_kind='inheritance_base')
        failure = Record('Standard_Failure', 'Standard_Failure', 'Standard_Failure.hxx', 'Foundation', bases=['std::exception'])
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}, [support, failure], [])
        policy.exception_storage_types = {'Standard_Failure', 'std::exception'}
        self.assertIsNotNone(policy.type_reason('std::exception', parameter=True))
        self.assertIsNotNone(policy.type_reason('std::exception'))
        self.assertIsNone(policy.type_reason('const std::exception &', parameter=True))
        binding = policy.method(None, Method('Use', 'FunctionDecl', 'void', [Parameter('error','const Standard_Failure &')], 'Use(const Standard_Failure &)'))
        self.assertTrue(binding.exception_storage)


if __name__ == '__main__': unittest.main()

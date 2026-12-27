from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.clang_index import AstReader
from occtwrap.concrete_templates import extract, selected_recipes, valid_subject, qualify, conversion_sources
from occtwrap.model import Header, Record, sha256, write_json
from occtwrap.nested_records import concrete_alias, lower
from occtwrap.policy import references
from occtwrap.policy import BindingMethod
from occtwrap.model import Method, Parameter
from occtwrap.emit import _forward


class ConcreteTemplates(unittest.TestCase):
    def fixture(self, root):
        header = root/'Vec.hxx'
        header.write_text('template<class T> class Vec { T v[2]; };')
        source = Header(str(header), 'Vec.hxx', 'TKernel', 'NCollection', 'Foundation', sha256(header))
        row = {'type': 'Vec<int>', 'template': 'Vec', 'element': 'int', 'extent': 2, 'field': 'v',
               'header': 'Vec.hxx', 'header_sha256': source.sha256, 'semantics': 'trivial_owned_scalar_array'}
        primary = {'kind': 'ClassTemplateDecl', 'name': 'Vec', 'loc': {'file': str(header)}, 'inner': [
            {'id': 'primary', 'kind': 'CXXRecordDecl', 'name': 'Vec', 'completeDefinition': True, 'loc': {'file': str(header)}}]}
        instance = {'kind': 'ClassTemplateSpecializationDecl', 'name': 'Vec', 'completeDefinition': True,
                    'TemplateInstantiationPattern': 'primary', 'loc': {'file': str(root/'instantiate.cxx')},
                    'definitionData': {'isTriviallyCopyable': True, 'isStandardLayout': True, 'dtor': {'trivial': True}},
                    'inner': [{'kind': 'TemplateArgument', 'type': {'qualType': 'int'}}, {'kind': 'AccessSpecDecl', 'access': 'public'},
                              {'kind': 'CXXMethodDecl', 'name': 'x', 'type': {'qualType': 'int () const'},
                               'mangledName': 'x-symbol', 'inner': [{'kind': 'CompoundStmt'}]},
                              {'kind': 'FriendDecl', 'inner': [{'kind': 'FunctionDecl', 'name': 'operator+',
                               'type': {'qualType': 'Vec<int> (const Vec<int> &, const Vec<int> &)'}, 'inner': [
                                   {'kind': 'ParmVarDecl', 'name': 'a', 'type': {'qualType': 'const Vec<int> &'}},
                                   {'kind': 'ParmVarDecl', 'name': 'b', 'type': {'qualType': 'const Vec<int> &'}}]}]},
                              {'kind': 'AccessSpecDecl', 'access': 'private'},
                              {'kind': 'FieldDecl', 'name': 'v', 'type': {'qualType': 'int[2]'}}]}
        return row, source, primary, instance

    def test_explicit_instance_keeps_native_identity_and_friend_declarations(self):
        with tempfile.TemporaryDirectory() as tmp:
            row, header, primary, instance = self.fixture(Path(tmp))
            result = extract(json.dumps(primary)+json.dumps(instance), row, header)
            record = result['records'][0]
            self.assertEqual('Vec<int>', record['qualified_name'])
            self.assertFalse(record['nested'] or record['template'])
            self.assertEqual('Vec<int>::x() const', record['methods'][0]['signature'])
            self.assertTrue(record['methods'][0]['definition_available'])
            friend = result['scopes'][0]['methods'][0]
            self.assertEqual('::operator+(const Vec<int> &,const Vec<int> &)', friend['signature'])
            self.assertFalse(friend['definition_available'])
            reader = AstReader({str(Path(header.path).resolve()): header})
            reader.walk(instance)
            self.assertEqual({}, reader.records)  # Ordinary use-site AST remains inadmissible.

    def test_use_site_or_unrelated_primary_and_changed_storage_are_rejected(self):
        for change in ('pattern', 'primary_file', 'argument', 'pointer', 'duplicate', 'nested_use_site'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                row, header, primary, instance = self.fixture(root)
                nodes = [primary, instance]
                if change == 'pattern':
                    instance['TemplateInstantiationPattern'] = 'unrelated'
                elif change == 'primary_file':
                    primary['inner'][0]['loc']['file'] = str(root/'Other.hxx')
                elif change == 'argument':
                    instance['inner'][0]['type']['qualType'] = 'double'
                elif change == 'pointer':
                    instance['inner'][-1]['type']['qualType'] = 'int *[2]'
                elif change == 'duplicate':
                    nodes.append(deepcopy(instance))
                else:
                    primary['inner'].append(instance)
                    nodes.pop()
                with self.assertRaises(ValueError):
                    extract(''.join(json.dumps(node) for node in nodes), row, header)

    def test_default_arguments_follow_actual_instantiation_pattern_not_a_method_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            row, header, primary, instance = self.fixture(Path(tmp))
            original = {'id': 'method-pattern', 'kind': 'CXXMethodDecl', 'name': 'Dump', 'type': {'qualType': 'void (int) const'},
                        'inner': [{'kind': 'ParmVarDecl', 'name': 'depth', 'type': {'qualType': 'int'}, 'init': 'c'}]}
            primary['inner'][0]['inner'] = [original]
            specialization = deepcopy(original)
            specialization.pop('id')
            specialization['inner'][0].pop('init')
            specialization['TemplateInstantiationPattern'] = 'method-pattern'
            instance['inner'].insert(2, specialization)
            result = extract(json.dumps(primary)+json.dumps(instance), row, header)
            method = next(method for method in result['records'][0]['methods'] if method['name'] == 'Dump')
            self.assertEqual('<native-default>', method['parameters'][0]['default'])
            original.update(kind='CXXConstructorDecl', name='Vec<T>')
            specialization.update(kind='CXXConstructorDecl', name='Vec')
            result = extract(json.dumps(primary)+json.dumps(instance), row, header)
            constructor = next(method for method in result['records'][0]['methods'] if method['kind'] == 'CXXConstructorDecl')
            self.assertEqual('<native-default>', constructor['parameters'][0]['default'])
            specialization['TemplateInstantiationPattern'] = 'unrelated-method'
            with self.assertRaises(ValueError):
                extract(json.dumps(primary)+json.dumps(instance), row, header)

    def alias_fixture(self, root, scope='', spelling='Vec<int>'):
        """An alias instance: the probe alias links the specialization by declaration ID."""
        from occtwrap import alias_instances
        row, header, primary, instance = self.fixture(root)
        template = scope + 'Vec'
        row = {'type': template + '<int>', 'template': template, 'header': 'Vec.hxx', 'semantics': alias_instances.SEMANTICS}
        instance['id'] = 'instance'
        link = {'kind': 'TypeAliasDecl', 'name': alias_instances.probe_alias(row), 'inner': [
            {'kind': 'RecordType', 'decl': {'id': 'instance', 'kind': 'ClassTemplateSpecializationDecl'}}]}
        return row, header, primary, instance, link

    def test_nested_alias_instance_finds_members_by_the_printed_injected_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            row, header, primary, instance, link = self.alias_fixture(Path(tmp), 'Owner::')
            original = {'id': 'method-pattern', 'kind': 'CXXMethodDecl', 'name': 'operator==', 'type': {'qualType': 'bool (const Vec<T> &) const'},
                        'inner': [{'kind': 'ParmVarDecl', 'name': 'other', 'type': {'qualType': 'const Vec<T> &'}}]}
            primary['inner'][0]['inner'] = [original]
            specialization = deepcopy(original) | {'TemplateInstantiationPattern': 'method-pattern',
                                                   'type': {'qualType': 'bool (const Vec<int> &) const'}}
            specialization.pop('id')
            specialization['inner'][0]['type'] = {'qualType': 'const Vec<int> &'}
            instance['inner'].insert(2, specialization)
            record = extract(''.join(json.dumps(node) for node in (primary, instance, link)), row, header)['records'][0]
            method = next(method for method in record['methods'] if method['name'] == 'operator==')
            self.assertEqual('const Owner::Vec<int> &', method['parameters'][0]['type'])
            self.assertEqual('Owner::Vec<int>::operator==(const Owner::Vec<int> &) const', method['signature'])

    def test_alias_instance_of_a_partial_specialization_uses_that_definition_and_header(self):
        from occtwrap import alias_instances
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row, header, primary, instance, link = self.alias_fixture(root)
            other = root/'Partial.hxx'
            other.write_text('template<class T> class Vec<T> {};')
            special = {'id': 'partial', 'kind': 'ClassTemplatePartialSpecializationDecl', 'name': 'Vec', 'completeDefinition': True,
                       'loc': {'file': str(other)}}
            instance['TemplateInstantiationPattern'] = 'partial'
            raw = ''.join(json.dumps(node) for node in (primary, special, instance, link))
            own = Header(str(other), 'Partial.hxx', 'TKernel', 'NCollection', 'Foundation', sha256(other))
            installed = {str(Path(item.path).resolve()): item for item in (header, own)}
            self.assertEqual('Partial.hxx', alias_instances.primary_header(raw, row, installed).include)
            self.assertEqual('Vec<int>', extract(raw, row, own)['records'][0]['qualified_name'])
            with self.assertRaises(ValueError):
                extract(raw, row, header)

    def test_concrete_types_are_explicit_and_safe_trait_subjects(self):
        with tempfile.TemporaryDirectory() as tmp:
            row, _, _, _ = self.fixture(Path(tmp))
            config = {'rid': 'win-x64', 'inline_template_contracts': [row], 'concrete_template_types': [row['type']]}
            self.assertEqual([row], selected_recipes(config))
            for names in (['Vec<double>'], ['Vec<int>', 'Vec<int>'], 'Vec<int>', ['Vec<int>;evil']):
                with self.subTest(names=names), self.assertRaises(ValueError):
                    selected_recipes({**config, 'concrete_template_types': names})
            subject = {'qualified_name': 'Vec<int>', 'concrete_template': {'template': 'Vec', 'element': 'int'}}
            self.assertTrue(valid_subject(subject))
            for name in ('Vec<double>', 'Vec<int>;evil', 'Vec<int*>'):
                self.assertFalse(valid_subject({**subject, 'qualified_name': name}))

    def test_dependencies_and_native_alias_preserve_concrete_ownership(self):
        names = {'Vec', 'Vec<int>', 'Vec<double>', 'Outer::Value'}
        self.assertEqual({'Vec<int>'}, references('const Vec<int> &', names))
        self.assertEqual({'Vec<int>', 'Outer::Value'}, references('Map<Outer::Value, Vec<int>>', names))
        self.assertEqual({'Vec<double>'}, references('opencascade::handle<Vec<double>>', names))
        record = Record('Vec', 'Vec<int>', 'Vec.hxx', 'Foundation', concrete_template={'template': 'Vec', 'element': 'int'})
        text = lower(['%{', '// OCCTWRAPPER_NESTED_NATIVE_ALIASES', '%}', '%rename(Vec_int_) Vec<int>;',
                      'class '+concrete_alias('Vec<int>')+' { public: Vec<int> Copy(); };'], {'Vec<int>': record}, ['Vec.hxx'])
        self.assertIn('using '+concrete_alias('Vec<int>')+' = ::Vec<int>;', text)
        self.assertIn('%rename(Vec_int_) '+concrete_alias('Vec<int>')+';', text)
        self.assertNotIn('OCCTNested_', text)

    def test_hidden_friend_forwarder_uses_adl_without_qualifying_global_operator(self):
        parameters = [Parameter('a', 'const Vec<int> &'), Parameter('b', 'const Vec<int> &')]
        method = Method('operator+', 'FunctionDecl', 'Vec<int>', parameters, '::operator+(const Vec<int> &,const Vec<int> &)',
                        static=True, friend_owner='Vec<int>')
        text = _forward(Record('Functions', '', '', 'Foundation'), BindingMethod(method, 'Vec<int>', parameters), parameters, 'OperatorAdd')
        self.assertIn('return operator+(a, b);', text)
        self.assertNotIn('::operator+', text)

    def test_qualification_reparses_declarations_not_just_evidence_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row, header, primary, instance = self.fixture(root)
            ast, command = root/'ast.jsons', root/'command.json'
            ast.write_text(json.dumps(primary)+json.dumps(instance))
            write_json(command, {'exit_code': 0, 'ast_sha256': sha256(ast)})
            fragment = extract(ast.read_text(), row, header)
            record = fragment['records'][0]
            record.update(traits_measured=True, concrete_template={'template': 'Vec', 'element': 'int', 'header_sha256': header.sha256,
                'ast_path': str(ast), 'ast_sha256': sha256(ast), 'command_path': str(command), 'command_sha256': sha256(command),
                'primary_header_path': header.path})
            config = {'rid': 'win-x64', 'inline_template_contracts': [row], 'concrete_template_types': [row['type']]}
            discovery = {'headers': [header.__dict__]}
            index = {'records': [record], 'scopes': fragment['scopes']}
            self.assertEqual('Vec<int>', qualify(index, discovery, config)[0]['type'])
            with self.assertRaises(ValueError):
                qualify({'records': [record]}, discovery, config)
            changed = deepcopy(record)
            changed['methods'][0]['result'] = 'void *'
            with self.assertRaises(ValueError):
                qualify({**index, 'records': [changed]}, discovery, config)
            # Rehashing a pointer AST and both receipts cannot hide the changed declaration.
            instance['inner'][-1]['type']['qualType'] = 'int *[2]'
            ast.write_text(json.dumps(primary)+json.dumps(instance))
            write_json(command, {'exit_code': 0, 'ast_sha256': sha256(ast)})
            record['concrete_template'].update(ast_sha256=sha256(ast), command_sha256=sha256(command))
            with self.assertRaises(ValueError):
                qualify(index, discovery, config)

    def conversion_fixture(self, root):
        row, header, primary, instance = self.fixture(root)
        source = {**row, 'type': 'Vec<double>', 'element': 'double'}
        original = {'id': 'conversion-pattern', 'kind': 'CXXConstructorDecl', 'name': 'Vec<T>',
                    'type': {'qualType': 'void (const Vec<U> &) noexcept'},
                    'inner': [{'kind': 'ParmVarDecl', 'name': 'other', 'type': {'qualType': 'const Vec<U> &'}}]}
        original_template = {'kind': 'FunctionTemplateDecl', 'name': 'Vec<T>', 'inner': [
            {'kind': 'TemplateTypeParmDecl', 'name': 'U'}, original]}
        primary['inner'][0]['inner'] = [original_template]
        generic = deepcopy(original)
        generic.pop('id')
        generic['name'] = 'Vec'
        specialization = {'kind': 'CXXConstructorDecl', 'name': 'Vec',
                          'TemplateInstantiationPattern': 'conversion-pattern', 'mangledName': 'actual-conversion-symbol',
                          'type': {'qualType': 'void (const Vec<double> &) noexcept'}, 'inner': [
                              {'kind': 'TemplateArgument', 'type': {'qualType': 'double'}},
                              {'kind': 'ParmVarDecl', 'name': 'other', 'type': {'qualType': 'const Vec<double> &'}},
                              {'kind': 'CompoundStmt'}]}
        instantiated_template = {'kind': 'FunctionTemplateDecl', 'name': 'Vec', 'inner': [
            {'kind': 'TemplateTypeParmDecl', 'name': 'U'}, generic, specialization]}
        instance['inner'].insert(2, instantiated_template)
        return row, source, header, primary, instance, specialization

    def test_conversion_instantiation_is_separate_from_its_unbounded_primary(self):
        with tempfile.TemporaryDirectory() as tmp:
            row, source, header, primary, instance, _ = self.conversion_fixture(Path(tmp))
            raw = json.dumps(primary) + json.dumps(instance)
            ordinary = extract(raw, row, header)['records'][0]['methods']
            self.assertFalse(any(method['template_specialization'] for method in ordinary))
            converted = extract(raw, row, header, [source])['records'][0]['methods']
            self.assertEqual(1, sum(method['template'] for method in converted))
            actual = next(method for method in converted if method['template_specialization'])
            self.assertEqual('Vec<int>::Vec(const Vec<double> &)', actual['signature'])
            self.assertEqual('Vec<int>::Vec(const Vec<U> &)', actual['template_specialization']['original_signature'])
            self.assertEqual('actual-conversion-symbol', actual['native_symbol'])
            self.assertTrue(actual['definition_available'])

    def test_conversion_requires_actual_pattern_body_arguments_and_complete_selection(self):
        for change in ('pattern', 'argument', 'parameter', 'symbol', 'body', 'duplicate', 'missing', 'family', 'access'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                row, source, header, primary, instance, specialization = self.conversion_fixture(Path(tmp))
                if change == 'pattern': specialization['TemplateInstantiationPattern'] = 'unrelated'
                elif change == 'argument': specialization['inner'][0]['type']['qualType'] = 'float'
                elif change == 'parameter': specialization['inner'][1]['type']['qualType'] = 'const Vec<float> &'
                elif change == 'symbol': specialization.pop('mangledName')
                elif change == 'body': specialization['inner'].pop()
                elif change == 'duplicate': instance['inner'][2]['inner'].append(deepcopy(specialization))
                elif change == 'missing': instance['inner'][2]['inner'].remove(specialization)
                elif change == 'family': source.update(type='Other<double>', template='Other')
                else: instance['inner'].insert(2, {'kind': 'AccessSpecDecl', 'access': 'private'})
                with self.assertRaises(ValueError):
                    extract(json.dumps(primary) + json.dumps(instance), row, header, [source])

    def test_conversion_sources_are_closed_over_explicit_reviewed_same_family_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            row, source, _, _, _, _ = self.conversion_fixture(Path(tmp))
            config = {'rid': 'win-x64', 'inline_template_contracts': [row, source],
                      'concrete_template_types': [row['type'], source['type']]}
            self.assertEqual([], conversion_sources(row, config))
            self.assertEqual([source], conversion_sources(row, {**config, 'enable_concrete_template_conversions': True}))
            self.assertEqual([], conversion_sources(row, {**config, 'enable_concrete_template_conversions': True,
                                                         'concrete_template_types': [row['type']]}))


if __name__ == '__main__':
    unittest.main()

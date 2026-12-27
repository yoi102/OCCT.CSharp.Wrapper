from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.model import Record, Method, Parameter, Field, sha256
from occtwrap.collection_iterators import declaration
from occtwrap.document_cursors import FIELDS, DEPENDENCIES, qualify, guards
from occtwrap.owned_iterators import native_traits, required_headers, accessor
from occtwrap.style_values import native_traits as style_traits
from occtwrap.policy import Policy, BindingMethod


class DocumentCursors(unittest.TestCase):
    def fixture(self, root):
        recipes, records, headers, files = [], [], [], []
        for name, fields in FIELDS.items():
            methods = [Method(name, 'CXXConstructorDecl', '', [Parameter('label', 'const TDF_Label &')],
                              name + '::Ctor', native_symbol='?Ctor', linkage='installed_native_export'),
                       Method('Next', 'CXXMethodDecl', 'void', [], name + '::Next',
                              native_symbol='?Next', linkage='installed_native_export')]
            record = Record(name, name, name + '.hxx', 'OCAF', methods=methods, storage_complete=True,
                            storage_fields=[Field(key, value, canonical_type=value) for key, value in fields.items()],
                            traits_measured=True, copyable=True, copy_assignable=True, nothrow_destructible=True)
            sources = []
            for extension in ('.hxx', '.cxx', *(['.lxx'] if name != 'TDF_AttributeIterator' else [])):
                path = root / (name + extension)
                path.write_text('reviewed ' + path.name)
                files.append(path.name)
                sources.append({'file': path.name, 'sha256': sha256(path)})
            headers.append({'include': record.header, 'path': str(root / record.header),
                            'sha256': sha256(root / record.header), 'package': 'P'})
            checks = [{'signature': methods[0].signature, 'native_symbol': '?Ctor',
                       'role': 'document_cursor_checks', 'check': 'nonnull_label'}]
            if name == 'TDF_ChildIterator':
                checks.append({'signature': methods[1].signature, 'native_symbol': '?Next',
                               'role': 'document_cursor_checks', 'check': 'current_child'})
            recipes.append({'type': name, 'module': 'OCAF', 'header': record.header,
                            'header_sha256': headers[-1]['sha256'], 'sources': sources, 'fields': fields.copy(),
                            'declarations': sorted((declaration(m) for m in record.json()['methods']), key=lambda m: m['signature']),
                            'guards': checks})
            records.append(record.json())
        dependencies = []
        for name in sorted(DEPENDENCIES):
            path = root / name
            path.write_text('reviewed ' + name)
            files.append(name)
            header = path.stem + '.hxx'
            dependencies.append({'header': header, 'file': name, 'sha256': sha256(path)})
            if name.endswith('.hxx'):
                headers.append({'include': name, 'path': str(path), 'sha256': sha256(path), 'package': 'P'})
        records.append(Record('TDF_Attribute', 'TDF_Attribute', 'TDF_Attribute.hxx', 'OCAF', storage_complete=True,
                              storage_fields=[Field('myNext', 'Handle', canonical_type='opencascade::handle<TDF_Attribute>')]).json())
        (root / 'FILES.cmake').write_text('set(OCCT_P_FILES ' + ' '.join(files) + ')')
        return {'records': records}, {'headers': headers}, {'rid': 'win-x64', 'document_cursor_values': True,
                    'document_cursor_manifest': {'dependencies': dependencies, 'win-x64': recipes}}

    def test_complete_family_and_dependency_changes_fail_closed(self):
        for change in ('none', 'header', 'inline', 'dependency', 'omit-dependency', 'field', 'trait', 'base',
                       'method', 'guard', 'symbol', 'family', 'chain-type'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                index, discovery, config = self.fixture(root)
                before = deepcopy(index)
                recipe = config['document_cursor_manifest']['win-x64'][0]
                if change == 'header': (root / recipe['header']).write_text('changed')
                elif change == 'inline': (root / 'TDF_ChildIterator.lxx').write_text('changed')
                elif change == 'dependency': (root / 'TDF_LabelNode.cxx').write_text('changed')
                elif change == 'omit-dependency': config['document_cursor_manifest']['dependencies'].pop()
                elif change == 'field': index['records'][0]['storage_fields'][0]['canonical_type'] = 'void *'
                elif change == 'trait': index['records'][0]['copy_assignable'] = False
                elif change == 'base': index['records'][0]['storage_bases'] = ['Hidden']
                elif change == 'method': index['records'][0]['methods'].pop()
                elif change == 'guard': recipe['guards'].pop()
                elif change == 'symbol': recipe['guards'][0]['native_symbol'] = '?Wrong'
                elif change == 'family': config['document_cursor_manifest']['win-x64'].pop()
                elif change == 'chain-type': index['records'][-1]['storage_fields'][0]['canonical_type'] = 'TDF_Attribute *'
                if change == 'none':
                    self.assertEqual(3, len(qualify(index, discovery, config)))
                    self.assertEqual(before, index)
                else:
                    with self.assertRaises(ValueError): qualify(index, discovery, config)

    def test_chain_pins_follow_actual_storage_without_advancing_native_cursor(self):
        with tempfile.TemporaryDirectory() as directory:
            index, discovery, config = self.fixture(Path(directory))
            rows = qualify(index, discovery, config)
            code = '\n'.join(native_traits(rows, [row['header'] for row in rows]))
            self.assertIn('return Policy::Acquire(value.Value());', code)
            self.assertIn('Policy::Acquire(' + accessor('TDF_ChildIDIterator', 'myItr', 'value'), code)
            self.assertIn('OwnersForIdentity(&value).owners', code)
            self.assertIn('visited.insert(attribute.get()).second', code)
            self.assertIn(accessor('TDF_Attribute', 'myNext', '*attribute'), code)
            self.assertIn('Policy::AcquireAttribute(item)', code)
            self.assertNotIn('.Next()', code)
            self.assertNotIn('.Initialize(', code)
            self.assertIn('inline decltype(auto)', code)  # top-level const on raw pointer member readers
            self.assertIn('return (value.*BindingMember(', code)

    def test_only_native_unsafe_label_input_and_child_increment_are_guarded(self):
        with tempfile.TemporaryDirectory() as directory:
            index, discovery, config = self.fixture(Path(directory))
            rows = qualify(index, discovery, config)
            self.assertEqual([2, 1, 1], [len(row['guards']) for row in rows])
            record = Record.from_json(index['records'][0])
            for rule in rows[0]['guards']:
                method = next(method for method in record.methods if method.signature == rule['signature'])
                code = guards(BindingMethod(method, method.result, method.parameters, iterator_guard=rule), record, method.parameters)
                self.assertIn('label.IsNull()' if rule['check'] == 'nonnull_label' else '!$self->More()', code)
                self.assertNotIn('Next()', code)

    def test_cross_module_and_style_owners_have_one_child_specialization(self):
        with tempfile.TemporaryDirectory() as directory:
            index, discovery, config = self.fixture(Path(directory))
            rows = qualify(index, discovery, config)
            self.assertEqual({'TDF_ChildIDIterator.hxx', 'TDF_ChildIterator.hxx'}, required_headers(rows, ['TDF_ChildIDIterator.hxx']))
            style = {'type': 'XCAFPrs_DocumentNode', 'header': 'Node.hxx', 'fields': {'ChildIter': 'TDF_ChildIterator'},
                     'attribute_fields': [], 'owner_fields': ['ChildIter']}
            code = '\n'.join(native_traits(rows, [r['header'] for r in rows]) +
                             style_traits([style], ['Node.hxx'], document_cursor_traits=True))
            self.assertEqual(1, code.count('struct OCCTBinding::ValueOwnerTraits<TDF_ChildIterator>'))

    def test_raw_pointer_inputs_and_results_remain_unapproved(self):
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'},
                         'retained_value_owners': {}, 'qualified_owned_iterators': set(FIELDS)}, [], [])
        self.assertIsNotNone(policy.type_reason('TDF_LabelNode *', parameter=True))
        self.assertIsNotNone(policy.type_reason('const TDF_Attribute *'))


if __name__ == '__main__': unittest.main()

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.collection_iterators import qualify, declaration, validate_check, guards
from occtwrap.owned_iterators import native_traits
from occtwrap.model import Record, Method, Parameter, Field, sha256
from occtwrap.policy import BindingMethod
from occtwrap.emit import _value


class CollectionIterators(unittest.TestCase):
    def fixture(self, root):
        header, source, inline = (root / ('OwnedIterator' + suffix) for suffix in ('.hxx', '.cxx', '.lxx'))
        for path in (header, source, inline):
            path.write_text('reviewed owned storage and operations ' + path.suffix)
        (root / 'FILES.cmake').write_text('set(OCCT_P_FILES OwnedIterator.hxx OwnedIterator.cxx OwnedIterator.lxx)')
        methods = [Method('OwnedIterator', 'CXXConstructorDecl', '', [Parameter('input', 'const opencascade::handle<Owner> &')],
                          'OwnedIterator::OwnedIterator(const opencascade::handle<Owner> &)', native_symbol='?Ctor', linkage='installed_native_export'),
                   Method('Next', 'CXXMethodDecl', 'void', [], 'OwnedIterator::Next()', native_symbol='?Next', linkage='installed_native_export')]
        record = Record('OwnedIterator', 'OwnedIterator', header.name, 'Modeling', methods=methods,
                        traits_measured=True, copy_assignable=True, nothrow_destructible=True, storage_complete=True,
                        storage_fields=[Field('current', 'int', canonical_type='int'),
                                        Field('items', 'Items', canonical_type='NCollection_IndexedMap<opencascade::handle<Owner>>')])
        recipe = {'type': record.qualified_name, 'module': record.module, 'header': header.name,
                  'header_sha256': sha256(header), 'sources': [{'file': path.name, 'sha256': sha256(path)} for path in (header, source, inline)],
                  'fields': {field.name: field.canonical_type for field in record.storage_fields},
                  'declarations': sorted((declaration(row) for row in record.json()['methods']), key=lambda row: row['signature']),
                  'guards': [{'signature': methods[0].signature, 'native_symbol': '?Ctor', 'role': 'owned_collection_checks',
                              'checks': [{'role': 'nonnull_parameter', 'parameter': 0}]},
                             {'signature': methods[1].signature, 'native_symbol': '?Next', 'role': 'owned_collection_checks',
                              'checks': [{'role': 'int_max', 'field': 'current'}]}]}
        index = {'records': [record.json(), Record('Owner', 'Owner', '', 'Modeling', transient=True).json()]}
        discovery = {'headers': [{'include': header.name, 'path': str(header), 'sha256': sha256(header), 'package': 'P'}]}
        config = {'rid': 'win-x64', 'collection_iterator_contracts': [recipe], 'retained_value_owners': {'OwnedIterator': 'qualified'}}
        return record, index, discovery, config

    def test_owned_collections_are_read_without_starting_or_advancing_the_cursor(self):
        with tempfile.TemporaryDirectory() as directory:
            record, index, discovery, config = self.fixture(Path(directory))
            original = deepcopy(index)
            rows = qualify(index, discovery, config)
            self.assertEqual(['items'], rows[0]['owner_fields'])
            code = '\n'.join(native_traits(rows, [record.header]))
            self.assertIn('NCollection_IndexedMap<opencascade::handle<Owner>>', code)
            self.assertIn('Policy::Acquire(', code)
            for action in ('.Start(', '.More(', '.Next(', '.Value(', 'reinterpret_cast', 'offsetof'):
                self.assertNotIn(action, code)
            self.assertEqual(original, index)
            bindings = [BindingMethod(method, method.result, method.parameters, iterator_guard=guard)
                        for method, guard in zip(record.methods, rows[0]['guards'])]
            wrapper = '\n'.join(_value(record, bindings, config, [], 'OCCTBinding::DefaultOwnerPolicy'))
            self.assertLess(wrapper.index('input.IsNull()'), wrapper.index('new OwnedIterator(input)'))
            self.assertIn('Iterator cursor overflow', wrapper)
            self.assertIn('TrackProxy<OwnedIterator', wrapper)

    def test_changed_sources_storage_or_unreviewed_callable_cannot_enter(self):
        for mutation in ('header', 'source', 'inline', 'raw', 'reference', 'borrowed-cursor', 'element', 'trait', 'base',
                         'extra-method', 'changed-callable', 'unknown-check', 'parameter', 'guard-type', 'duplicate'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                _, index, discovery, config = self.fixture(Path(directory))
                row, recipe = index['records'][0], config['collection_iterator_contracts'][0]
                if mutation in ('header', 'source', 'inline'):
                    suffix = {'header': '.hxx', 'source': '.cxx', 'inline': '.lxx'}[mutation]
                    (Path(directory) / ('OwnedIterator' + suffix)).write_text('changed')
                elif mutation in ('raw', 'reference', 'borrowed-cursor', 'element'):
                    value = {'raw': 'Owner *', 'reference': 'opencascade::handle<Owner> &',
                             'borrowed-cursor': 'NCollection_TListIterator<opencascade::handle<Owner>>',
                             'element': 'NCollection_IndexedMap<int>'}[mutation]
                    row['storage_fields'][1]['canonical_type'] = recipe['fields']['items'] = value
                    config['owned_storage_contracts'] = []
                elif mutation == 'trait': row['copyable'] = False
                elif mutation == 'base': row['storage_bases'] = ['ExternalContainer']
                elif mutation == 'extra-method': row['methods'].append({**row['methods'][1], 'signature': 'OwnedIterator::Borrow()', 'name': 'Borrow'})
                elif mutation == 'changed-callable': row['methods'][1]['parameters'] = [{'name': 'pointer', 'type': 'void *', 'default': None}]
                elif mutation == 'unknown-check': recipe['guards'][1]['checks'][0]['role'] = 'unchecked'
                elif mutation == 'parameter': recipe['guards'][0]['checks'][0]['parameter'] = 1
                elif mutation == 'guard-type': recipe['guards'][1]['checks'][0]['field'] = 'items'
                elif mutation == 'duplicate': recipe['guards'].append(deepcopy(recipe['guards'][0]))
                with self.assertRaises(ValueError):
                    qualify(index, discovery, config)

    def test_a_rehashed_recipe_source_cannot_override_the_original_header_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            _, index, discovery, config = self.fixture(Path(directory))
            header = Path(discovery['headers'][0]['path'])
            header.write_text('different native declaration')
            config['collection_iterator_contracts'][0]['sources'][0]['sha256'] = sha256(header)
            with self.assertRaises(ValueError):
                qualify(index, discovery, config)

    def test_peer_cursor_and_alias_checks_inspect_the_actual_peer_without_consuming_it(self):
        method = {'parameters': [{'type': 'OwnedIterator &'}]}
        fields = {'cursor': 'opencascade::handle<Interface_IntVal>', 'items': 'opencascade::handle<NCollection_HSequence<opencascade::handle<Owner>>>'}
        checks = [{'role': 'nonnull_field', 'field': 'cursor', 'parameter': 0},
                  {'role': 'nonnull_items', 'field': 'items', 'parameter': 0},
                  {'role': 'distinct_lists', 'field': 'items', 'parameter': 0}]
        for check in checks:
            validate_check(check, method, fields, 'OwnedIterator')
        record = Record('OwnedIterator', 'OwnedIterator', '', 'Modeling')
        binding = BindingMethod(Method('Merge', 'CXXMethodDecl', 'void', [], 'OwnedIterator::Merge()'), 'void', [],
                                iterator_guard={'checks': checks})
        code = guards(binding, record, [Parameter('other', 'OwnedIterator &')])
        self.assertIn('(other).IsNull()', code)
        self.assertIn('(other)->Length()', code)
        self.assertIn('Aliased iterator merge', code)
        for action in ('other.Start()', 'other.More()', 'other.Next()', 'other.Value()'):
            self.assertNotIn(action, code)
        with self.assertRaises(ValueError):
            validate_check(checks[0], {'parameters': [{'type': 'DifferentIterator &'}]}, fields, 'OwnedIterator')

    def test_range_extent_checks_widen_before_the_original_int_subtraction(self):
        record = Record('OwnedIterator', 'OwnedIterator', '', 'Modeling')
        binding = BindingMethod(Method('Extent', 'CXXMethodDecl', 'int', [], 'OwnedIterator::Extent()'), 'int', [],
                                iterator_guard={'checks': [{'role': 'range_extent', 'lower': 'lower', 'upper': 'upper'}]})
        code = guards(binding, record, [])
        self.assertEqual(2, code.count('static_cast<long long>'))
        self.assertIn('bindingDifference < (std::numeric_limits<int>::min)()', code)
        self.assertIn('bindingDifference >= (std::numeric_limits<int>::max)()', code)
        self.assertIn('!= 0', code)


if __name__ == '__main__':
    unittest.main()

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record, Method, Parameter, Field, sha256
from occtwrap.owned_iterators import qualify, native_traits, guards
from occtwrap.policy import Policy
from occtwrap.emit import _value


class OwnedIterators(unittest.TestCase):
    def fixture(self, root):
        header, source = root/'OwnedIterator.hxx', root/'OwnedIterator.cxx'
        header.write_text('reviewed owning iterator storage')
        source.write_text('reviewed iterator operations')
        (root/'FILES.cmake').write_text('set(OCCT_P_FILES OwnedIterator.hxx OwnedIterator.cxx)')
        method = Method('Next', 'CXXMethodDecl', 'void', [], 'OwnedIterator::Next()',
                        native_symbol='?NextOwned', linkage='installed_native_export')
        record = Record('OwnedIterator', 'OwnedIterator', header.name, 'DataExchange', methods=[method],
                        traits_measured=True, copy_assignable=True, nothrow_destructible=True,
                        storage_complete=True, storage_fields=[Field('cursor', 'int', canonical_type='int'),
                            Field('list', 'opencascade::handle<Owner>', canonical_type='opencascade::handle<Owner>')])
        recipe = {'type': record.qualified_name, 'module': record.module, 'header': header.name,
                  'header_sha256': sha256(header), 'source': source.name, 'source_sha256': sha256(source),
                  'fields': {f.name: f.canonical_type for f in record.storage_fields},
                  'guards': [{'signature': method.signature, 'native_symbol': method.native_symbol,
                              'field': 'cursor', 'role': 'integer_increment'}]}
        config = {'owned_iterator_values': True, 'owned_iterator_contracts': [recipe], 'rid': 'win-x64',
                  'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}
        discovery = {'headers': [{'include': header.name, 'path': str(header), 'sha256': sha256(header), 'package': 'P'}]}
        index = {'records': [record.json()]}
        return record, index, discovery, config

    def test_only_qualified_owning_storage_bypasses_iterator_exclusion_and_collects_without_actions(self):
        with tempfile.TemporaryDirectory() as directory:
            record, index, discovery, config = self.fixture(Path(directory))
            before = deepcopy(index)
            rows = qualify(index, discovery, config)
            policy = Policy(config, [record], [])
            self.assertIn(record.qualified_name, policy.excluded_types)
            config.update(qualified_owned_iterators={record.qualified_name}, retained_value_owners={record.qualified_name: 'reviewed'})
            policy = Policy(config, [record], [])
            self.assertNotIn(record.qualified_name, policy.excluded_types)
            policy.iterator_guards[(record.qualified_name, record.methods[0].signature)] = rows[0]['guards'][0]
            binding = policy.method(record, record.methods[0])
            code = '\n'.join(_value(record, [binding], config, [], 'OCCTBinding::DefaultOwnerPolicy'))
            traits = '\n'.join(native_traits(rows, [record.header]))
            self.assertIn('Iterator cursor overflow', code)
            self.assertIn('OCCTBinding::TrackProxy<OwnedIterator,', code)
            self.assertIn('OCCTBinding::DeleteProxy($self)', code)
            self.assertIn('bindingOwnerGuard', code)
            self.assertIn('template struct FieldAccess<', traits)
            self.assertIn('Policy::Acquire(', traits)
            self.assertNotIn('.Content(', traits)
            self.assertNotIn('.Start(', traits)
            self.assertNotIn('offsetof', traits)
            self.assertEqual(before, index)

    def test_source_storage_access_and_guard_drift_fail_closed(self):
        for mutation in ('header', 'source', 'raw', 'base', 'copy', 'incomplete', 'field-type', 'symbol', 'private', 'guard-field', 'guard-kind', 'duplicate'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                _, index, discovery, config = self.fixture(Path(directory))
                record, recipe = index['records'][0], config['owned_iterator_contracts'][0]
                if mutation == 'header': Path(discovery['headers'][0]['path']).write_text('changed')
                elif mutation == 'source': (Path(directory)/recipe['source']).write_text('changed')
                elif mutation == 'raw': record['storage_fields'][1]['canonical_type'] = 'Owner*'
                elif mutation == 'base': record['storage_bases'] = ['BorrowedIterator']
                elif mutation == 'copy': record['copyable'] = False
                elif mutation == 'incomplete': record['storage_complete'] = False
                elif mutation == 'field-type': record['storage_fields'][0]['canonical_type'] = 'unsigned int'
                elif mutation == 'symbol': record['methods'][0]['native_symbol'] = '?Other'
                elif mutation == 'private': record['methods'][0]['access'] = 'private'
                elif mutation == 'guard-field': recipe['guards'][0]['field'] = 'list'
                elif mutation == 'guard-kind': recipe['guards'][0]['role'] = 'unchecked_custom'
                elif mutation == 'duplicate': recipe['guards'].append(deepcopy(recipe['guards'][0]))
                with self.assertRaises(ValueError): qualify(index, discovery, config)

    def test_state_guards_do_not_start_or_consume_native_iteration(self):
        record = Record('OwnedIterator', 'OwnedIterator', '', 'DataExchange')
        method = Method('Value', 'CXXMethodDecl', 'int', [], 'OwnedIterator::Value()')
        from occtwrap.policy import BindingMethod
        for role in ('cursor_value', 'cursor_increment', 'integer_increment', 'nonnull_items'):
            binding = BindingMethod(method, 'int', [], iterator_guard={'role': role, 'field': 'cursor'})
            body = guards(binding, record, [])
            self.assertNotIn('More()', body)
            self.assertNotIn('Start()', body)
            self.assertNotIn('Content()', body)
            self.assertNotIn('Next()', body)


if __name__ == '__main__': unittest.main()

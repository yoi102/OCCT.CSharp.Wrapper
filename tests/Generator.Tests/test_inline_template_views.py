from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.inline_template_views import qualify
from occtwrap.model import Record, Method, sha256
from occtwrap.policy import Policy
from occtwrap.overloads import select


class InlineTemplateViews(unittest.TestCase):
    def fixture(self, root):
        header = root/'Vec.hxx'
        header.write_text('template<class T> class Vec { T v[2]; };')
        family = {'template': 'Vec', 'module': 'Foundation', 'header': 'Vec.hxx', 'header_sha256': sha256(header),
                  'field': 'v', 'extent': 2, 'mutable_references': {'x': 0, 'y': 1}}
        storage = {'type': 'Vec<int>', 'template': 'Vec', 'header': 'Vec.hxx', 'header_sha256': sha256(header),
                   'field': 'v', 'extent': 2, 'element': 'int', 'semantics': 'trivial_owned_scalar_array'}
        methods = []
        for name, constant, kind, result in [('GetData', True, 'CXXMethodDecl', 'const int *'),
                ('ChangeData', False, 'CXXMethodDecl', 'int *'), ('operator const int *', True, 'CXXConversionDecl', 'const int *'),
                ('operator int *', False, 'CXXConversionDecl', 'int *'), ('x', False, 'CXXMethodDecl', 'int &'),
                ('y', False, 'CXXMethodDecl', 'int &'), ('x', True, 'CXXMethodDecl', 'int'), ('y', True, 'CXXMethodDecl', 'int')]:
            methods.append(Method(name, kind, result, [], 'Vec<int>::'+name+'()'+(' const' if constant else ''), const=constant,
                                  native_symbol='symbol-'+name+str(constant), definition_available=True, linkage='visible_definition'))
        record = Record('Vec', 'Vec<int>', 'Vec.hxx', 'Foundation', methods=methods, traits_measured=True,
                        nothrow_destructible=True, concrete_template={'template': 'Vec', 'element': 'int'})
        config = {'rid': 'win-x64', 'enable_inline_template_views': True, 'inline_template_view_contracts': [family],
                  'inline_template_contracts': [storage], 'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}
        discovery = {'headers': [{'path': str(header), 'include': 'Vec.hxx', 'sha256': sha256(header)}]}
        return config, discovery, {'records': [record.json()]}

    def test_reviewed_pointer_and_reference_entry_points_are_all_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            config, discovery, index = self.fixture(Path(tmp))
            rows = qualify(index, discovery, config)
            self.assertEqual(6, len(rows))
            self.assertEqual({'Int32BufferView'}, {row['proxy'] for row in rows})
            self.assertEqual([1, 1, 2, 2, 2, 2], sorted(row['length']['fixed'] for row in rows))
            record = Record.from_json(index['records'][0])
            policy = Policy(config, [record], [])
            policy.buffer_views = {(row['type'], row['signature']): row for row in rows}
            omitted = []
            chosen = select([policy.method(record, method) for method in record.methods], 'Foundation', record.qualified_name, 'win-x64', omitted)
            self.assertEqual([], omitted)
            self.assertEqual({'GetData', 'ChangeData', 'AsReadOnlyBuffer', 'AsMutableBuffer', 'x', 'y', 'xReference', 'yReference'}, {binding.name for binding in chosen})

    def test_unreviewed_member_drift_cannot_become_a_scalar_view(self):
        for change in ('header', 'extent', 'field', 'result', 'kind', 'signature', 'symbol', 'access', 'definition', 'traits', 'reference_index', 'reference_name', 'duplicate'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                config, discovery, index = self.fixture(Path(tmp))
                family = config['inline_template_view_contracts'][0]
                record, method = index['records'][0], index['records'][0]['methods'][0]
                if change == 'header': family['header_sha256'] = '0'*64
                elif change == 'extent': family['extent'] = 3
                elif change == 'field': family['field'] = 'borrowed'
                elif change == 'result': method['result'] = 'const double *'
                elif change == 'kind': method['kind'] = 'CXXConversionDecl'
                elif change == 'signature': method['signature'] = 'Other::GetData() const'
                elif change == 'symbol': method['native_symbol'] = None
                elif change == 'access': method['access'] = 'private'
                elif change == 'definition': method['definition_available'] = False
                elif change == 'traits': record['nothrow_destructible'] = False
                elif change == 'reference_index': family['mutable_references']['x'] = 2
                elif change == 'reference_name': family['mutable_references'] = {'x;evil': 0}
                else: record['methods'].append(deepcopy(method))
                with self.assertRaises(ValueError):
                    qualify(index, discovery, config)

    def test_pointer_shape_never_implicitly_enables_another_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            config, discovery, index = self.fixture(Path(tmp))
            self.assertEqual([], qualify(index, discovery, {**config, 'enable_inline_template_views': False}))
            index['records'][0]['concrete_template']['template'] = 'Other'
            self.assertEqual([], qualify(index, discovery, config))


if __name__ == '__main__':
    unittest.main()

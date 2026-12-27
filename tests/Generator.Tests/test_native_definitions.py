from copy import deepcopy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.native_definitions import qualify, emit_sources
from occtwrap.model import sha256


class NativeDefinitions(unittest.TestCase):
    def test_cross_bridge_export_is_bound_to_one_qualified_definition_and_native_abi_symbol(self):
        for change in (None,'signature','native','link','duplicate'):
            with self.subTest(change=change),tempfile.TemporaryDirectory() as tmp:
                index,discovery,recipe=self.nested_fixture(Path(tmp))
                export={'signature':'Value::Axis::~Axis()','native_symbol':'?Dtor','link_symbol':'?Dtor'}
                recipe['link_exports']=[export]
                if change=='signature':export['signature']='Value::Other()'
                elif change=='native':export['native_symbol']='?Other'
                elif change=='link':export['link_symbol']='?Other'
                elif change=='duplicate':recipe['link_exports'].append(deepcopy(export))
                before=deepcopy(index)
                if change:
                    with self.assertRaisesRegex(ValueError,'Native bridge export'):qualify(index,discovery,'win-x64',[recipe])
                else:
                    rows=qualify(index,discovery,'win-x64',[recipe]);self.assertEqual([export],rows[0]['link_exports'])
                self.assertEqual(before,index)

    def nested_fixture(self, root):
        index, discovery, recipe = self.fixture(root)
        header = root / 'Value.hxx'
        header.write_text('class Value { class Axis { public: ~Axis(); }; public: Value(); ~Value(); };')
        data = b'#include "Value.hxx"\nValue::Axis::~Axis() = default;\n'
        (root / 'Value.cxx').write_bytes(data)
        discovery['headers'][0]['sha256'] = sha256(header)
        index['records'][0].update(traits_measured=True, copyable=True, methods=[
            {'signature': 'Value::Value()', 'kind': 'CXXConstructorDecl', 'native_symbol': '?Ctor',
             'linkage': 'installed_native_export'}])
        index['implementation_records'] = [{'qualified_name': 'Value::Axis', 'enclosing_type': 'Value',
            'nested_access': 'private', 'scope': 'inaccessible_nested_implementation_only',
            'module': 'Topology', 'header': 'Value.hxx', 'methods': [
                {'signature': 'Value::Axis::~Axis()', 'kind': 'CXXDestructorDecl', 'native_symbol': '?Dtor',
                 'access': 'public', 'linkage': 'missing_native_definition'}]}]
        split = data.index(b'\n') + 1
        recipe.update(mode='private_nested_destructor_slices', nested_type='Value::Axis',
            sha256=sha256(root / 'Value.cxx'), header_sha256=sha256(header), public_roots={'Value::Value()': '?Ctor'},
            methods={'Value::Axis::~Axis()': '?Dtor'}, fragments=[
                {'kind': 'preamble', 'begin': 0, 'end': split, 'sha256': hashlib.sha256(data[:split]).hexdigest().upper()},
                {'kind': 'private_nested_destructor', 'begin': split, 'end': len(data),
                 'sha256': hashlib.sha256(data[split:]).hexdigest().upper(), 'signature': 'Value::Axis::~Axis()',
                 'native_symbol': '?Dtor', 'clang_kind': 'CXXDestructorDecl', 'explicitly_defaulted': 'default'}])
        return index, discovery, recipe

    def test_private_nested_destructor_is_not_admitted_as_a_public_type_or_method(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); index, discovery, recipe = self.nested_fixture(root)
            before = deepcopy(index)
            rows = qualify(index, discovery, 'win-x64', [recipe])
            self.assertEqual(before, index)
            self.assertEqual(['Value_closure.cxx'], emit_sources(root / 'output', rows))
            self.assertIn('Value::Axis::~Axis() = default;', (root / 'output/Value_closure.cxx').read_text())

    def test_nested_destructor_requires_exact_private_owner_measured_copy_and_source_kind(self):
        for kind in ('absent', 'enclosing', 'public', 'scope', 'module', 'header', 'copy', 'traits',
                     'export', 'definition', 'method-kind', 'root', 'default', 'fragment-kind'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                index, discovery, recipe = self.nested_fixture(Path(tmp))
                owner = index['records'][0]; nested = index['implementation_records'][0]; method = nested['methods'][0]
                if kind == 'absent': index['implementation_records'] = []
                elif kind == 'enclosing': nested['enclosing_type'] = 'Other'
                elif kind == 'public': nested['nested_access'] = 'public'
                elif kind == 'scope': nested['scope'] = 'public'
                elif kind == 'module': nested['module'] = 'Other'
                elif kind == 'header': nested['header'] = 'Other.hxx'
                elif kind == 'copy': owner['copyable'] = False
                elif kind == 'traits': owner['traits_measured'] = False
                elif kind == 'export': method['linkage'] = 'installed_native_export'
                elif kind == 'definition': method['definition_available'] = True
                elif kind == 'method-kind': method['kind'] = 'CXXMethodDecl'
                elif kind == 'root': owner['methods'][0]['linkage'] = 'visible_definition'
                elif kind == 'default': recipe['fragments'][1]['explicitly_defaulted'] = None
                elif kind == 'fragment-kind': recipe['fragments'][1]['clang_kind'] = 'CXXMethodDecl'
                before = deepcopy(index)
                with self.assertRaises(ValueError): qualify(index, discovery, 'win-x64', [recipe])
                self.assertEqual(before, index)

    def fixture(self, root):
        header, source = root / 'Value.hxx', root / 'Value.cxx'
        header.write_text('struct Value { int Get() const; };')
        source.write_text('#include "Value.hxx"\nint Value::Get() const { return 1; }\n')
        (root / 'FILES.cmake').write_text('set(OCCT_Value_FILES Value.hxx Value.cxx)')
        method = {'signature': 'Value::Get() const', 'native_symbol': '?Get', 'linkage': 'missing_native_definition'}
        index = {'records': [{'qualified_name': 'Value', 'module': 'Topology', 'methods': [method]}]}
        discovery = {'headers': [{'include': header.name, 'path': str(header), 'toolkit': 'TKBRep', 'package': 'Value', 'sha256': sha256(header)}]}
        recipe = {'type': 'Value', 'module': 'Topology', 'toolkit': 'TKBRep', 'header': header.name, 'source': source.name,
                  'sha256': sha256(source), 'reason': 'fixture unexported body', 'methods': {'Value::Get() const': '?Get'}}
        return index, discovery, recipe

    def test_sources_and_declarations_are_qualified_and_copied_without_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index, discovery, recipe = self.fixture(root)
            rows = qualify(index, discovery, 'win-x64', [recipe])
            self.assertEqual('bridge_source_definition', index['records'][0]['methods'][0]['linkage'])
            self.assertEqual('source_qualified_not_compiled', rows[0]['status'])
            self.assertEqual(['Value.cxx'], emit_sources(root / 'generated', rows))
            self.assertEqual((root / 'Value.cxx').read_bytes(), (root / 'generated/Value.cxx').read_bytes())

    def test_listed_alternate_backend_toolkit_is_accepted_and_others_are_rejected(self):
        for owner, alternates, accepted in (('TKOpenGles', ['TKOpenGles'], True), ('TKOpenGles', [], False),
                                            ('TKOther', ['TKOpenGles'], False)):
            with self.subTest(owner=owner, alternates=alternates), tempfile.TemporaryDirectory() as tmp:
                index, discovery, recipe = self.fixture(Path(tmp))
                discovery['headers'][0]['toolkit'] = owner
                recipe['alternate_toolkits'] = alternates
                if accepted:
                    self.assertEqual('source_qualified_not_compiled', qualify(index, discovery, 'win-x64', [recipe])[0]['status'])
                else:
                    with self.assertRaises(ValueError): qualify(index, discovery, 'win-x64', [recipe])

    def test_changed_source_header_manifest_and_symbol_are_rejected(self):
        for kind in ('source', 'header', 'manifest', 'symbol', 'access', 'export', 'definition', 'owner', 'path'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                index, discovery, recipe = self.fixture(root)
                method = index['records'][0]['methods'][0]
                if kind == 'source': (root / 'Value.cxx').write_text('changed')
                elif kind == 'header': (root / 'Value.hxx').write_text('changed')
                elif kind == 'manifest': (root / 'FILES.cmake').write_text('set(OCCT_Value_FILES Value.hxx)')
                elif kind == 'symbol': method['native_symbol'] = '?Different'
                elif kind == 'access': method['access'] = 'private'
                elif kind == 'export': method['linkage'] = 'installed_native_export'
                elif kind == 'definition': method['definition_available'] = True
                elif kind == 'owner': index['records'][0]['module'] = 'Geometry'
                elif kind == 'path': recipe['source'] = '../Value.cxx'
                before = deepcopy(index)
                with self.assertRaises(ValueError): qualify(index, discovery, 'win-x64', [recipe])
                self.assertEqual(before, index)

    def test_duplicate_ownership_never_partially_changes_eligibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            index, discovery, recipe = self.fixture(Path(tmp))
            before = deepcopy(index)
            with self.assertRaisesRegex(ValueError, 'multiple bridge owners'):
                qualify(index, discovery, 'win-x64', [recipe, recipe])
            self.assertEqual(before, index)

    def test_source_drift_after_qualification_prevents_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index, discovery, recipe = self.fixture(root)
            rows = qualify(index, discovery, 'win-x64', [recipe])
            (root / 'Value.cxx').write_text('changed after qualification')
            with self.assertRaisesRegex(ValueError, 'changed between qualification'):
                emit_sources(root / 'generated', rows)

    def test_focused_indexes_do_not_claim_unselected_recipes(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, discovery, recipe = self.fixture(Path(tmp))
            self.assertEqual([], qualify({'records': []}, discovery, 'win-x64', [recipe]))

    def private_fixture(self, root):
        index, discovery, recipe = self.fixture(root)
        header = root / 'Value.hxx'
        header.write_text('struct Value { int Call() const { return Get(); } private: int Get() const; };')
        discovery['headers'][0]['sha256'] = sha256(header)
        index['records'][0]['methods'][0]['access'] = 'private'
        index['records'][0]['methods'].append({'signature': 'Value::Call() const', 'native_symbol': '?Call',
                                               'definition_available': True, 'linkage': 'visible_definition'})
        data = (root / 'Value.cxx').read_bytes()
        end = data.index(b'\n') + 1
        def fragment(kind, begin, end, **fields):
            return {'kind': kind, 'begin': begin, 'end': end,
                    'sha256': hashlib.sha256(data[begin:end]).hexdigest().upper(), **fields}
        recipe.update(mode='private_definition_slices', header_sha256=sha256(header),
                      public_roots={'Value::Call() const': '?Call'}, fragments=[fragment('preamble', 0, end),
                      fragment('private_method', end, len(data), signature='Value::Get() const',
                               native_symbol='?Get', clang_kind='CXXMethodDecl')])
        return index, discovery, recipe

    def test_private_closure_never_widens_api_admission(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index, discovery, recipe = self.private_fixture(root)
            before = deepcopy(index)
            rows = qualify(index, discovery, 'win-x64', [recipe])
            self.assertEqual(before, index)
            self.assertEqual(['Value_closure.cxx'], emit_sources(root / 'output', rows))
            emitted = (root / 'output/Value_closure.cxx').read_text()
            self.assertIn('int Value::Get() const { return 1; }', emitted)
            self.assertIn('#line 2 ', emitted)

    def test_private_recipe_requires_exact_header_roots_access_and_symbols(self):
        for kind in ('header', 'root', 'root-symbol', 'root-private', 'root-export', 'method-public', 'method-export'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                index, discovery, recipe = self.private_fixture(Path(tmp))
                methods = index['records'][0]['methods']
                if kind == 'header': recipe['header_sha256'] = '0' * 64
                elif kind == 'root': recipe['public_roots'] = {}
                elif kind == 'root-symbol': methods[1]['native_symbol'] = '?Other'
                elif kind == 'root-private': methods[1]['access'] = 'private'
                elif kind == 'root-export': methods[1]['linkage'] = 'installed_native_export'
                elif kind == 'method-public': methods[0]['access'] = 'public'
                elif kind == 'method-export': methods[0]['linkage'] = 'installed_native_export'
                before = deepcopy(index)
                with self.assertRaises(ValueError): qualify(index, discovery, 'win-x64', [recipe])
                self.assertEqual(before, index)

    def test_private_range_tampering_and_unqualified_definitions_fail_atomically(self):
        for kind in ('overlap', 'negative', 'oversize', 'bool', 'hash', 'signature', 'symbol', 'kind', 'missing', 'preamble', 'repeat'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                index, discovery, recipe = self.private_fixture(Path(tmp))
                fragment = recipe['fragments'][1]
                if kind == 'overlap': fragment['begin'] = 1
                elif kind == 'negative': fragment['begin'] = -1
                elif kind == 'oversize': fragment['end'] += 1
                elif kind == 'bool': fragment['begin'] = True
                elif kind == 'hash': fragment['sha256'] = '0' * 64
                elif kind == 'signature': fragment['signature'] = 'Value::Other() const'
                elif kind == 'symbol': fragment['native_symbol'] = '?Other'
                elif kind == 'kind': fragment['kind'] = 'exported_method'
                elif kind == 'missing': recipe['fragments'].pop()
                elif kind == 'preamble': recipe['fragments'][0]['begin'] = 1
                elif kind == 'repeat': recipe['fragments'].append(deepcopy(fragment))
                before = deepcopy(index)
                with self.assertRaises(ValueError): qualify(index, discovery, 'win-x64', [recipe])
                self.assertEqual(before, index)

    def test_private_source_drift_is_rechecked_before_emission(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index, discovery, recipe = self.private_fixture(root)
            rows = qualify(index, discovery, 'win-x64', [recipe])
            (root / 'Value.cxx').write_text('changed after qualification')
            with self.assertRaisesRegex(ValueError, 'changed between qualification'):
                emit_sources(root / 'output', rows)

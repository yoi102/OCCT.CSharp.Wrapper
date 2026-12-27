from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.model import Record, Method, Parameter, Field, sha256
from occtwrap.collection_iterators import declaration
from occtwrap.mesh_iterators import qualify, guards
from occtwrap.style_values import qualify as qualify_styles, native_traits as style_traits
from occtwrap.owned_iterators import native_traits, required_headers
from occtwrap.policy import BindingMethod
from occtwrap.emit import _value


class MeshIterators(unittest.TestCase):
    def fixture(self, root, style=False):
        name = 'XCAFPrs_Style' if style else 'RWMesh_VertexIterator'
        header, source = root / (name + '.hxx'), root / (name + '.cxx')
        header.write_text('reviewed native layout')
        source.write_text('reviewed native implementation')
        (root / 'FILES.cmake').write_text(f'set(OCCT_P_FILES {header.name} {source.name})')
        field = Field('myMaterial', 'Handle', canonical_type='opencascade::handle<XCAFDoc_VisMaterial>') if style else Field('myPoint', 'gp_Pnt', canonical_type='gp_Pnt')
        record = Record(name, name, header.name, 'XDE' if style else 'MeshExchange',
                        methods=[Method(name, 'CXXConstructorDecl', '', [], name + '::' + name + '()',
                                        native_symbol='?Ctor', linkage='installed_native_export')],
                        copyable=style, copy_assignable=style, traits_measured=True, nothrow_destructible=True,
                        storage_complete=True, storage_fields=[field])
        recipe = {'type': name, 'header': header.name, 'module': record.module, 'header_sha256': sha256(header),
                  'sources': [{'file': p.name, 'sha256': sha256(p)} for p in (header, source)],
                  'fields': {field.name: field.canonical_type}, 'bases': [], 'abstract': False,
                  'traits': {key: getattr(record, key) for key in ('traits_measured', 'copyable', 'copy_assignable',
                      'public_destructor', 'heap_deletable', 'nothrow_destructible')},
                  'declarations': sorted((declaration(m) for m in record.json()['methods']), key=lambda m: m['signature']),
                  'guards': [], 'owner_fields': [], 'attribute_fields': ['myMaterial'] if style else [],
                  'dependencies': [], 'owner_headers': [], 'copy_factory': None}
        manifest = {'dependencies': [], 'win-x64': [recipe]}
        config = {'rid': 'win-x64', 'mesh_iterator_values': True,
                  ('style_value_manifest' if style else 'mesh_iterator_manifest'): manifest}
        index = {'records': [record.json()]}
        discovery = {'headers': [{'include': header.name, 'path': str(header), 'sha256': sha256(header), 'package': 'P'}]}
        return record, index, discovery, config, recipe

    def test_noncopyable_owning_native_value_has_no_synthetic_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            record, index, discovery, config, _ = self.fixture(Path(directory))
            old = deepcopy(index)
            rows = qualify(index, discovery, config)
            config['retained_value_owners'] = {record.name: 'qualified'}
            binding = BindingMethod(record.methods[0], '', [])
            code = '\n'.join(_value(record, [binding], config, [], 'OCCTBinding::OcafOwnerPolicy'))
            self.assertIn('TrackProxy<RWMesh_VertexIterator', code)
            self.assertIn('DeleteProxy($self)', code)
            self.assertNotIn('const RWMesh_VertexIterator& other', code)
            self.assertEqual(old, index)
            self.assertEqual('owning_mesh_iterator', rows[0]['category'])

    def test_original_sources_full_layout_and_call_inventory_are_required(self):
        for mutation in ('header', 'source', 'raw', 'trait', 'base', 'inventory', 'symbol', 'owner', 'duplicate'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                _, index, discovery, config, recipe = self.fixture(Path(directory))
                row = index['records'][0]
                if mutation == 'header': Path(discovery['headers'][0]['path']).write_text('changed')
                elif mutation == 'source': (Path(directory) / recipe['sources'][1]['file']).write_text('changed')
                elif mutation == 'raw': row['storage_fields'][0]['canonical_type'] = recipe['fields']['myPoint'] = 'gp_Pnt*'
                elif mutation == 'trait': row['copyable'] = True
                elif mutation == 'base': row['bases'] = ['BorrowedIterator']
                elif mutation == 'inventory': row['methods'].append({**row['methods'][0], 'signature': 'Extra()'})
                elif mutation == 'symbol': row['methods'][0]['native_symbol'] = '?Other'
                elif mutation == 'owner': recipe['owner_fields'] = ['myPoint']
                elif mutation == 'duplicate': config['mesh_iterator_manifest']['win-x64'].append(deepcopy(recipe))
                with self.assertRaises(ValueError): qualify(index, discovery, config)

    def test_derived_owners_include_the_actual_base_snapshot(self):
        row = {'type': 'Derived', 'header': 'Derived.hxx', 'fields': {}, 'bases': ['Base']}
        code = '\n'.join(native_traits([row], ['Derived.hxx']))
        self.assertIn('Policy::Acquire(static_cast<const Base&>(value))', code)
        self.assertIn('result.authoritative &= item.authoritative', code)

    def test_cross_module_mesh_arguments_close_base_and_style_owner_traits(self):
        rows = [{'type': 'Base', 'header': 'Base.hxx', 'category': 'owning_mesh_iterator'},
                {'type': 'Derived', 'header': 'Derived.hxx', 'bases': ['Base'], 'category': 'owning_mesh_iterator'}]
        self.assertEqual({'Base.hxx', 'Derived.hxx', 'XCAFPrs_Style.hxx'}, required_headers(rows, ['Derived.hxx']))
        self.assertEqual({'Unrelated.hxx'}, required_headers(rows, ['Unrelated.hxx']))

    def test_abstract_base_is_a_nonowning_inheritance_view(self):
        record = Record('Base', 'Base', '', 'MeshExchange', abstract=True, copyable=False)
        code = '\n'.join(_value(record, [], {'retained_value_owners': {'Base': 'qualified'}}, [], 'OCCTBinding::OcafOwnerPolicy'))
        self.assertIn('~Base() { (void)$self; }', code)
        self.assertNotIn('new Base(', code)
        self.assertNotIn('DeleteProxy($self)', code)

    def test_mesh_guards_preserve_normal_and_uv_native_fallbacks(self):
        record = Record('RWMesh_FaceIterator', 'RWMesh_FaceIterator', '', 'MeshExchange')
        parameter = Parameter('index', 'const int')
        for role in ('current', 'node', 'triangle', 'texcoord', 'normal'):
            binding = BindingMethod(Method('Value', 'CXXMethodDecl', 'void', [], 'Value()'), 'void', [],
                                    iterator_guard={'check': role})
            code = guards(binding, record, [parameter])
            self.assertLess(code.index('More()'), code.index('throw OCCTBinding::GuardNoSuchObject'))
            if role == 'texcoord': self.assertIn('if ($self->HasTexCoords()) { if (index', code)
            if role == 'normal':
                self.assertIn('->HasNormals() || ($self->HasNormals()', code)
                self.assertIn('Face().IsNull()', code)
                self.assertIn('Normal surface was not initialized', code)
            if role == 'triangle': self.assertIn('index < $self->ElemLower()', code)
            self.assertNotIn('->Next()', code)

    def test_style_material_uses_identity_pin_and_checked_owning_proxy(self):
        with tempfile.TemporaryDirectory() as directory:
            record, index, discovery, config, _ = self.fixture(Path(directory), style=True)
            rows = qualify_styles(index, discovery, config)
            traits = '\n'.join(style_traits(rows, [record.header]))
            self.assertIn('walk.Attribute(', traits)
            self.assertIn('Policy::AcquireAttribute(attribute)', traits)
            self.assertIn('OwnersForIdentity(&value).owners', traits)
            self.assertNotIn('walk.Merge(Policy::Acquire(', traits)
            config['retained_value_owners'] = {record.name: 'qualified'}
            code = '\n'.join(_value(record, [], config, [], 'OCCTBinding::OcafOwnerPolicy'))
            self.assertIn('RefreshOwnersOnExit<XCAFPrs_Style', code)
            self.assertIn('TrackProxy<XCAFPrs_Style', code)
            self.assertIn('DeleteProxy($self)', code)

    def test_style_owner_or_source_changes_cannot_be_silently_admitted(self):
        for mutation in ('source', 'layout', 'incomplete', 'owner', 'base', 'copy-factory', 'callable'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                _, index, discovery, config, recipe = self.fixture(Path(directory), style=True)
                row = index['records'][0]
                if mutation == 'source': (Path(directory) / recipe['sources'][1]['file']).write_text('changed')
                elif mutation == 'layout': row['storage_fields'][0]['canonical_type'] = recipe['fields']['myMaterial'] = 'XCAFDoc_VisMaterial*'
                elif mutation == 'incomplete': row['storage_complete'] = False
                elif mutation == 'owner': recipe['attribute_fields'] = []
                elif mutation == 'base': row['storage_bases'] = ['HiddenOwner']
                elif mutation == 'copy-factory': recipe['copy_factory'] = 'OCCTBinding::PresentationStorage::CopyDocumentExplorer'
                elif mutation == 'callable': row['methods'][0]['native_symbol'] = '?Changed'
                with self.assertRaises(ValueError): qualify_styles(index, discovery, config)

    def test_explorer_copy_rebinds_the_root_cursor_before_publication(self):
        row = {'type': 'XCAFPrs_DocumentExplorer', 'header': 'Explorer.hxx',
               'fields': {'myRoots': 'NCollection_Sequence<TDF_Label>', 'myRootIter': 'NCollection_Sequence<TDF_Label>::Iterator'},
               'owner_fields': ['myRoots'], 'attribute_fields': [], 'copy_factory': 'OCCTBinding::PresentationStorage::CopyDocumentExplorer'}
        code = '\n'.join(style_traits([row], ['Explorer.hxx']))
        self.assertIn('std::make_unique<XCAFPrs_DocumentExplorer>(source)', code)
        self.assertIn('original.IsEqual(', code)
        self.assertIn('original.Next(); copied.Next();', code)
        self.assertIn('= copied;', code)
        self.assertLess(code.index('= copied;'), code.index('proxy.release()'))
        self.assertNotIn('source.Next()', code)
        record = Record(row['type'], row['type'], row['header'], 'XDE')
        config = {'retained_value_owners': {record.name: 'qualified'},
                  'qualified_value_copy_factories': {record.name: row['copy_factory']}}
        proxy = '\n'.join(_value(record, [], config, [], 'OCCTBinding::OcafOwnerPolicy'))
        self.assertIn('auto* proxy = OCCTBinding::PresentationStorage::CopyDocumentExplorer(other);', proxy)
        self.assertNotIn('new XCAFPrs_DocumentExplorer(other)', proxy)


if __name__ == '__main__': unittest.main()

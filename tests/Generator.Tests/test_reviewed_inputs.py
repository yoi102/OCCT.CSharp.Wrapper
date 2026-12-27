"""W1/W2/W5 reviewed native inputs and the W4 implicit transient copy factory."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.reviewed_inputs import qualify, WINDOW_HANDLE_POLICY, OPERATION_MASK_POLICY  # noqa: E402
from occtwrap.call_borrowed_transients import qualify_implicit_copies, implicit_copy_factory  # noqa: E402
from occtwrap.emit import _forward  # noqa: E402
from occtwrap.model import Method, Parameter, Record, sha256  # noqa: E402
from occtwrap.policy import Policy  # noqa: E402

WINDOW = 'WNT_Window::WNT_Window(void *const,const Quantity_NameOfColor)'
VIEW = 'V3d_View::SetWindow(const opencascade::handle<Aspect_Window> &,void *const)'


def parameter(name, kind, default=None):
    return {'name': name, 'type': kind, 'default': default}


def method(signature, kind, parameters, symbol):
    return {'name': signature.split('::')[1].split('(')[0], 'kind': kind, 'signature': signature, 'access': 'public',
            'deleted': False, 'template': False, 'variadic': False, 'native_symbol': symbol, 'parameters': parameters}


class ReviewedInputs(unittest.TestCase):
    def fixture(self, root):
        files = {}
        for name in ('WNT_Window.hxx', 'WNT_Window.cxx', 'V3d_View.hxx', 'ShapeProcess.hxx'):
            (root / name).write_text('// ' + name)
            files[name] = sha256(root / name)
        (root / 'FILES.cmake').write_text('set(OCCT_Pkg_FILES WNT_Window.hxx WNT_Window.cxx V3d_View.hxx ShapeProcess.hxx)')
        index = {'records': [
            {'qualified_name': 'WNT_Window', 'module': 'Visualization', 'header': 'WNT_Window.hxx', 'methods': [
                method(WINDOW, 'CXXConstructorDecl', [parameter('theHandle', 'void *const'),
                                                      parameter('theBackColor', 'const Quantity_NameOfColor', '<native-default>')], '?W')]},
            {'qualified_name': 'V3d_View', 'module': 'Visualization', 'header': 'V3d_View.hxx', 'methods': [
                method(VIEW, 'CXXMethodDecl', [parameter('theWindow', 'const opencascade::handle<Aspect_Window> &'),
                                               parameter('theContext', 'void *const', '<native-default>')], '?V')]},
            {'qualified_name': 'ShapeProcess', 'module': 'Modeling', 'header': 'ShapeProcess.hxx', 'methods': []}],
            'enums': [{'name': 'ShapeProcess::Operation', 'members': [{'name': 'First', 'value': 0}, {'name': 'A', 'value': 0},
                                                                       {'name': 'B', 'value': 1}, {'name': 'Last', 'value': 1}]}]}
        headers = [{'include': name, 'path': str(root / name), 'sha256': files[name], 'package': 'Pkg'}
                   for name in ('WNT_Window.hxx', 'V3d_View.hxx', 'ShapeProcess.hxx')]
        manifest = {
            'window_handles': [{'type': 'WNT_Window', 'module': 'Visualization', 'header': 'WNT_Window.hxx', 'signature': WINDOW,
                                'native_symbol': '?W', 'parameter': 'theHandle', 'native_type': 'void *const', 'rid': 'win-x64',
                                'ownership': 'foreign_window_adopted_not_destroyed',
                                'sources': [{'header': 'WNT_Window.hxx', 'file': 'WNT_Window.cxx', 'sha256': files['WNT_Window.cxx']}]}],
            'default_opaque_pointers': [{'type': 'V3d_View', 'module': 'Visualization', 'header': 'V3d_View.hxx', 'signature': VIEW,
                                         'native_symbol': '?V', 'parameter': 'theContext', 'native_type': 'void *const',
                                         'default': '<native-default>',
                                         'sources': [{'header': 'V3d_View.hxx', 'file': 'V3d_View.hxx', 'sha256': files['V3d_View.hxx']}]}],
            'operation_masks': [{'owner': 'ShapeProcess', 'module': 'Modeling', 'header': 'ShapeProcess.hxx',
                                 'type': 'ShapeProcess::OperationsFlags',
                                 'spellings': ['const ShapeProcess::OperationsFlags &', 'const OperationsFlags &'],
                                 'enum': 'ShapeProcess::Operation', 'bits': 2,
                                 'sources': [{'header': 'ShapeProcess.hxx', 'file': 'ShapeProcess.hxx', 'sha256': files['ShapeProcess.hxx']}]}],
            'text_suffixes': []}
        return index, {'headers': headers}, {'reviewed_native_inputs': True, 'rid': 'win-x64', 'omit_default_scalar_pointers': True}, manifest

    def policy(self, reviewed, config):
        records = [Record('WNT_Window', 'WNT_Window', 'WNT_Window.hxx', 'Visualization'),
                   Record('V3d_View', 'V3d_View', 'V3d_View.hxx', 'Visualization'),
                   Record('STEPControl_Writer', 'STEPControl_Writer', 'STEPControl_Writer.hxx', 'STEP'),
                   Record('ShapeProcess', 'ShapeProcess', 'ShapeProcess.hxx', 'Modeling')]
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}, **config}, records,
                        [{'name': 'Quantity_NameOfColor', 'members': [{'name': 'A', 'value': 0}], 'fixed_underlying_type': 'int'}])
        policy.reviewed_inputs = reviewed
        return policy, {record.qualified_name: record for record in records}

    def test_reviewed_contracts_are_qualified_and_mapped_without_widening_raw_pointers(self):
        with tempfile.TemporaryDirectory() as tmp:
            index, discovery, config, manifest = self.fixture(Path(tmp))
            before = deepcopy(index)
            reviewed = qualify(index, discovery, config, manifest)
            self.assertEqual(before, index)
            self.assertEqual(WINDOW_HANDLE_POLICY, reviewed['window_handles'][(WINDOW, 'theHandle')]['policy'])
            self.assertEqual(OPERATION_MASK_POLICY, reviewed['operation_masks']['const OperationsFlags &']['policy'])
            policy, records = self.policy(reviewed, config)
            # Policy sees normalize_index_types output: top-level pointer const dropped.
            window = Method('WNT_Window', 'CXXConstructorDecl', '', [Parameter('theHandle', 'void *'),
                            Parameter('theBackColor', 'const Quantity_NameOfColor', '<native-default>')], WINDOW)
            binding = policy.method(records['WNT_Window'], window)
            self.assertIsNone(binding.reason)
            self.assertEqual('window_handle', binding.reviewed_inputs[0]['category'])
            self.assertEqual('void *', binding.parameters[0].type)
            # The same raw pointer elsewhere stays excluded.
            cursor = Method('SetCursor', 'CXXMethodDecl', 'void', [Parameter('theCursor', 'void *')], 'WNT_Window::SetCursor(void *const) const')
            self.assertIn('raw pointer', policy.method(records['WNT_Window'], cursor).reason)
            other = Method('WNT_Window', 'CXXConstructorDecl', '', [Parameter('theHandle', 'void *')], 'WNT_Window::WNT_Window(void *const)')
            self.assertIn('raw pointer', policy.method(records['WNT_Window'], other).reason)

            view = Method('SetWindow', 'CXXMethodDecl', 'void', [Parameter('theWindow', 'const opencascade::handle<Aspect_Window> &'),
                          Parameter('theContext', 'void *', '<native-default>')], VIEW)
            binding = policy.method(records['V3d_View'], view)
            self.assertEqual(['theWindow'], [p.name for p in binding.parameters])
            self.assertTrue(binding.omitted_default_parameters[0]['reviewed_opaque_pointer'])
            self.assertEqual('not_mapped', binding.omitted_default_parameters[0]['explicit_pointer_form'])
            self.assertIn('->SetWindow(theWindow);', _forward(records['V3d_View'], binding, binding.parameters, 'SetWindow'))

            flags = Method('SetShapeProcessFlags', 'CXXMethodDecl', 'void', [Parameter('theFlags', 'const ShapeProcess::OperationsFlags &')],
                           'STEPControl_Writer::SetShapeProcessFlags(const ShapeProcess::OperationsFlags &)')
            binding = policy.method(records['STEPControl_Writer'], flags)
            self.assertIsNone(binding.reason)
            self.assertEqual('operation_mask', binding.reviewed_inputs[0]['category'])
            perform = Method('Perform', 'CXXMethodDecl', 'bool', [Parameter('theOperations', 'const OperationsFlags &')],
                             'ShapeProcess::Perform(const OperationsFlags &)', static=True)
            binding = policy.method(records['ShapeProcess'], perform)
            self.assertEqual('const ShapeProcess::OperationsFlags &', binding.parameters[0].type)
            self.assertEqual('const OperationsFlags &', perform.parameters[0].type)
            # An unqualified alias outside its owner's scope is not the reviewed type.
            alias = Method('Run', 'CXXMethodDecl', 'void', [Parameter('theOperations', 'const OperationsFlags &')], 'STEPControl_Writer::Run(const OperationsFlags &)')
            self.assertIsNotNone(policy.method(records['STEPControl_Writer'], alias).reason)
            # Production input: normalize_index_types resolved the alias to its bitset;
            # only the declaration signature still names the reviewed alias.
            resolved = Method('SetShapeProcessFlags', 'CXXMethodDecl', 'void', [Parameter('theFlags', 'const std::bitset<2> &')],
                              'STEPControl_Writer::SetShapeProcessFlags(const ShapeProcess::OperationsFlags &)')
            binding = policy.method(records['STEPControl_Writer'], resolved)
            self.assertIsNone(binding.reason)
            self.assertEqual('const ShapeProcess::OperationsFlags &', binding.parameters[0].type)
            plain = Method('SetBits', 'CXXMethodDecl', 'void', [Parameter('theBits', 'const std::bitset<2> &')],
                           'STEPControl_Writer::SetBits(const std::bitset<2> &)')
            self.assertIsNotNone(policy.method(records['STEPControl_Writer'], plain).reason)
            owner = Method('Perform', 'CXXMethodDecl', 'bool', [Parameter('theOperations', 'const std::bitset<2> &')],
                           'ShapeProcess::Perform(const OperationsFlags &)', static=True)
            self.assertIsNone(policy.method(records['ShapeProcess'], owner).reason)
            foreign = Method('Run', 'CXXMethodDecl', 'void', [Parameter('theOperations', 'const std::bitset<2> &')],
                             'STEPControl_Writer::Run(const OperationsFlags &)')
            self.assertIsNotNone(policy.method(records['STEPControl_Writer'], foreign).reason)
            self.assertEqual({'window_handles': {}, 'default_opaque_pointers': {}, 'operation_masks': {}, 'text_suffixes': {}},
                             qualify(index, discovery, {}, manifest))

    def test_drift_is_rejected(self):
        for kind in ('source', 'symbol', 'parameter-type', 'parameter-name', 'ownership', 'kind', 'not-trailing',
                     'no-default', 'enum-width', 'enum-gap', 'module'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                index, discovery, config, manifest = self.fixture(Path(tmp))
                window, view = index['records'][0]['methods'][0], index['records'][1]['methods'][0]
                if kind == 'source':
                    manifest['window_handles'][0]['sources'][0]['sha256'] = '0' * 64
                elif kind == 'symbol':
                    window['native_symbol'] = '?Other'
                elif kind == 'parameter-type':
                    window['parameters'][0]['type'] = 'char *const'
                elif kind == 'parameter-name':
                    window['parameters'][0]['name'] = 'theWindow'
                elif kind == 'ownership':
                    manifest['window_handles'][0]['ownership'] = 'owned'
                elif kind == 'kind':
                    window['kind'] = 'CXXMethodDecl'
                elif kind == 'not-trailing':
                    view['parameters'].append(parameter('theExtra', 'int', '<native-default>'))
                elif kind == 'no-default':
                    view['parameters'][1]['default'] = None
                elif kind == 'enum-width':
                    manifest['operation_masks'][0]['bits'] = 3
                elif kind == 'enum-gap':
                    index['enums'][0]['members'][2]['value'] = 5
                elif kind == 'module':
                    index['records'][2]['module'] = 'STEP'
                with self.assertRaises(ValueError):
                    qualify(index, discovery, config, manifest)

    def suffix(self, root):
        signature = 'ShapeProcess::Parse(const char *,const char *)'
        index, discovery, config, manifest = self.fixture(root)
        row = method(signature, 'CXXMethodDecl', [parameter('theStart', 'const char *'), parameter('theEnd', 'const char *')], '?P')
        index['records'][2]['methods'].append(row)
        manifest['text_suffixes'] = [{'type': 'ShapeProcess', 'module': 'Modeling', 'header': 'ShapeProcess.hxx', 'signature': signature,
                                      'native_symbol': '?P', 'begin_parameter': 'theStart', 'parameter': 'theEnd',
                                      'native_type': 'const char *', 'sources': manifest['operation_masks'][0]['sources']}]
        return index, discovery, config, manifest, row

    def test_an_end_pointer_is_the_checked_rest_of_the_begin_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            index, discovery, config, manifest, row = self.suffix(Path(tmp))
            policy, records = self.policy(qualify(index, discovery, config, manifest), config)
            record = records['ShapeProcess']
            parse = Method('Parse', 'CXXMethodDecl', 'bool', [Parameter('theStart', 'const char *'), Parameter('theEnd', 'const char *')],
                           row['signature'], static=True, definition_available=True, linkage='visible_definition', native_symbol='?P')
            binding = policy.method(record, parse)
            self.assertIsNone(binding.reason)
            self.assertEqual(['theStart', 'theEnd'], [p.name for p in binding.parameters])
            self.assertEqual(('text_suffix', 'string'), tuple(binding.reviewed_inputs[0][k] for k in ('category', 'managed_type')))
            self.assertIn('ShapeProcess::Parse(theStart, OCCTBinding::TextSuffix(theStart, theEnd))',
                          _forward(record, binding, binding.parameters, 'Adapter'))

    def test_text_suffix_drift_is_rejected(self):
        for kind in ('begin-type', 'begin-name', 'default', 'order', 'symbol'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                index, discovery, config, manifest, row = self.suffix(Path(tmp))
                if kind == 'begin-type':
                    row['parameters'][0]['type'] = 'const int *'
                elif kind == 'begin-name':
                    row['parameters'][0]['name'] = 'theText'
                elif kind == 'default':
                    row['parameters'][1]['default'] = 'nullptr'
                elif kind == 'order':
                    row['parameters'].reverse()
                else:
                    row['native_symbol'] = '?Q'
                with self.assertRaises(ValueError):
                    qualify(index, discovery, config, manifest)

    def test_production_text_suffixes(self):
        rows = {rid: json.loads((ROOT / 'generator/config' / name).read_text(encoding='utf-8'))['text_suffixes']
                for rid, name in (('win-x64', 'reviewed-inputs.json'), ('linux-x64', 'reviewed-inputs.linux-x64.json'))}
        self.assertEqual([], rows['win-x64'])  # The DLL does not export LDOM_XmlReader.
        self.assertEqual(['LDOM_XmlReader::getInteger(LDOMBasicString &,const char *,const char *)'],
                         [row['signature'] for row in rows['linux-x64']])
        native = (ROOT / 'native/common/BindingReviewedInputs.hxx').read_text(encoding='utf-8')
        self.assertIn('return theText + (aLength - aRest);', native)

    def test_production_manifest_and_typemaps(self):
        manifest = json.loads((ROOT / 'generator/config/reviewed-inputs.json').read_text(encoding='utf-8'))
        self.assertEqual([WINDOW], [row['signature'] for row in manifest['window_handles']])
        self.assertEqual([VIEW], [row['signature'] for row in manifest['default_opaque_pointers']])
        self.assertEqual(18, manifest['operation_masks'][0]['bits'])
        interface = (ROOT / 'generator/interfaces/common/ReviewedInputs.i').read_text(encoding='utf-8')
        self.assertIn('%typemap(cstype) void *theHandle "nint"', interface)
        self.assertIn('RequireWin32Window($input)', interface)
        self.assertNotIn('%typemap(cstype) void * "', interface)
        self.assertIn('BitsetFromMask<ShapeProcess::OperationsFlags>($input)', interface)
        native = (ROOT / 'native/common/BindingReviewedInputs.hxx').read_text(encoding='utf-8')
        self.assertNotIn('#include <windows.h>', native)  # OCCT's Standard_Macro.hxx defines NOUSER first
        self.assertIn('if (!IsExistingWin32Window(theHandle))', native)
        window = (ROOT / 'native/common/BindingWin32Window.cxx').read_text(encoding='utf-8')
        self.assertNotIn('#include <Standard', window)
        self.assertIn('::IsWindow(static_cast<HWND>(theHandle)) != FALSE', window)
        self.assertIn('(theMask >> aWidth) != 0', native)
        for name in ('production.json', 'production-gles.json'):
            self.assertIs(True, json.loads((ROOT / 'generator/config' / name).read_text(encoding='utf-8'))['reviewed_native_inputs'])


class ImplicitTransientCopies(unittest.TestCase):
    def test_production_recipe_qualifies_against_reviewed_storage(self):
        manifest = json.loads((ROOT / 'generator/config/call-borrowed-transients.json').read_text(encoding='utf-8'))
        recipes = [row for row in manifest['recipes'] if row.get('implicit_copy_constructor')]
        self.assertEqual(['Graphic3d_AspectFillArea3d'], [row['type'] for row in recipes])
        recipe = recipes[0]
        self.assertEqual([], recipe['methods'])
        self.assertEqual(33, len(recipe['base_storage_fields']['Graphic3d_Aspects']))
        self.assertFalse(any('*' in kind for kind in recipe['base_storage_fields']['Graphic3d_Aspects'].values()))

    def test_factory_pins_the_source_handle_and_calls_the_native_copy(self):
        handle = 'opencascade::handle<Graphic3d_AspectFillArea3d>'
        code = implicit_copy_factory({'type': 'Graphic3d_AspectFillArea3d'}, handle)
        self.assertIn(f'static {handle} Create(const {handle}& theOther)', code)
        self.assertIn('const opencascade::handle<Graphic3d_AspectFillArea3d> OCCT_callBorrowed_0(theOther);', code)
        self.assertIn('if (OCCT_callBorrowed_0.IsNull()) throw OCCTBinding::GuardNullObject', code)
        self.assertIn('new Graphic3d_AspectFillArea3d(static_cast<const Graphic3d_AspectFillArea3d&>(*OCCT_callBorrowed_0))', code)

    def test_declared_copy_or_storage_drift_rejects_the_implicit_recipe(self):
        manifest = json.loads((ROOT / 'generator/config/call-borrowed-transients.json').read_text(encoding='utf-8'))
        recipe = [row for row in manifest['recipes'] if row.get('implicit_copy_constructor')][0]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'FILES.cmake').write_text('set(OCCT_Graphic3d_FILES ' + ' '.join(source['file'] for source in recipe['sources']) + ')')
            sources = []
            for source in recipe['sources']:
                (root / source['file']).write_text('// ' + source['file'])
                sources.append({**source, 'sha256': sha256(root / source['file'])})
            headers = [{'include': name, 'path': str(root / name), 'package': 'Graphic3d'}
                       for name in {source['header'] for source in recipe['sources']}]
            traits = {'traits_measured': True, 'copyable': True, 'public_destructor': True, 'heap_deletable': True,
                      'nothrow_destructible': True, 'abstract': False, 'template': False}

            def record(name, bases, fields, methods=()):
                return {'name': name, 'qualified_name': name, 'module': 'Visualization', 'header': name + '.hxx', 'bases': bases,
                        'methods': list(methods), 'storage_fields': [{'name': k, 'type': v} for k, v in fields.items()], **traits}
            copy = method('Standard_Transient::Standard_Transient(const Standard_Transient &)', 'CXXConstructorDecl',
                          [parameter('other', 'const Standard_Transient &')], None)
            base_index = {'records': [
                record('Graphic3d_AspectFillArea3d', ['Graphic3d_Aspects'], recipe['storage_fields']),
                record('Graphic3d_Aspects', ['Standard_Transient'], recipe['base_storage_fields']['Graphic3d_Aspects']),
                {**record('Standard_Transient', [], {}, [copy]), 'module': 'Foundation'}]}
            import occtwrap.call_borrowed_transients as module
            original = module.read_json
            for kind in ('ok', 'declared-copy', 'raw-member', 'trait', 'base-copy-private'):
                with self.subTest(kind=kind):
                    index = deepcopy(base_index)
                    if kind == 'declared-copy':
                        index['records'][1]['methods'].append(method('Graphic3d_Aspects::Graphic3d_Aspects(const Graphic3d_Aspects &)',
                            'CXXConstructorDecl', [parameter('other', 'const Graphic3d_Aspects &')], None))
                    elif kind == 'raw-member':
                        index['records'][1]['storage_fields'].append({'name': 'myRaw', 'type': 'int *'})
                    elif kind == 'trait':
                        index['records'][0]['copyable'] = False
                    elif kind == 'base-copy-private':
                        index['records'][2]['methods'][0]['access'] = 'private'
                    module.read_json = lambda _path: {'recipes': [{**recipe, 'sources': sources}]}
                    try:
                        if kind == 'ok':
                            rows = qualify_implicit_copies(index, {'headers': headers}, {'call_borrowed_transient_parameters': True})
                            self.assertEqual('implicit_copy_construction_excluded', rows['Graphic3d_AspectFillArea3d']['denominator'])
                        else:
                            with self.assertRaises(ValueError):
                                qualify_implicit_copies(index, {'headers': headers}, {'call_borrowed_transient_parameters': True})
                    finally:
                        module.read_json = original


if __name__ == '__main__':
    unittest.main()

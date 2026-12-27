"""D184: C# delegates as OCCT's abstract evaluator classes."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap import evaluator_callbacks as evaluators  # noqa: E402

REVIEWED = json.loads((ROOT / 'generator/config/evaluator-callbacks.json').read_text(encoding='utf-8'))['headers']
CONFIG = {'evaluator_callbacks': True, 'namespace': 'OCCT'}


def inputs(**changes):
    index = {'records': [{'qualified_name': base, 'module': module} for _, base, _, _, module in evaluators.EVALUATORS]}
    discovery = {'headers': [{'include': evaluators.header_name(base), 'sha256': changes.get(base, REVIEWED[base])} for _, base, _, _, _ in evaluators.EVALUATORS]}
    return index, discovery


class EvaluatorCallbackTests(unittest.TestCase):
    def test_every_reviewed_base_gets_one_class(self):
        contracts = evaluators.qualify(*inputs(), CONFIG)
        self.assertEqual(sorted(REVIEWED), sorted(row['base'] for row in contracts))
        self.assertEqual([], evaluators.qualify(*inputs(), {}))
        # The index holds model.sha256 digests; a reviewed digest in the other case would never match.
        self.assertEqual({evaluators.sha256(Path(__file__)).isupper()}, {digest.isupper() for digest in REVIEWED.values()})
        owners = evaluators.owners(contracts)
        self.assertEqual('Geometry', owners['AdvApproxEvaluator'])
        self.assertEqual('Foundation', owners['EvaluatorTable'])

    def test_changed_header_or_owner_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'AdvApprox_EvaluatorFunction'):
            evaluators.qualify(*inputs(AdvApprox_EvaluatorFunction='0' * 64), CONFIG)
        index, discovery = inputs()
        index['records'][0]['module'] = 'Modeling'
        with self.assertRaisesRegex(ValueError, 'BSplCLib_EvaluatorFunction'):
            evaluators.qualify(index, discovery, CONFIG)

    def test_interface_belongs_to_the_base_module_and_needs_its_proxy(self):
        contracts = evaluators.qualify(*inputs(), CONFIG)
        text = '\n'.join(evaluators.interface(contracts, 'Geometry', set(REVIEWED)))
        self.assertIn('OCCT_MANAGED_EVALUATOR(AdvApproxEvaluator, AdvApprox_EvaluatorFunction, AdvApproxFunction, GeometryEvaluators)', text)
        self.assertNotIn('BSpl', text)
        self.assertEqual([], evaluators.interface(contracts, 'Modeling', set()))
        self.assertEqual([], evaluators.includes(contracts, 'Modeling'))
        with self.assertRaisesRegex(ValueError, 'AdvApprox_EvaluatorFunction'):
            evaluators.interface(contracts, 'Geometry', set())

    def test_managed_sources_declare_every_support_type(self):
        contracts = evaluators.qualify(*inputs(), CONFIG)
        with tempfile.TemporaryDirectory() as directory:
            sources = evaluators.prepare(ROOT, Path(directory), CONFIG, contracts)
            text = {}
            for row in sources:
                text[row['module']] = text.get(row['module'], '') + Path(row['path']).read_text(encoding='utf-8')
        self.assertEqual(len({(row['module'], row['filename']) for row in sources}), len(sources))
        for name, module in evaluators.owners(contracts).items():
            if name not in {row['type'] for row in contracts}:  # Those are SWIG classes.
                self.assertRegex(text[module], r'\b(class|struct|delegate \w+) ' + name + r'\b')
        self.assertNotRegex(text['Foundation'] + text['Geometry'], r'public [^(]*\bI?nt?Ptr\b')

    def test_math_classes_take_their_counts_in_both_languages(self):
        # D187: the SWIG macro, the native constructor and the C# delegate agree for every math class.
        contracts = evaluators.qualify(*inputs(), CONFIG)
        text = '\n'.join(evaluators.interface(contracts, 'Foundation', set(REVIEWED)))
        native = (ROOT / 'native/common/MathEvaluatorCallbacks.hxx').read_text(encoding='utf-8')
        macros = (ROOT / 'generator/interfaces/common/Evaluators.i').read_text(encoding='utf-8')
        managed = (ROOT / 'generator/templates/EvaluatorCallbacks.Math.cs').read_text(encoding='utf-8')
        math = [row for row in contracts if row['base'].startswith('math_')]
        self.assertEqual(7, len(math))
        counts = {'VARIABLES': ['int theVariables'], 'EQUATIONS': ['int theVariables', 'int theEquations']}
        for row in math:
            shape = evaluators.SIZES.get(row['type'])
            macro = 'OCCT_MANAGED_' + (shape + '_' if shape else '') + 'EVALUATOR'
            self.assertIn(f'{macro}({row["type"]}, {row["base"]}, {row["delegate"]}, MathEvaluators)', text)
            self.assertIn('%define ' + macro + '(', macros)
            self.assertRegex(native, r'class ' + row['type'] + r' final : public ' + row['base'] + r'\b')
            constructor = re.search(row['type'] + r'\(([^)]*)\)\s*:', native)[1]
            self.assertEqual(counts.get(shape, []), [item.strip() for item in re.sub(r'\s+', ' ', constructor).split(',')[3:]])
            self.assertRegex(managed, r'public delegate bool ' + row['delegate'] + r'\(')
            self.assertRegex(managed, r'internal static ulong Add\(' + row['delegate'] + r' function\)')
        self.assertEqual([f'#include "{name}Callbacks.hxx"' for name in ('Evaluator', 'MathEvaluator', 'PolyEvaluator', 'BuildTool')],
                         evaluators.includes(contracts, 'Foundation'))

    def test_fitted_function_and_loop_helpers_agree_in_both_languages(self):
        # D190: AppCont_Function, and the helpers of Poly_MakeLoops with their second delegate and own methods.
        contracts = evaluators.qualify(*inputs(), CONFIG)
        macros = (ROOT / 'generator/interfaces/common/Evaluators.i').read_text(encoding='utf-8')
        expected = {'AppContEvaluator': ('GeometryEvaluator', 'Geometry', 'AppContFunction function'),
                    'PolyLoops2DHelper': ('PolyEvaluator', 'Poly', 'PolyLoopsTangent2d tangent'),
                    'PolyLoops3DHelper': ('PolyEvaluator', 'Poly', 'PolyLoopsTangent3d tangent, PolyLoopsNormal3d normal')}
        for row in contracts:
            if row['type'] not in expected:
                continue
            header, template, delegates = expected.pop(row['type'])
            native = (ROOT / f'native/common/{header}Callbacks.hxx').read_text(encoding='utf-8')
            managed = (ROOT / f'generator/templates/EvaluatorCallbacks.{template}.cs').read_text(encoding='utf-8')
            macro = 'OCCT_MANAGED_' + evaluators.SIZES[row['type']] + '_EVALUATOR'
            self.assertIn(f'{macro}({row["type"]}, {row["base"]}, {row["delegate"]}, {row["table"]})',
                          '\n'.join(evaluators.interface(contracts, row['module'], set(REVIEWED))))
            declared = macros.split('%define ' + macro + '(')[1].split('%enddef')[0]
            self.assertRegex(native, r'class ' + row['type'] + r' final : public ' + row['base'] + r'\b')
            constructor = re.search(row['type'] + r'\(([^)]*)\)\s*:', native)[1].count(',')
            self.assertEqual(constructor, re.search(r'EVALUATOR\((unsigned[^)]*)\);', declared)[1].count(','))
            for method in re.findall(r'^  void (\w+)\(', declared, re.M):
                self.assertRegex(native, r'void ' + method + r'\(')
            self.assertIn(f'internal static ulong Add({delegates})', managed)
        self.assertEqual({}, expected)
        owners = evaluators.owners(contracts)
        self.assertEqual('Foundation', owners['PolyLoopsNormal3d'])
        self.assertNotIn(None, owners)

    def test_build_tool_and_shape_receiver_declare_what_the_native_class_has(self):
        contracts = {row['type']: row for row in evaluators.qualify(*inputs(), CONFIG)}
        macros = (ROOT / 'generator/interfaces/common/Evaluators.i').read_text(encoding='utf-8')
        for name, header in (('BVHBuildTool', 'BuildTool'), ('RWObjShapeReceiver', 'ShapeReceiver')):
            row = contracts[name]
            native = (ROOT / f'native/common/{header}Callbacks.hxx').read_text(encoding='utf-8')
            self.assertRegex(native, r'class ' + name + r' final : public ' + row['base'] + r'\b')
            self.assertIn(f'#include "{header}Callbacks.hxx"', evaluators.includes(contracts.values(), row['module']))
            macro = 'OCCT_MANAGED_' + evaluators.SIZES[name] + '_EVALUATOR('
            declared = macros.split('%define ' + macro)[1].split('%enddef')[0]
            methods = re.findall(r'^  ([\w:]+) (\w+)\(([^)]*)\)( const)?;', declared, re.M)
            self.assertTrue(methods)
            for result, method, parameters, constant in methods:
                self.assertRegex(native, re.escape(result) + ' ' + method + r'\(' + ('int theIndex' if parameters else '') + r'\)' + constant)
                self.assertIn(f'%exception OCCTBinding::EVALUATOR::{method} ', declared)
        self.assertIn('OCCT_MANAGED_SHAPES_EVALUATOR(RWObjShapeReceiver, RWObj_IShapeReceiver, , )',
                      evaluators.interface(list(contracts.values()), 'OBJ', {'RWObj_IShapeReceiver'}))

    def test_call_layout_is_the_same_on_both_sides(self):
        native = (ROOT / 'native/common/EvaluatorCallbacks.hxx').read_text(encoding='utf-8')
        native = re.search(r'struct EvaluatorCall\n\{(.*?)\};', native, re.S)[1]
        native = [(kind.replace('const ', ''), name.lower()) for kind, name in re.findall(r'^\s+((?:const )?[\w:]+\*?)\s+(\w+)\s*=', native, re.M)]
        managed = (ROOT / 'generator/templates/EvaluatorCallbacks.Foundation.cs').read_text(encoding='utf-8')
        managed = re.search(r'internal struct EvaluatorCall\n\{(.*?)\n\n', managed, re.S)[1]
        kinds = {'nint': 'double*', 'double': 'double', 'long': 'std::int64_t', 'int': 'int'}
        managed = [(kinds[kind], name.strip().lower()) for kind, names in re.findall(r'(?:private|internal) (?:readonly )?(\w+) ([\w, ]+);', managed) for name in names.split(',')]
        self.assertEqual(native, managed)


if __name__ == '__main__':
    unittest.main()

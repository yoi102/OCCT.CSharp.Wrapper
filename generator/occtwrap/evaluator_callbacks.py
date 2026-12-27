"""Managed delegates as OCCT's abstract evaluator classes (D184) and math function classes (D187).

OCCT has four classes whose only purpose is to be derived by the caller and
passed to one call (a function to approximate or to multiply with a spline).
Without a derived class every member taking one is unreachable from C#. Each
gets one sealed C# class deriving the original proxy and taking a delegate.

D187 adds the seven abstract math function classes that OCCT's root finders and
minimizers take (math_Function ... math_FunctionSetWithDerivatives). Those that
describe several variables, or a system of equations, also take the counts.
D190 adds AppCont_Function, the curve (or several curves) that OCCT fits with
Bezier pieces (Approx_FitAndDivide, AppCont_LeastSquare), and the helpers that
Poly_MakeLoops2D and Poly_MakeLoops3D ask for links and directions, the work of
a BVH_BuildThread, and a receiver that keeps the shapes of an OBJ reader (no
delegate: it is read after the OCCT call).
"""
from pathlib import Path
from .model import read_json, sha256, CONFIG_ROOT

# C# class, OCCT base, delegate, table method owner, module.
EVALUATORS = [
    ('BSplCurveEvaluator', 'BSplCLib_EvaluatorFunction', 'BSplCurveFunction', 'EvaluatorTable', 'Foundation'),
    ('BSplSurfaceEvaluator', 'BSplSLib_EvaluatorFunction', 'BSplSurfaceFunction', 'EvaluatorTable', 'Foundation'),
    ('AdvApproxEvaluator', 'AdvApprox_EvaluatorFunction', 'AdvApproxFunction', 'GeometryEvaluators', 'Geometry'),
    ('AdvApp2VarEvaluator', 'AdvApp2Var_EvaluatorFunc2Var', 'AdvApp2VarFunction', 'GeometryEvaluators', 'Geometry'),
    ('AppContEvaluator', 'AppCont_Function', 'AppContFunction', 'GeometryEvaluators', 'Geometry'),
    ('PolyLoops2DHelper', 'Poly_MakeLoops2D::Helper', 'PolyLoopsTangent2d', 'PolyEvaluators', 'Foundation'),
    ('PolyLoops3DHelper', 'Poly_MakeLoops3D::Helper', 'PolyLoopsTangent3d', 'PolyEvaluators', 'Foundation'),
    ('BVHBuildTool', 'BVH_BuildTool', 'BVHBuildStep', 'BuildToolEvaluators', 'Foundation'),
    ('RWObjShapeReceiver', 'RWObj_IShapeReceiver', None, None, 'OBJ'),
    ('MathFunctionEvaluator', 'math_Function', 'MathFunctionValue', 'MathEvaluators', 'Foundation'),
    ('MathFunctionWithDerivativeEvaluator', 'math_FunctionWithDerivative', 'MathFunctionValueAndDerivative', 'MathEvaluators', 'Foundation'),
    ('MathMultipleVarFunctionEvaluator', 'math_MultipleVarFunction', 'MathMultipleVarValue', 'MathEvaluators', 'Foundation'),
    ('MathMultipleVarFunctionWithGradientEvaluator', 'math_MultipleVarFunctionWithGradient', 'MathMultipleVarGradient', 'MathEvaluators', 'Foundation'),
    ('MathMultipleVarFunctionWithHessianEvaluator', 'math_MultipleVarFunctionWithHessian', 'MathMultipleVarHessian', 'MathEvaluators', 'Foundation'),
    ('MathFunctionSetEvaluator', 'math_FunctionSet', 'MathEquations', 'MathEvaluators', 'Foundation'),
    ('MathFunctionSetWithDerivativesEvaluator', 'math_FunctionSetWithDerivatives', 'MathEquationsWithDerivatives', 'MathEvaluators', 'Foundation'),
]
# D187: what the C# constructor takes before the delegate (Evaluators.i macro per shape); D190: POINTS, with the interval.
SIZES = {'MathMultipleVarFunctionEvaluator': 'VARIABLES', 'MathMultipleVarFunctionWithGradientEvaluator': 'VARIABLES',
         'MathMultipleVarFunctionWithHessianEvaluator': 'VARIABLES', 'MathFunctionSetEvaluator': 'EQUATIONS',
         'MathFunctionSetWithDerivativesEvaluator': 'EQUATIONS', 'AppContEvaluator': 'POINTS',
         'PolyLoops2DHelper': 'LOOPS2D', 'PolyLoops3DHelper': 'LOOPS3D',
         'BVHBuildTool': 'STEP', 'RWObjShapeReceiver': 'SHAPES'}
HEADERS = {'Poly_MakeLoops2D::Helper': 'Poly_MakeLoops.hxx', 'Poly_MakeLoops3D::Helper': 'Poly_MakeLoops.hxx',
           'BVH_BuildTool': 'BVH_BuildThread.hxx', 'RWObj_IShapeReceiver': 'RWObj_TriangulationReader.hxx'}  # Not named after the class.
MORE_DELEGATES = {'PolyLoops3DHelper': ['PolyLoopsNormal3d']}
NATIVE_HEADERS = {'Foundation': ['EvaluatorCallbacks.hxx', 'MathEvaluatorCallbacks.hxx', 'PolyEvaluatorCallbacks.hxx', 'BuildToolCallbacks.hxx'],
                  'Geometry': ['GeometryEvaluatorCallbacks.hxx'], 'OBJ': ['ShapeReceiverCallbacks.hxx']}
# C# template -> staged file name, per module.
MANAGED_TEMPLATES = {'Foundation': {'EvaluatorCallbacks.Foundation.cs': 'EvaluatorCallbacks.Managed.cs',
                                    'EvaluatorCallbacks.Math.cs': 'MathEvaluatorCallbacks.Managed.cs',
                                    'EvaluatorCallbacks.Poly.cs': 'PolyEvaluatorCallbacks.Managed.cs',
                                    'EvaluatorCallbacks.BuildTool.cs': 'BuildToolCallbacks.Managed.cs'},
                     'Geometry': {'EvaluatorCallbacks.Geometry.cs': 'EvaluatorCallbacks.Managed.cs'}, 'OBJ': {}}
INTERNAL_TYPES = {'Foundation': ['EvaluatorCall', 'EvaluatorTarget', 'EvaluatorTable', 'MathEvaluators', 'PolyEvaluators', 'BuildToolEvaluators'],
                  'Geometry': ['GeometryEvaluators'], 'OBJ': []}


def header_name(base):
    return HEADERS.get(base, base + '.hxx')


def qualify(index, discovery, config):
    """The evaluators of this build, once each base still has its reviewed declaration."""
    if not config.get('evaluator_callbacks'):
        return []
    reviewed = read_json(CONFIG_ROOT / 'evaluator-callbacks.json')['headers']
    if set(reviewed) != {base for _, base, _, _, _ in EVALUATORS}:
        raise ValueError('Evaluator callback bases differ from their reviewed headers')
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    contracts = []
    for name, base, function, table, module in EVALUATORS:
        record, header = records.get(base), headers.get(header_name(base))
        if not record:
            continue  # A partial index (tests, single modules).
        if record['module'] != module or not header or header['sha256'] != reviewed[base]:
            raise ValueError('Evaluator callback base class changed: ' + base)
        contracts.append({'type': name, 'base': base, 'delegate': function, 'table': table, 'module': module})
    return contracts


def owners(contracts):
    """Support type names and their module: the public classes and delegates, and the internal C# types."""
    modules = {row['module'] for row in contracts}
    if 'Geometry' in modules and 'Foundation' not in modules:
        raise ValueError('Geometry evaluators need the Foundation evaluator table')
    return {**{name: row['module'] for row in contracts for name in (row['type'], row['delegate'], *MORE_DELEGATES.get(row['type'], [])) if name},
            **{name: module for module in sorted(modules) for name in INTERNAL_TYPES[module]}}


def prepare(workspace, output, config, contracts):
    """The C# support sources, staged like the scoped callback ones."""
    sources = []
    for module in sorted({row['module'] for row in contracts}):
        for name, filename in MANAGED_TEMPLATES[module].items():
            text = (Path(workspace) / 'generator/templates' / name).read_text(encoding='utf-8')
            path = output / 'managed-support' / module / filename
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text.replace('namespace OCCT;', 'namespace ' + config['namespace'] + ';'), encoding='utf-8', newline='\n')
            sources.append({'module': module, 'filename': path.name, 'path': str(path), 'sha256': sha256(path)})
    return sources


def includes(contracts, module):
    return [f'#include "{header}"' for header in NATIVE_HEADERS[module]] if any(row['module'] == module for row in contracts) else []


def interface(contracts, module, accepted):
    rows = [row for row in contracts if row['module'] == module]
    missing = [row['base'] for row in rows if row['base'] not in accepted]
    if missing:
        raise ValueError('Evaluator callbacks need the proxies of their bases: ' + ', '.join(missing))
    macro = lambda row: 'OCCT_MANAGED_' + (SIZES[row['type']] + '_' if row['type'] in SIZES else '') + 'EVALUATOR'
    return ['%include "common/Evaluators.i"', *(f'{macro(row)}({row["type"]}, {row["base"]}, {row["delegate"] or ""}, {row["table"] or ""})'
                                                for row in rows)] if rows else []

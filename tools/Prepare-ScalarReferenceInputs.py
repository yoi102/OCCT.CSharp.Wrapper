"""Emit cumulative writable scalar-reference SWIG inputs, no SWIG/build/tests.

Original member slots/getter forms are immutable. New assignment call forms
remain linked to the original declarations and are not new OCCT declarations.
"""
from pathlib import Path
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory
from occtwrap.source_batches import cumulative_config
from occtwrap.emit import emit
from occtwrap.member_evidence import variants

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(parents=True, exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source': str(workspace),
         'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'cumulative scalar/enum mutable reference assignment inputs only',
         'Clang_invocations': 0, 'SWIG': 'not_run', 'wrapper_syntax_compile': 'not_run',
         'native_compile': 'not_run', 'managed_compile': 'not_run', 'runtime': 'not_run',
         'unit_tests': 'not_run', 'package_consumption': 'not_run'}
write_json(root / 'checks.json', state)
try:
    inputs = args.base_inputs.resolve(strict=True)
    index, discovery, previous, prior_config = [read_json(inputs / (name + '.json'))
        for name in ('index', 'discovery', 'binding-plan', 'config')]
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'), prior_config,
                               read_json(inputs.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    plan = emit(workspace, config, discovery, index, root / 'inputs')
    for name, data in (('index', index), ('config', config), ('discovery', discovery)):
        write_json(root / 'inputs' / (name + '.json'), data)
    if ({row['member_id'] for row in plan['members']} != {row['member_id'] for row in previous['members']}
            or plan['coverage']['candidate_public_members'] != previous['coverage']['candidate_public_members']):
        raise ValueError('Scalar reference helpers changed the original native member slots/denominator')
    old_forms, forms = variants(previous), variants(plan)
    if not old_forms.keys() <= forms.keys():
        raise ValueError('An existing getter/native call form disappeared')
    setters = plan['scalar_reference_setters']
    added = forms.keys() - old_forms.keys()
    if not setters or {row['binding_id'] for row in setters} != added:
        raise ValueError('New call forms are missing, duplicated or outside scalar-reference assignments')
    analyzer = [row for row in setters if row['receiver'] == 'BOPAlgo_ArgumentAnalyzer']
    modes = {'StopOnFirstFaulty', 'ArgumentTypeMode', 'SelfInterMode', 'SmallEdgeMode', 'RebuildFaceMode',
             'TangentMode', 'MergeVertexMode', 'MergeEdgeMode', 'ContinuityMode', 'CurveOnSurfaceMode'}
    if (len(analyzer) != 11 or {row['managed_name'] for row in analyzer} != {'Set' + name for name in modes | {'OperationType'}}
            or any(row['parameter_types'] != (['BOPAlgo_Operation'] if row['getter_name'] == 'OperationType' else ['bool'])
                   for row in analyzer)):
        raise ValueError('The actual analyzer assignment inputs do not cover its eleven original references')
    old_modules = {row['name']: row for row in previous['modules']}
    def text(path):
        return '\n'.join(line for line in Path(path).read_text(encoding='utf-8').splitlines()
                         if 'OcctWrapperAbiFingerprint()' not in line)
    changed = [row['name'] for row in plan['modules'] if text(row['interface']) != text(old_modules[row['name']]['interface'])]
    write_json(root / 'setter-inputs.json', {'setters': setters, 'analyzer': analyzer})
    state.update(status='passed_scalar_reference_inputs_only',
                 input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'],
                 new_native_slots=0, new_setter_forms=len(setters),
                 original_slots_with_new_setters=len({forms[key]['member_id'] for key in added}),
                 forms=len(forms), previous_forms_preserved=len(old_forms),
                 affected_modules=changed, analyzer_setters=analyzer,
                 setter_inputs={'path': str(root / 'setter-inputs.json'), 'sha256': sha256(root / 'setter-inputs.json')},
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                               for name in ('binding-plan', 'config', 'discovery', 'index')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'new_setter_forms', 'affected_modules')})

"""Prepare native default-omission inputs only; no SWIG, builds or tests."""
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
state = {'status': 'in_progress', 'started_at': now(), 'source_workspace': str(workspace),
         'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'cumulative native default omission of unsupported scalar-pointer suffix inputs',
         'Clang_invocations': 0, 'SWIG': 'not_run', 'native_compile': 'not_run',
         'managed_compile': 'not_run', 'unit_tests': 'not_run', 'runtime': 'not_run', 'packages': 'not_run'}
write_json(root / 'checks.json', state)
try:
    base = args.base_inputs.resolve(strict=True)
    index, discovery, old, prior_config = [read_json(base / (name + '.json'))
        for name in ('index', 'discovery', 'binding-plan', 'config')]
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'), prior_config,
                               read_json(base.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    plan = emit(workspace, config, discovery, index, root / 'inputs')
    for name, data in (('index', index), ('config', config), ('discovery', discovery)):
        write_json(root / 'inputs' / (name + '.json'), data)
    previous, forms = variants(old), variants(plan)
    if not previous.keys() <= forms.keys():
        raise ValueError('An existing admitted native/getter/setter form disappeared')
    if old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']:
        raise ValueError('Native default omission changed the public declaration denominator')
    old_ids = {row['member_id'] for row in old['members']}
    added = [row for row in plan['members'] if row['member_id'] not in old_ids]
    if not added or any(not row.get('omitted_default_parameters') for row in added):
        raise ValueError('New original members are absent or outside native scalar-pointer default forms')
    contracts = plan['omitted_default_scalar_pointers']
    pcurves = [row for row in contracts if row['receiver'] == 'BRep_Tool' and
               row['native_signature'].startswith('BRep_Tool::CurveOnSurface(')]
    if len(pcurves) != 2 or sorted(len(row['variants'][0]['parameter_types']) for row in pcurves) != [4, 5]:
        raise ValueError('Both exact native pcurve default-omission overloads must be present')
    for contract in contracts:
        if not any(row.get('kind') == 'call_form' and row['receiver'] == contract['receiver']
                   and row['identity'] == contract['native_signature'] for row in plan['excluded']):
            raise ValueError('Explicit pointer call form was hidden from the pending ledger')
    write_json(root / 'new-members.json', added)
    write_json(root / 'default-pointer-inputs.json', {'contracts': contracts, 'selected_face_pcurve': pcurves})
    old_modules = {row['name']: row for row in old['modules']}
    def text(path):
        return '\n'.join(line for line in Path(path).read_text(encoding='utf-8').splitlines()
                         if 'OcctWrapperAbiFingerprint()' not in line)
    state.update(status='passed_default_scalar_pointer_inputs_only',
                 input_members=plan['coverage']['emitted_members'], denominator=plan['coverage']['candidate_public_members'],
                 new_native_slots=len(added), forms=len(forms), previous_forms_preserved=len(previous),
                 new_forms=len(forms) - len(previous), default_pointer_contracts=len(contracts),
                 selected_face_pcurve=pcurves,
                 affected_modules=[row['name'] for row in plan['modules']
                                   if text(row['interface']) != text(old_modules[row['name']]['interface'])],
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                               for name in ('binding-plan', 'config', 'discovery', 'index')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'new_native_slots', 'new_forms', 'affected_modules')})

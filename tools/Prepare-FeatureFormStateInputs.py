"""Prepare original builder protected-state snapshots without SWIG/build/tests."""
from pathlib import Path
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, source_inventory
from occtwrap.source_batches import cumulative_config
from occtwrap.member_evidence import variants
from occtwrap.emit import emit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base-inputs', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(parents=True, exist_ok=False)
state = dict(status='in_progress', started_at=now(), source_workspace=str(workspace),
             source_fingerprint=source_inventory(workspace)['fingerprint'], Clang_invocations=0,
             SWIG='not_run', wrapper_syntax_compile='not_run', native_compile='not_run',
             managed_compile='not_run', unit_tests='not_run', runtime='not_run', packages='not_run')
write_json(root / 'checks.json', state)
try:
    base = args.base_inputs.resolve(strict=True)
    index, discovery, old, prior = [read_json(base / (name + '.json'))
        for name in ('index', 'discovery', 'binding-plan', 'config')]
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'), prior,
                               read_json(base.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    plan = emit(workspace, config, discovery, index, root / 'inputs')
    for name, data in (('index', index), ('config', config), ('discovery', discovery)):
        write_json(root / 'inputs' / (name + '.json'), data)
    previous, forms = variants(old), variants(plan)
    if ({row['member_id'] for row in old['members']} != {row['member_id'] for row in plan['members']}
            or old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']
            or previous.keys() != forms.keys()):
        raise ValueError('Protected-state helpers changed original public slots/forms or denominator')
    contract = plan['feature_form_state_contract']
    if not contract or contract['helper_actions'] != 5 or plan['support_type_owners'].get('BRepFeatFormState') != 'Modeling':
        raise ValueError('Qualified form snapshots are absent or have no unique module owner')
    module = next(row for row in plan['modules'] if row['name'] == 'Modeling')
    if '%include "common/FeatureFormState.i"' not in Path(module['interface']).read_text(encoding='utf-8'):
        raise ValueError('Form snapshot support missing from actual Modeling input')
    state.update(status='passed_feature_form_state_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms),
                 previous_forms_preserved=len(previous), new_slots=0, new_forms=0,
                 auxiliary_helper_actions=5, contract=contract,
                 input_hashes={name:sha256(root/'inputs'/(name+'.json')) for name in ('index','discovery','config','binding-plan')})
    write_json(root / 'consumption-contract.json', contract)
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name:state.get(name) for name in ('status','input_members','denominator','forms','auxiliary_helper_actions')})

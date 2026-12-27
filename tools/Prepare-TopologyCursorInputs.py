"""Prepare cumulative retained TopoDS cursor inputs without SWIG/build/tests."""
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
state = dict(status='in_progress', started_at=now(), source_workspace=str(workspace),
             source_fingerprint=source_inventory(workspace)['fingerprint'], Clang_invocations=0,
             SWIG='not_run', native_compile='not_run', managed_compile='not_run', unit_tests='not_run',
             runtime='not_run', packages='not_run')
write_json(root / 'checks.json', state)
try:
    base = args.base_inputs.resolve(strict=True)
    index, discovery, old, prior = [read_json(base / (name + '.json'))
                                  for name in ('index', 'discovery', 'binding-plan', 'config')]
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'), prior,
                               read_json(base.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    plan = emit(workspace, config, discovery, index, root / 'inputs')
    for name, data in (('index', index), ('discovery', discovery), ('config', config)):
        write_json(root / 'inputs' / (name + '.json'), data)
    old_forms, forms = variants(old), variants(plan)
    if not old_forms.keys() <= forms.keys() or old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']:
        raise ValueError('Previous forms or native declaration denominator changed')
    old_members = {item['member_id'] for item in old['members']}
    added = [row for row in plan['members'] if row['member_id'] not in old_members]
    allowed_receivers = {'TopoDS_Iterator'} | ({'TopTools_ShapeSet'} if plan['shape_set_stream_contracts'] else set())
    if not added or any(row['receiver'] not in allowed_receivers for row in added):
        raise ValueError('New native slots are absent or outside the retained topology cursor')
    cursor_added = [row for row in added if row['receiver'] == 'TopoDS_Iterator']
    if {row['signature'].split('::', 1)[1].split('(', 1)[0] for row in cursor_added} != {'TopoDS_Iterator', 'Initialize', 'More', 'Next', 'Value', 'end'}:
        raise ValueError('Required original cursor operation inventory differs')
    if 'TopoDS_Iterator::begin()' not in {row['identity'] for row in plan['excluded'] if row.get('receiver') == 'TopoDS_Iterator'}:
        raise ValueError('Unmapped range forms disappeared from pending inventory')
    write_json(root / 'new-members.json', added)
    state.update(status='passed_topology_cursor_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms),
                 previous_forms_preserved=len(old_forms), new_slots=len(added), new_forms=len(forms)-len(old_forms),
                 cursor_core_slots=sum('::end(' not in row['signature'] for row in cursor_added),
                 cursor_sentinel_slots=sum('::end(' in row['signature'] for row in cursor_added),
                 shape_set_stream_contracts=plan['shape_set_stream_contracts'],
                 cursor_contract=next(row for row in plan['owned_iterator_contracts'] if row['type']=='TopoDS_Iterator'),
                 input_hashes={name:sha256(root/'inputs'/(name+'.json')) for name in ('index','discovery','config','binding-plan')})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name:state.get(name) for name in ('status','input_members','denominator','forms','new_slots','new_forms')})

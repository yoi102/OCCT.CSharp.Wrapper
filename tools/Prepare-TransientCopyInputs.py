"""Prepare four original native curve/surface copy constructors through owning Handles."""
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

FAMILY = ('Geom_BezierCurve', 'Geom_BSplineCurve', 'Geom_BezierSurface', 'Geom_BSplineSurface')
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
    old_slots = {row['member_id'] for row in old['members']}
    slots = {row['member_id'] for row in plan['members']}
    if (not previous.keys() <= forms.keys() or not old_slots <= slots
            or old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']):
        raise ValueError('Copy factory batch lost prior slots/forms or changed the denominator')
    contracts = [row for row in plan['call_borrowed_transient_contracts']
                 if row['lifetime'] == 'copy_constructor_owned_result_no_source_reference_escape']
    rows = [row for row in plan['members'] if row.get('call_borrowed_transients', {}).get('lifetime')
            == 'copy_constructor_owned_result_no_source_reference_escape']
    if ({row['type'] for row in contracts} != set(FAMILY) or {row['receiver'] for row in rows} != set(FAMILY)
            or len(rows) != 4 or len(slots - old_slots) != 4 or len(forms.keys() - previous.keys()) != 4
            or {row['member_id'] for row in rows} != slots - old_slots):
        raise ValueError('Expected exactly four original native copy constructor slots/forms')
    for key in ('handle_owners', 'type_owners', 'support_type_owners', 'scalar_reference_setters',
                'bounded_stream_captures', 'value_reference_setters', 'omitted_default_scalar_pointers',
                'feature_form_state_contract', 'native_exception_origin_contract', 'scoped_callback_contracts',
                'shape_set_stream_contracts', 'owned_iterator_contracts'):
        if old[key] != plan[key]:
            raise ValueError('Previous cumulative contract or owner changed: ' + key)
    retained = [row for row in plan['call_borrowed_transient_contracts'] if row not in contracts]
    if retained != old['call_borrowed_transient_contracts']:
        raise ValueError('Previous Length source contracts changed')
    module = next(row for row in plan['modules'] if row['name'] == 'Geometry')
    text = Path(module['interface']).read_text(encoding='utf-8')
    signatures = []
    for row in rows:
        native = row['receiver']
        handle = 'opencascade::handle<' + native + '>'
        parameter = row['call_borrowed_transients']['parameters'][0]
        name, local = parameter['name'], parameter['local']
        variant, = row['variants']
        call = 'return ' + handle + '(new ' + native + '(static_cast<const ' + native + '&>(*' + local + ')));'
        pin = 'const ' + handle + ' ' + local + '(' + name + ');'
        lines = [line for line in text.splitlines() if call in line]
        if (len(lines) != 1 or lines[0].count(call) != 1 or pin not in lines[0]
                or 'if (' + local + '.IsNull()) throw OCCTBinding::GuardNullObject' not in lines[0]
                or variant['parameter_types'] != ['const ' + handle + ' &'] or variant['result'] != handle
                or f'OCCT_AUTO_EXCEPTION(OCCTBinding::RecordMemberCall("{variant["binding_id"]}");)' not in text
                or plan['handle_owners'].get('Handle_' + native) != 'Geometry'):
            raise ValueError('Actual copy factory input lacks original constructor, pin, owner or exception trace')
        signatures.append('public static Handle_' + native + ' Create(Handle_' + native + ' ' + name + ');')
    state.update(status='passed_transient_copy_constructor_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms),
                 previous_forms_preserved=len(previous), new_slots=4, new_forms=4, contracts=contracts,
                 exact_CSharp_signatures=signatures,
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                               for name in ('index', 'discovery', 'config', 'binding-plan')})
    write_json(root / 'consumption-contract.json', dict(owner='Geometry', native_types=list(FAMILY),
        exact_CSharp_signatures=signatures, contracts=contracts, verification='source_inputs_only'))
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'forms', 'new_slots', 'new_forms')})

"""Prepare source-qualified owning Handle inputs for synchronous adaptor calls."""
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
from occtwrap.overloads import managed_parameter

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
        raise ValueError('Call-borrowed batch lost prior forms/slots or changed the denominator')
    contracts = plan['call_borrowed_transient_contracts']
    rows = [row for row in plan['members'] if row.get('call_borrowed_transients')]
    if len(contracts) != 8 or len(rows) != 8 or len(slots - old_slots) != 8 or len(forms.keys() - previous.keys()) != 8:
        raise ValueError('Expected exactly eight original Length slots/forms')
    if {row['member_id'] for row in rows} != slots - old_slots:
        raise ValueError('Call-borrowed admission changed unrelated original declarations')
    if (old['handle_owners'] != plan['handle_owners'] or old['type_owners'] != plan['type_owners']
            or old['support_type_owners'] != plan['support_type_owners']):
        raise ValueError('Call-borrowed batch changed type ownership')
    module = next(row for row in plan['modules'] if row['name'] == 'Geometry')
    text = Path(module['interface']).read_text(encoding='utf-8')
    signatures = []
    for row in rows:
        contract = row['call_borrowed_transients']
        parameter = contract['parameters'][0]
        if (row['receiver'] != 'GCPnts_AbscissaPoint' or row['owner'] != 'Geometry'
                or plan['handle_owners'].get('Handle_' + parameter['target']) != 'Geometry'
                or len(row['variants']) != 1):
            raise ValueError('Original Length identity or unique Handle owner missing')
        variant = row['variants'][0]
        # Inspect normalized generated input text only. No SWIG or compiler is invoked.
        local = parameter['local']
        pin = 'const opencascade::handle<' + parameter['target'] + '> ' + local + '(theC);'
        call = 'return GCPnts_AbscissaPoint::Length(static_cast<const ' + parameter['target'] + '&>(*' + local + ')'
        selector = variant['selector']
        action_name = selector.split('(', 1)[0].split('::')[-1]
        actions = [line for line in text.splitlines() if 'double ' + action_name + '(' in line and pin in line]
        if (len(actions) != 1 or actions[0].count(call) != 1
                or f'if ({local}.IsNull()) throw OCCTBinding::GuardNullObject' not in actions[0]
                or f'OCCT_AUTO_EXCEPTION(OCCTBinding::RecordMemberCall("{variant["binding_id"]}");)' not in text):
            raise ValueError('Actual Length input lacks local pin, null guard, original call or exception trace')
        original = next(method for record in index['records'] if record['qualified_name'] == row['receiver']
                        for method in record['methods'] if method['signature'] == row['signature'])
        mapped_parameters = []
        for position, (spelling, native) in enumerate(zip(variant['parameter_types'], original['parameters'])):
            managed_type = ('Handle_' + parameter['target'] if position == parameter['index'] else
                            managed_parameter(spelling, config['rid'], index['enums']))
            mapped_parameters.append(managed_type + ' ' + native['name'])
        parameters = ', '.join(mapped_parameters)
        signatures.append('public static double Length(' + parameters + ');')
    # Previously implemented source-only categories remain in the same cumulative input.
    for key in ('scalar_reference_setters', 'bounded_stream_captures', 'value_reference_setters',
                'omitted_default_scalar_pointers', 'feature_form_state_contract', 'native_exception_origin_contract',
                'scoped_callback_contracts', 'shape_set_stream_contracts', 'owned_iterator_contracts'):
        if old[key] != plan[key]:
            raise ValueError('Earlier cumulative source contract changed: ' + key)
    state.update(status='passed_call_borrowed_transient_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms),
                 previous_forms_preserved=len(previous), new_slots=8, new_forms=8,
                 contracts=contracts, exact_CSharp_signatures=signatures,
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                               for name in ('index', 'discovery', 'config', 'binding-plan')})
    write_json(root / 'consumption-contract.json', dict(managed_type='OCCT.GCPnts_AbscissaPoint',
        owner='Geometry', exact_CSharp_signatures=signatures, contracts=contracts, verification='source_inputs_only'))
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'forms', 'new_slots', 'new_forms')})

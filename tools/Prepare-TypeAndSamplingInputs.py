"""Prepare exact native type helpers and synchronous UniformAbscissa Handle inputs."""
from collections import Counter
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
from occtwrap.emit import emit, identifier
from occtwrap.policy import bare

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
            or old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']
            or len(slots - old_slots) != 16 or len(forms.keys() - previous.keys()) != 32):
        raise ValueError('Expected16 original UniformAbscissa slots/32 forms and unchanged denominator/prior forms')
    for key in ('handle_owners', 'type_owners', 'support_type_owners', 'surface_property_contract',
                'scalar_reference_setters', 'bounded_stream_captures', 'value_reference_setters',
                'omitted_default_scalar_pointers', 'feature_form_state_contract', 'native_exception_origin_contract',
                'scoped_callback_contracts', 'shape_set_stream_contracts', 'owned_iterator_contracts'):
        if old[key] != plan[key]:
            raise ValueError('Previous ownership/source contract changed: ' + key)
    rows = [row for row in plan['members'] if row.get('receiver') == 'GCPnts_UniformAbscissa' and row.get('call_borrowed_transients')]
    if len(rows) != 16 or {row['member_id'] for row in rows} != slots - old_slots:
        raise ValueError('Unrelated original declarations entered the batch')
    exact = plan['exact_native_type_contract']
    if exact['actions'] != len(plan['handle_owners']):
        raise ValueError('Each approved Handle requires one exact native predicate')
    counts = Counter(row['owner'] for row in exact['types'])
    texts = {module['name']: Path(module['interface']).read_text(encoding='utf-8') for module in plan['modules']}
    for owner, text in texts.items():
        count = counts[owner]
        if (text.count('static bool IsExactNativeType(') != count
                or text.count('const opencascade::handle<Standard_Transient> OCCT_exactTypeSource(value);') != count
                or text.count('throw OCCTBinding::GuardNullObject("Null exact-type source Handle");') != count):
            raise ValueError('Actual exact-type input lacks unique root Handle pin/null guard')
    for rule in exact['types']:
        native = rule['native_type']
        aliases = {**plan['nested_record_adapters'], **plan['persistent_template_adapters'],
                   **plan['concrete_template_adapters']}
        target = aliases.get(native, native)
        text = texts[rule['owner']]
        if target != native and 'using ' + target + ' = ::' + native + ';' not in text:
            raise ValueError('Exact-type native alias lacks its original declaration identity: ' + native)
        if (plan['handle_owners'].get('Handle_' + identifier(rule['native_type'])) != rule['owner']
                or text.count('return typeid(*OCCT_exactTypeSource.get()) == typeid(' + target + ');') != 1):
            raise ValueError('Exact-type target identity differs from original owning Handle')
    signatures = []
    for row in rows:
        contract = row['call_borrowed_transients']
        parameter = contract['parameters'][0]
        for variant in row['variants']:
            parameters = ['Handle_' + parameter['target'] + ' theC']
            original = next(method for record in index['records'] if record['qualified_name'] == row['receiver']
                            for method in record['methods'] if method['signature'] == row['signature'])
            parameters += [bare(native['type']) + ' ' + native['name'] for native in original['parameters'][1:variant['arity']]]
            constructor = '::GCPnts_UniformAbscissa(' in row['signature']
            signatures.append('public ' + ('GCPnts_UniformAbscissa' if constructor else 'void Initialize') + '(' + ', '.join(parameters) + ');')
    state.update(status='passed_exact_type_and_uniform_abscissa_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms), previous_forms_preserved=len(previous),
                 new_slots=16, new_forms=32, exact_native_type_actions=exact['actions'], exact_type_contract=exact,
                 uniform_contracts=[row for row in plan['call_borrowed_transient_contracts'] if row['type'] == 'GCPnts_UniformAbscissa'],
                 exact_CSharp_signatures=signatures, input_hashes={name: sha256(root / 'inputs' / (name + '.json'))
                    for name in ('index', 'discovery', 'config', 'binding-plan')})
    write_json(root / 'consumption-contract.json', dict(exact_type_contract=exact, UniformAbscissa_signatures=signatures,
        uniform_contracts=state['uniform_contracts'], verification='source_inputs_only'))
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({name: state.get(name) for name in ('status', 'input_members', 'denominator', 'forms', 'new_slots', 'new_forms', 'exact_native_type_actions')})

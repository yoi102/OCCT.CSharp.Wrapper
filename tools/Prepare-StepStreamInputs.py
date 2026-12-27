"""Prepare original STEP ReadStream methods using the owning NativeMemoryStream input."""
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
    old_ids = {row['member_id'] for row in old['members']}
    new_ids = {row['member_id'] for row in plan['members']}
    rows = [row for row in plan['members'] if row['receiver'] == 'STEPControl_Reader'
            and row.get('stream_arguments', {}).get('source_family') == 'reviewed_STEP_reader_native_dispatch']
    if (not previous.keys() <= forms.keys() or not old_ids <= new_ids or len(new_ids - old_ids) != 2
            or len(forms.keys() - previous.keys()) != 2 or len(rows) != 2
            or {row['member_id'] for row in rows} != new_ids - old_ids
            or old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']):
        raise ValueError('Expected exactly two original ReadStream slots/forms, unchanged prior forms and denominator')
    for key in ('handle_owners', 'type_owners', 'support_type_owners', 'surface_property_contract',
                'exact_native_type_contract', 'call_borrowed_transient_contracts', 'runtime_version_contract'):
        if old[key] != plan[key]:
            raise ValueError('Prior type owner or source contract changed: ' + key)
    text = Path(next(module for module in plan['modules'] if module['name'] == 'STEP')['interface']).read_text(encoding='utf-8')
    if '#include "BindingStepStreams.hxx"' not in text:
        raise ValueError('STEP input lacks native work-library lifetime guard')
    for row in rows:
        variant, = row['variants']
        params = ', theParams' if len(variant['parameter_types']) == 3 else ''
        call = '$self->ReadStream(theName' + params + ', theIStream.Input())'
        lines = [line for line in text.splitlines() if call in line]
        if (len(lines) != 1 or lines[0].count(call) != 1 or 'OCCTBinding::ReviewedStepStreamLibrary(*$self)' not in lines[0]
                or variant['result'] != 'IFSelect_ReturnStatus'
                or variant['parameter_types'][-1] != 'const OCCTBinding::NativeMemoryStream &'
                or 'OCCT_AUTO_EXCEPTION(OCCTBinding::RecordMemberCall("' + variant['binding_id'] + '");)' not in text):
            raise ValueError('STEP input lacks unchanged path, stream, native result, dispatch guard or exception trace')
    signatures = ['public IFSelect_ReturnStatus ReadStream(string theName, NativeMemoryStream theIStream);',
                  'public IFSelect_ReturnStatus ReadStream(string theName, DESTEP_Parameters theParams, NativeMemoryStream theIStream);']
    state.update(status='passed_STEP_reader_stream_inputs_only', input_members=plan['coverage']['emitted_members'],
                 denominator=plan['coverage']['candidate_public_members'], forms=len(forms), previous_forms_preserved=len(previous),
                 new_slots=2, new_forms=2, contracts=plan['step_stream_contracts'], exact_CSharp_signatures=signatures,
                 input_hashes={name: sha256(root / 'inputs' / (name + '.json')) for name in ('index','discovery','config','binding-plan')})
    write_json(root / 'consumption-contract.json', dict(managed_type='OCCT.STEPControl_Reader',owner='STEP',
        exact_CSharp_signatures=signatures, contracts=state['contracts'], verification='source_inputs_only'))
except BaseException as error:
    state.update(status='failed',error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json',state)
print({name:state.get(name) for name in ('status','input_members','denominator','forms','new_slots','new_forms')})

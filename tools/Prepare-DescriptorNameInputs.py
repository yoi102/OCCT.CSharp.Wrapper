"""Prepare Standard_Type.Name as an independent string under its owning Handle."""
from pathlib import Path
import argparse
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace / 'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,source_inventory
from occtwrap.source_batches import cumulative_config
from occtwrap.member_evidence import variants
from occtwrap.emit import emit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base-inputs',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(parents=True,exist_ok=False)
state = dict(status='in_progress',started_at=now(),source_workspace=str(workspace),source_fingerprint=source_inventory(workspace)['fingerprint'],
    Clang_invocations=0,SWIG='not_run',wrapper_syntax_compile='not_run',native_compile='not_run',managed_compile='not_run',unit_tests='not_run',runtime='not_run',packages='not_run')
write_json(root / 'checks.json',state)
try:
    base = args.base_inputs.resolve(strict=True)
    index,discovery,old,prior = [read_json(base / (name + '.json')) for name in ('index','discovery','binding-plan','config')]
    config = cumulative_config(read_json(workspace / 'generator/config/production.json'),prior,read_json(base.parent / 'checks.json'))
    config['source_fingerprint'] = state['source_fingerprint']
    emit(workspace,config,discovery,index,root / 'inputs')
    plan = read_json(root / 'inputs/binding-plan.json')
    for name,data in (('index',index),('config',config),('discovery',discovery)):
        write_json(root / 'inputs' / (name + '.json'),data)
    previous,forms = variants(old),variants(plan)
    previous_rows = {row['member_id']:row for row in old['members']}
    new_rows = {row['member_id']:row for row in plan['members']}
    if (not previous.keys() <= forms.keys() or len(forms.keys() - previous.keys()) != 1
            or not previous_rows.keys() <= new_rows.keys() or len(new_rows.keys() - previous_rows.keys()) != 1
            or any(new_rows[key] != row for key,row in previous_rows.items())
            or old['coverage']['candidate_public_members'] != plan['coverage']['candidate_public_members']):
        raise ValueError('Descriptor Name must add one original member/form and preserve all prior input contracts')
    row, = [row for key,row in new_rows.items() if key not in previous_rows]
    if (row['receiver'] != 'Standard_Type' or row['signature'] != 'Standard_Type::Name() const'
            or row['type'] != 'Handle_Standard_Type' or row['owner'] != 'Foundation'
            or not row['owned_cstring'].get('nonnull') or row['variants'][0]['result'] != 'std::string'):
        raise ValueError('Original owning descriptor Name string mapping absent')
    for key in ('handle_owners','type_owners','support_type_owners','persistence_callback_contracts',
                'step_stream_contracts','runtime_version_contract','surface_property_contract','exact_native_type_contract'):
        if old[key] != plan[key]:
            raise ValueError('Descriptor Name changed a prior support/owner contract: ' + key)
    text = Path(next(module for module in plan['modules'] if module['name'] == 'Foundation')['interface']).read_text(encoding='utf-8')
    call = 'return OCCTBinding::CopyNonNullCString(static_cast<const Standard_Type&>(**$self).Name());'
    lines = [line for line in text.splitlines() if call in line]
    if len(lines) != 1 or 'std::string Name() const' not in lines[0] or '$self->IsNull()' not in lines[0]:
        raise ValueError('Actual descriptor input lacks original call, Handle guard or independent nonnull copy')
    variant, = row['variants']
    if 'OCCT_AUTO_EXCEPTION(OCCTBinding::RecordMemberCall("' + variant['binding_id'] + '");)' not in text:
        raise ValueError('Name original member lacks normal exception/trace input')
    state.update(status='passed_descriptor_Name_inputs_only',input_members=plan['coverage']['emitted_members'],denominator=plan['coverage']['candidate_public_members'],
        forms=len(forms),previous_forms_preserved=len(previous),new_slots=1,new_forms=1,contract=row,
        exact_CSharp_signature='public string Name();',managed_type='OCCT.Handle_Standard_Type',
        input_hashes={name:sha256(root / 'inputs' / (name + '.json')) for name in ('index','discovery','config','binding-plan')})
    write_json(root / 'consumption-contract.json',dict(managed_type=state['managed_type'],exact_CSharp_signature=state['exact_CSharp_signature'],
        owner='Foundation',contract=row,verification='source_inputs_only'))
except BaseException as error:
    state.update(status='failed',error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json',state)
print({name:state.get(name) for name in ('status','input_members','denominator','forms','new_slots','new_forms')})

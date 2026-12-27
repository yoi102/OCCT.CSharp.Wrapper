"""Prepare persistence virtual callback source/support and unchanged public API inputs."""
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
from occtwrap.persistence_callbacks import STATE_METHODS,XML_METHODS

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
    plan = emit(workspace,config,discovery,index,root / 'inputs')
    plan = read_json(root / 'inputs/binding-plan.json')
    for name,data in (('index',index),('config',config),('discovery',discovery)):
        write_json(root / 'inputs' / (name + '.json'),data)
    previous,forms = variants(old),variants(plan)
    for key in ('members','coverage','handle_owners','type_owners','surface_property_contract','exact_native_type_contract',
                'call_borrowed_transient_contracts','runtime_version_contract','step_stream_contracts'):
        if plan[key] != old[key]:
            raise ValueError('Persistence callback support changed a previous original contract: ' + key)
    if previous.keys() != forms.keys():
        raise ValueError('Persistence callback support changed original public forms')
    contracts = plan['persistence_callback_contracts']
    if len(contracts) != 25 or sum(row['document'] for row in contracts) != 8:
        raise ValueError('Expected8 document and17 attribute driver families')
    texts = {module['name']:Path(module['interface']).read_text(encoding='utf-8') for module in plan['modules']}
    support = plan['scoped_callback_support']
    native_headers = {row['filename']:Path(row['path']).read_text(encoding='utf-8') for row in support['native_headers']}
    managed_sources = {row['module']:Path(row['path']).read_text(encoding='utf-8') for row in support['managed_sources'] if row['module'] in ('OCAF','XDE')}
    factories = []
    for row in contracts:
        native,owner = row['type'],row['owner']
        if plan['handle_owners'].get('Handle_' + native) != owner:
            raise ValueError('Persistence callback original Handle has no unique owner')
        header = native_headers['OCCT' + owner + 'PersistenceCallbacks.hxx']
        block_start = header.index('class ' + native + 'ScopedPersistence final')
        block = header[block_start:header.index('\n};',block_start)]
        count = 1 if row['document'] else 2
        if (block.count(' override {') != count or block.count('ScopedCallbackFrame frame(') != count
                or block.count('PersistenceArgumentScope arguments(') != count):
            raise ValueError('Actual persistence support lacks native overrides/frame lifetime')
        expected_base = 'AttributeDrivers' if row['document'] else 'Paste'
        if block.count('this->' + native + '::' + expected_base + '(') != count:
            raise ValueError('Original base dispatch must remain explicitly qualified')
        if 'ScopedCallbackRegistration<Handle_' + native + '>' not in managed_sources[owner]:
            raise ValueError('Managed owning callback registration absent')
        if 'new ScopedCallbackRegistration<Handle_' + native + '>' not in managed_sources[owner]:
            raise ValueError('Managed factory lacks native Handle registration')
        if 'Create' + native not in texts[owner]:
            raise ValueError('Factory missing from actual SWIG input')
        args = ('TCollection_ExtendedString copyright, ' if row['copyright'] else
                'Handle_Message_Messenger messenger, ' if not row['document'] else '')
        factories.append(dict(owner=owner,managed_type='PersistenceCallbacks' if owner == 'OCAF' else 'XdePersistenceCallbacks',
            native_type=native,kind=row['kind'],signature='public static ScopedCallbackRegistration<Handle_' + native + '> Create' + native + '(' + args + 'Action<PersistenceCallbackState> callback);'))
    expected_owners = {**old['support_type_owners'],**{name:'OCAF' for name in ('PersistenceCallbackState','PersistenceXmlNode','OCAFPersistenceFactory','PersistenceCallbacks')},
                       **{name:'XDE' for name in ('XDEPersistenceFactory','XdePersistenceCallbacks')}}
    if plan['support_type_owners'] != expected_owners:
        raise ValueError('Persistence helper type owners differ from expected unique module owners')
    core = (workspace / 'native/common/PersistenceCallbacks.hxx').read_text(encoding='utf-8')
    if ('RequireScopedCallbackState(registration, context, kind)' not in core or 'provider.currentArguments = nullptr;' not in core
            or 'LDOM_Node node;' not in core or 'return StorageMap().Add(value);' not in core
            or 'return RetrievalMap().Find(key);' not in core):
        raise ValueError('Callback/relocation/XML state lacks scoped lifetime or original map operations')
    contract = dict(factories=factories,state_methods=[dict(result=r,name=n,parameters=p) for r,n,p in STATE_METHODS],
        xml_node_methods=[dict(result=r,name=n,parameters=p) for r,n,p in XML_METHODS],
        callback_actions=42,factory_count=25,original_slot_addition=0,
        callback_scope='Existing ScopedCallbackRegistration/ScopedCallbackScope with independent native Handle Share and original managed error propagation',
        relocation_contract='Original tables retained only by current native Paste stack; operations require active frame token; qualified base Paste receives same table',
        standalone_relocation_proxy='pending_existing_template_inheritance_qualification',
        TDF_attribute_virtual_callbacks='pending_separate_NewEmpty_Restore_Paste_contract',verification='source_inputs_only')
    state.update(status='passed_persistence_driver_callback_inputs_only',input_members=plan['coverage']['emitted_members'],denominator=plan['coverage']['candidate_public_members'],
        forms=len(forms),previous_forms_preserved=len(previous),new_slots=0,new_forms=0,callback_actions=42,factory_count=25,state_actions=len(STATE_METHODS),xml_node_actions=len(XML_METHODS),
        contract=contract,input_hashes={name:sha256(root / 'inputs' / (name + '.json')) for name in ('index','discovery','config','binding-plan')})
    write_json(root / 'consumption-contract.json',contract)
except BaseException as error:
    state.update(status='failed',error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json',state)
print({name:state.get(name) for name in ('status','input_members','denominator','forms','factory_count','callback_actions','state_actions','xml_node_actions')})

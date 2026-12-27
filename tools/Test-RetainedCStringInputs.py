"""Migrate unsafe temporary CString forms to explicit stable symbols; SWIG only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import os
import re
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,source_inventory,tool_environment,sdk_inventory,run_logged
from occtwrap.source_batches import cumulative_config
from occtwrap.emit import emit
from occtwrap.member_evidence import generated,variants
from occtwrap.surface import opaque_generated_types
from occtwrap.projects import emit_native_plan

parser=argparse.ArgumentParser(description=__doc__)
for name in ('descriptor','base-inputs','output'):parser.add_argument('--'+name,type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use isolated configured cache source/output directories')
root.mkdir(parents=True,exist_ok=False)
state={'status':'in_progress','started_at':now(),'source_fingerprint':source_inventory(workspace)['fingerprint'],
       'scope':'Source-qualified retained CString call-form migration and affected-module SWIG only',
       'Clang_invocations':0,'wrapper_syntax_compile':'not_run','native_compile':'not_run',
       'managed_compile':'not_run','runtime':'not_run','packages':'not_run'}
write_json(root/'checks.json',state)
try:
    inputs=args.base_inputs.resolve(strict=True)
    index,discovery=read_json(inputs/'index.json'),read_json(inputs/'discovery.json')
    config=cumulative_config(read_json(workspace/'generator/config/production.json'),
                             read_json(inputs/'config.json'),read_json(inputs.parent/'checks.json'))
    config['source_fingerprint']=state['source_fingerprint']
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    if (config['production_toolchain']['fingerprint']!=lock['fingerprint']
            or sha256(Path(descriptor['tools']['swig']['path']))!=lock['identity']['tools']['swig']['sha256']
            or sdk_inventory(Path(descriptor['swig_library']))!=lock['identity']['tools']['swig_library']):
        raise ValueError('Frozen production SWIG/toolchain changed')
    print('emit-explicit-retained-CString-symbol-migration-no-compilation',flush=True)
    plan=emit(workspace,config,discovery,index,root/'inputs')
    for name,value in [('index',index),('config',config),('discovery',discovery)]:write_json(root/'inputs'/(name+'.json'),value)
    old=read_json(inputs/'binding-plan.json')
    before,after=variants(old),variants(plan)
    prior_contracts={(row['receiver'],row['signature']) for row in old.get('retained_cstring_contracts',[])}
    contracts={(row['receiver'],row['signature']):row for row in plan['retained_cstring_contracts']}
    changed=contracts.keys()-prior_contracts
    retired=[before[key] for key in before.keys()-after.keys()]
    replacements=[after[key] for key in after.keys()-before.keys()]
    if (not changed or {(row['receiver'],row['signature']) for row in retired}!=changed
            or {(row['receiver'],row['signature']) for row in replacements}!=changed
            or len(retired)!=len(replacements)
            or {row['member_id'] for row in old['members']}!={row['member_id'] for row in plan['members']}
            or plan['coverage']['candidate_public_members']!=old['coverage']['candidate_public_members']):
        raise ValueError('Migration changed native member coverage or unrelated call forms')
    identities=lambda row:(row['member_id'],row['arity'])
    replacement_forms={identities(row):row for row in replacements}
    if len(replacement_forms)!=len(replacements):raise ValueError('Ambiguous retained CString replacement forms')
    for row in retired:
        key=(row['receiver'],row['signature'])
        index=contracts[key]['parameter_index']
        expected=list(row['parameter_types'])
        if index>=len(expected) or expected[index]!='const char *':
            raise ValueError('Retired argument is not the unsafe call-borrowed CString')
        expected[index]='const OCCTBinding::Utf8Symbol &'
        replacement=replacement_forms.get(identities(row))
        if (not replacement or replacement['parameter_types']!=expected or replacement['result']!=row['result']):
            raise ValueError('Migration changed an unrelated argument, result, or native arity')
    write_json(root/'call-form-migration.json',{'status':'source_migration_qualified_not_runtime_tested',
        'retired_temporary_string_forms':retired,'stable_symbol_forms':replacements,
        'unchanged_forms':len(before.keys()&after.keys()),'native_member_ids_preserved':True,
        'string_overload_retained':False,'symbols_process_lifetime':True})
    module_names={row['owner'] for row in replacements}
    if not prior_contracts:module_names.add('Foundation')
    state.update(status='passed_retained_CString_inputs_only',migrated_slots=len(changed),
        input_members=plan['coverage']['emitted_members'],denominator=plan['coverage']['candidate_public_members'],
        forms=len(after),previous_forms=len(before),unchanged_forms=len(before.keys()&after.keys()),
        SWIG_modules=sorted(module_names),migration={'path':str(root/'call-form-migration.json'),'sha256':sha256(root/'call-form-migration.json')})
    write_json(root/'checks.json',state)
    modules=[module for module in plan['modules'] if module['name'] in module_names]
    stage=root/'generated'
    environment=tool_environment(descriptor)
    environment['SWIG_LIB']=descriptor['swig_library']
    os.environ.update(environment)
    def generate_module(module):
        name=module['name']
        cs,cpp=stage/'csharp'/name,stage/'cpp'/name
        cs.mkdir(parents=True)
        cpp.mkdir(parents=True)
        print('SWIG-'+name+'-retained-CString-no-compilation',flush=True)
        run_logged([descriptor['tools']['swig']['path'],'-c++','-csharp','-Igenerator/interfaces',
                    '-I'+str(root/'inputs/interfaces'),'-namespace',config['namespace'],'-dllimport',module['bridge'],
                    '-outdir',str(cs),'-o',str(cpp/(name+'_wrap.cxx')),module['interface']],workspace,environment,root,'swig-'+name)
        if re.search(r'\bWarning\s+\d+:',(root/('swig-'+name+'.log')).read_text(encoding='utf-8',errors='replace')):
            raise ValueError(name+' SWIG has unreviewed warnings')
        if opaque_generated_types(cs):raise ValueError(name+' SWIG emitted an opaque public type')
    with ThreadPoolExecutor(max_workers=2) as executor:list(executor.map(generate_module,modules))
    focused={'modules':modules,'members':[row for row in plan['members'] if row['owner'] in module_names]}
    attribution=generated(focused,stage,root)
    write_json(root/'generated-members.json',attribution)
    if attribution['status']!='generated_members_attributed':raise ValueError('Affected native/PInvoke/CSharp attribution is incomplete')
    emit_native_plan(stage/'modules.cmake',plan,discovery)
    state.update(status='passed_retained_CString_inputs_and_affected_SWIG_only',generated_members=len(focused['members']),
                 generated_forms=len(variants(focused)),attribution={'path':str(root/'generated-members.json'),'sha256':sha256(root/'generated-members.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','migrated_slots','input_members','denominator','SWIG_modules')})

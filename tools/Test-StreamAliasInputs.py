"""Admit observed stream categories and generate the affected SWIG modules."""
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
for name in ('descriptor','base-inputs','observations','output'):parser.add_argument('--'+name,type=Path,required=True)
parser.add_argument('--emit-only',action='store_true')
parser.add_argument('--category',choices=('aliases','arguments'),default='aliases')
parser.add_argument('--contexts',type=Path)
args=parser.parse_args()
category='stream_alias' if args.category=='aliases' else 'memory_stream'
bundle_key='stream_alias_captures' if args.category=='aliases' else 'native_memory_streams'
contract_key='stream_alias_contracts' if args.category=='aliases' else 'stream_argument_contracts'
observed_category='stream_alias' if args.category=='aliases' else 'stream_arguments'
allowed=resolve_cache_root(workspace);root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(parents=True,exist_ok=False)
state={'status':'in_progress','started_at':now(),'source_fingerprint':source_inventory(workspace)['fingerprint'],
    'scope':category+' original source qualification and affected-module SWIG only','Clang_invocations_in_this_step':0,
    'wrapper_syntax_compile':'not_run','native_compile':'not_run','managed_compile':'not_run','runtime':'not_run','packages':'not_run'}
write_json(root/'checks.json',state)
try:
    inputs=args.base_inputs.resolve(strict=True)
    index,discovery=read_json(inputs/'index.json'),read_json(inputs/'discovery.json')
    observation_state=read_json(args.observations.parent/'checks.json')
    if (observation_state['status']!='passed_original_'+observed_category+'_CString_AST_observations_only'
            or observation_state['observations']['sha256']!=sha256(args.observations)):
        raise ValueError('Successful original stream-alias AST receipt required')
    index[bundle_key]=read_json(args.observations)
    if args.contexts:index['stream_call_contexts']=read_json(args.contexts)
    config=cumulative_config(read_json(workspace/'generator/config/production.json'),read_json(inputs/'config.json'),read_json(inputs.parent/'checks.json'))
    config['source_fingerprint']=state['source_fingerprint']
    descriptor=read_json(args.descriptor);lock=read_json(workspace/'versions/production/win-x64.lock.json')
    if (config['production_toolchain']['fingerprint']!=lock['fingerprint']
            or sha256(Path(descriptor['tools']['swig']['path']))!=lock['identity']['tools']['swig']['sha256']
            or sdk_inventory(Path(descriptor['swig_library']))!=lock['identity']['tools']['swig_library']):
        raise ValueError('Frozen SWIG/toolchain changed')
    print('emit-source-qualified-'+category+'-batch-no-compilation',flush=True)
    plan=emit(workspace,config,discovery,index,root/'inputs')
    for name,value in [('index',index),('config',config),('discovery',discovery)]:write_json(root/'inputs'/(name+'.json'),value)
    old=read_json(inputs/'binding-plan.json')
    if not variants(old).keys()<=variants(plan).keys():raise ValueError('An existing original call form disappeared')
    if plan['coverage']['candidate_public_members']!=old['coverage']['candidate_public_members']:
        raise ValueError('Stream capture changed the original declaration denominator')
    old_ids={r['member_id'] for r in old['members']};added=[r for r in plan['members'] if r['member_id'] not in old_ids]
    contracts=plan[contract_key]
    if not added or any(r['signature'] not in contracts for r in added):raise ValueError('New slots lack original stream alias contracts')
    names={r['owner'] for r in added}
    if args.category=='arguments':names.add('Foundation')
    write_json(root/'new-members.json',added)
    state.update(status='passed_'+category+'_inputs_only',category=category,original_methods=len(contracts),new_input_slots=len(added),
        input_members=plan['coverage']['emitted_members'],denominator=plan['coverage']['candidate_public_members'],
        forms=len(variants(plan)),previous_forms_preserved=len(variants(old)),SWIG_modules=sorted(names),
        observations={'path':str(args.observations),'sha256':sha256(args.observations)})
    write_json(root/'checks.json',state)
    if not args.emit_only:
        modules=[m for m in plan['modules'] if m['name'] in names];stage=root/'generated'
        environment=tool_environment(descriptor);environment['SWIG_LIB']=descriptor['swig_library'];os.environ.update(environment)
        def generate_module(module):
            name=module['name'];cs=stage/'csharp'/name;cpp=stage/'cpp'/name;cs.mkdir(parents=True);cpp.mkdir(parents=True)
            print('SWIG-'+name+'-'+category+'-batch-no-compilation',flush=True)
            run_logged([descriptor['tools']['swig']['path'],'-c++','-csharp','-Igenerator/interfaces','-I'+str(root/'inputs/interfaces'),
                '-namespace',config['namespace'],'-dllimport',module['bridge'],'-outdir',str(cs),'-o',str(cpp/(name+'_wrap.cxx')),module['interface']],workspace,environment,root,'swig-'+name)
            if re.search(r'\bWarning\s+\d+:',(root/('swig-'+name+'.log')).read_text(encoding='utf-8',errors='replace')):
                raise ValueError(name+' SWIG emitted unreviewed warnings')
            if opaque_generated_types(cs):raise ValueError(name+' SWIG emitted opaque public types')
        with ThreadPoolExecutor(max_workers=2) as executor:list(executor.map(generate_module,modules))
        focused={'modules':modules,'members':[r for r in plan['members'] if r['owner'] in names]}
        attribution=generated(focused,stage,root);write_json(root/'generated-members.json',attribution)
        if attribution['status']!='generated_members_attributed':raise ValueError('Actual native/PInvoke/CSharp attribution incomplete')
        emit_native_plan(stage/'modules.cmake',plan,discovery)
        state.update(status='passed_'+category+'_inputs_and_affected_SWIG_only',generated_members=len(focused['members']),
            generated_forms=len(variants(focused)),attribution={'path':str(root/'generated-members.json'),'sha256':sha256(root/'generated-members.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error));raise
finally:
    state['finished_at']=now();write_json(root/'checks.json',state)
print({k:state.get(k) for k in ('status','original_methods','new_input_slots','input_members','denominator','SWIG_modules')})

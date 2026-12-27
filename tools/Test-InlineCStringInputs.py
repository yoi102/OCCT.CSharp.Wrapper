"""Qualify the complete replayed inline literal category and focused SWIG only."""
from pathlib import Path
from collections import defaultdict
import argparse
import os
import re
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import Record,Method,Parameter,read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,source_inventory,tool_environment,sdk_inventory,run_logged
from occtwrap.source_batches import cumulative_config
from occtwrap.emit import emit,_value,_handle,_namespace,identifier,scoped
from occtwrap.immutable_strings import qualify
from occtwrap.inline_cstrings import candidates,verify_declarations
from occtwrap.type_names import normalize_index_types,assign_type_owners
from occtwrap.policy import Policy,references
from occtwrap.containers import discover_instances
from occtwrap.source import topological_order
from occtwrap.header_context import prerequisites,ordered_headers
from occtwrap.nested_records import lower,native_alias
from occtwrap.enum_abi import emit_enum
from occtwrap.ownership import owner_policy
from occtwrap.member_evidence import generated,variants
from occtwrap.surface import opaque_generated_types
from occtwrap.overloads import arities

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--base-inputs',type=Path,required=True)
parser.add_argument('--replay',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'source_fingerprint':source_inventory(workspace)['fingerprint'],
    'scope':'Whole inline C-string category classification from existing raw AST, admitted literal source inputs and focused SWIG only',
    'syntax_only':'not_run','native_compile':'not_run','managed_compile':'not_run','runtime':'not_run','packages':'not_run'}
write_json(root/'checks.json',state)
try:
    inputs=args.base_inputs.resolve(strict=True)
    prior=read_json(inputs/'index.json')
    discovery=read_json(inputs/'discovery.json')
    replay=read_json(args.replay/'checks.json')
    if (replay['status']!='passed_original_inline_cstring_AST_replay_only'
            or replay['base_index']['sha256']!=sha256(inputs/'index.json')
            or sha256(Path(replay['output_index']['path']))!=replay['output_index']['sha256']):
        raise ValueError('Whole inline C-string AST replay is not qualified')
    index=read_json(Path(replay['output_index']['path']))
    candidate=candidates(prior)
    replayed={}
    for evidence in replay['batches']:
        if sha256(Path(evidence['path']))!=evidence['sha256']:raise ValueError('Raw AST batch evidence changed')
        batch=read_json(Path(evidence['path']))
        for key in ('original_command','raw_AST','source'):
            if sha256(Path(batch[key]['path']))!=batch[key]['sha256']:raise ValueError('Original raw AST provenance changed')
        for row in batch['methods']:
            if row['native_symbol'] in replayed:raise ValueError('Repeated replayed native symbol')
            replayed[row['native_symbol']]=row
    if replayed.keys()!=candidate.keys():raise ValueError('Inline C-string source classification is incomplete')
    verify_declarations(prior,index,replayed)
    config=cumulative_config(read_json(workspace/'generator/config/production.json'),read_json(inputs/'config.json'),read_json(inputs.parent/'checks.json'))
    config['source_fingerprint']=state['source_fingerprint']
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    if config['production_toolchain']['fingerprint']!=lock['fingerprint']:raise ValueError('Measured toolchain changed')
    if sha256(Path(descriptor['tools']['swig']['path']))!=lock['identity']['tools']['swig']['sha256']:raise ValueError('Frozen SWIG changed')
    if sdk_inventory(Path(descriptor['swig_library']))!=lock['identity']['tools']['swig_library']:raise ValueError('SWIG library changed')
    environment=tool_environment(descriptor)
    os.environ.update(environment)
    print('emit-cumulative-inline-literal-inputs-no-compilation',flush=True)
    plan=emit(workspace,config,discovery,index,root/'inputs')
    for name,value in [('index',index),('config',config),('discovery',discovery)]:write_json(root/'inputs'/(name+'.json'),value)
    old_plan=read_json(inputs/'binding-plan.json')
    if not variants(old_plan).keys()<=variants(plan).keys():raise ValueError('An existing native call form disappeared')
    old_ids={r['member_id'] for r in old_plan['members']}
    chosen=[r for r in plan['members'] if r['member_id'] not in old_ids]
    signatures={r['signature'] for r in replayed.values() if r['origin']}
    if not chosen or any(r['signature'] not in signatures for r in chosen):raise ValueError('An unrelated native input category changed')
    if plan['coverage']['candidate_public_members']!=old_plan['coverage']['candidate_public_members']:raise ValueError('Original OCCT denominator changed')
    state.update(replay={'path':str(args.replay/'checks.json'),'sha256':sha256(args.replay/'checks.json')},
        classified_declarations=len(replayed),literal_declarations=len(signatures),dynamic_declarations=len(replayed)-len(signatures),
        new_members=len(chosen),old_forms_retained=len(variants(old_plan)),input_members=plan['coverage']['emitted_members'],
        denominator=plan['coverage']['candidate_public_members'])
    write_json(root/'checks.json',state)
    normalized=normalize_index_types(index)
    assign_type_owners(normalized,config)
    settings={**config,'qualified_owned_storage':{r['type'] for r in plan['owned_storage_contracts']},
        'qualified_inline_template_storage':{r['type'] for r in plan['inline_template_storage_contracts']},
        'qualified_owned_iterators':{r['type'] for r in plan['owned_iterator_contracts']}}
    policy=Policy(settings,[Record.from_json(r) for r in normalized['records']],normalized['enums'])
    policy.containers=discover_instances(policy,normalized)
    policy.immutable_cstrings=qualify(normalized,discovery,config)
    record_bindings=defaultdict(list)
    scope_bindings=defaultdict(list)
    scopes={(r['name'],r['module']):r for r in normalized['scopes']}
    for row in chosen:
        name=row['receiver']
        record=policy.records.get(name)
        methods=(policy.visible_methods(record) if record.transient else policy.declared_methods(record)) if record else [Method(**{**m,'parameters':[Parameter(**p) for p in m['parameters']]}) for m in scopes[(name,row['owner'])]['methods']]
        matches=[m for m in methods if m.signature==row['signature']]
        if len(matches)!=1:raise ValueError('Original literal declaration absent/ambiguous')
        binding=policy.method(record,matches[0])
        if binding.reason:raise ValueError('Focused literal binding rejected: '+str(binding.reason))
        used={v['arity'] for v in row['variants']}
        binding.parameter_alternatives=[p for p in arities(binding.parameters) if len(p) in used]
        binding.overload_aliases={a['arity']:{k:v for k,v in a.items() if k!='arity'} for a in row.get('managed_overload_aliases',[])}
        if record:record_bindings[name].append(binding)
        else:scope_bindings[(name,row['owner'])].append(binding)
    selected=set(record_bindings)
    enums=set()
    all_names=set(plan['type_owners'])|set(policy.enums)
    for bindings in [*record_bindings.values(),*scope_bindings.values()]:
        for binding in bindings:
            for spelling in [binding.result,*[p.type for p in binding.parameters]]:
                for name in references(spelling,all_names):
                    (selected if name in policy.records else enums).add(name)
    while True:
        closure=selected|{base for name in selected for base in policy.records[name].bases}
        if closure==selected:break
        selected=closure
    records={name:policy.records[name] for name in selected}
    graph={m['name']:set(m['depends_on']) for m in plan['modules']}
    selected_modules={r.module for r in records.values()}|{key[1] for key in scope_bindings}|{policy.enums[name]['module'] for name in enums}
    module_order=[m['name'] for m in plan['modules'] if m['name'] in selected_modules]
    interfaces=root/'interfaces'
    interfaces.mkdir()
    stage=root/'generated'
    focused=[]
    modules=[]
    print('focused-SWIG-entire-admitted-inline-literal-category',flush=True)
    for module in module_order:
        own={name:r for name,r in records.items() if r.module==module}
        headers=ordered_headers(sorted({r.header for r in records.values()}|{h for key in scope_bindings for h in scopes[key]['headers']}),prerequisites(config,discovery))
        lifetime=owner_policy(module,graph)
        lines=[f'%module OCCT{module}','%include "common/AutoSafety.i"','%include "common/Handle.i"',
            '%include "common/Utf8.i"','%include "common/Scalars.i"','%include "common/Containers.i"',
            '%{','#include <sstream>',*(['#include "OcafBindingOwners.hxx"'] if lifetime=='OCCTBinding::OcafOwnerPolicy' else []),
            *['#include <'+h+'>' for h in headers],'// OCCTWRAPPER_NESTED_NATIVE_ALIASES','%}','%nodefaultctor;','%nodefaultdtor;']
        lines+=['%import "'+dep+'.i"' for dep in module_order if dep in graph[module]]
        for name,r in own.items():
            if not r.transient:
                if '::' in name or r.concrete_template:lines.append('%rename('+identifier(name)+') '+name+';')
                lines.append('class '+native_alias(r)+';' if r.nested or r.concrete_template else scoped(name,'class '+r.name+';'))
            else:lines.append('class '+r.name+';')
        for name in sorted(enums):
            if policy.enums[name]['module']==module:lines+=emit_enum(policy.enums[name],config['rid'])
        for name in topological_order({name:{b for b in r.bases if b in own} for name,r in own.items()}):
            record=own[name]
            bindings=record_bindings.get(name,[])
            lines+=_handle(record,bindings,policy,focused,lifetime) if record.transient else _value(record,bindings,settings,focused,lifetime,enums=policy.enums)
        for key,bindings in scope_bindings.items():
            if key[1]==module:lines+=_namespace(scopes[key],bindings,focused)
        interface=interfaces/(module+'.i')
        interface.write_text(lower(lines,policy.records,headers),encoding='utf-8')
        cs,cpp=stage/'csharp'/module,stage/'cpp'/module
        cs.mkdir(parents=True);cpp.mkdir(parents=True)
        run_logged([descriptor['tools']['swig']['path'],'-c++','-csharp','-I'+str(workspace/'generator/interfaces'),
            '-I'+str(interfaces),'-namespace','OCCT','-dllimport','InlineCStringProbe.'+module+'.Native',
            '-outdir',str(cs),'-o',str(cpp/(module+'_wrap.cxx')),str(interface)],workspace,environment,root,'swig-'+module)
        if opaque_generated_types(cs) or re.search(r'\bWarning\s+\d+:',(root/('swig-'+module+'.log')).read_text(encoding='utf-8',errors='replace')):
            raise ValueError('Focused SWIG produced opaque types or unreviewed warnings: '+module)
        modules.append({'name':module,'bridge':'InlineCStringProbe.'+module+'.Native'})
    if variants({'members':focused}).keys()!=variants({'members':chosen}).keys():raise ValueError('Focused forms differ from complete input plan')
    attribution=generated({'members':focused,'modules':modules},stage,root)
    write_json(root/'generated-members.json',attribution)
    if attribution['status']!='generated_members_attributed':raise ValueError('Literal action/PInvoke/CSharp source attribution failed')
    state.update(status='passed_inline_cstring_inputs_and_focused_SWIG_only',focused_swig='passed',focused_modules=len(modules),
        focused_members=len(focused),focused_variants=len(variants({'members':focused})),
        attribution={'path':str(root/'generated-members.json'),'sha256':sha256(root/'generated-members.json')},cumulative_SWIG='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)

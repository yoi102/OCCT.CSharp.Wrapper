"""Restore an entire native-overload collision batch without a binary build."""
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
from occtwrap.overload_defaults import probe as probe_defaults,qualify as qualify_defaults
from occtwrap.overloads import arities
from occtwrap.type_names import normalize_index_types,assign_type_owners
from occtwrap.support_bases import qualify as qualify_bases
from occtwrap.policy import Policy,references
from occtwrap.containers import discover_instances
from occtwrap.source import topological_order
from occtwrap.header_context import prerequisites,ordered_headers
from occtwrap.nested_records import lower,native_alias
from occtwrap.enum_abi import emit_enum
from occtwrap.ownership import owner_policy
from occtwrap.member_evidence import generated,variants
from occtwrap.surface import opaque_generated_types

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--base-inputs',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--default-evidence',type=Path,help='Reuse and requalify an exact successful literal-default AST receipt')
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'source_fingerprint':source_inventory(workspace)['fingerprint'],
       'scope':'All current CSharp overload collisions, original names retained, source and focused SWIG only',
       'native_compile':'not_run','managed_compile':'not_run','runtime':'not_run','packages':'not_run'}
write_json(root/'checks.json',state)
try:
    inputs=args.base_inputs.resolve(strict=True)
    index,discovery=read_json(inputs/'index.json'),read_json(inputs/'discovery.json')
    config=cumulative_config(read_json(workspace/'generator/config/production.json'),read_json(inputs/'config.json'),read_json(inputs.parent/'checks.json'))
    config['source_fingerprint']=state['source_fingerprint']
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    if config['production_toolchain']['fingerprint']!=lock['fingerprint']:raise ValueError('Measured toolchain changed')
    for name in ('clang','swig'):
        if sha256(Path(descriptor['tools'][name]['path']))!=lock['identity']['tools'][name]['sha256']:raise ValueError('Frozen tool changed')
    if sdk_inventory(Path(descriptor['swig_library']))!=lock['identity']['tools']['swig_library']:raise ValueError('SWIG library changed')
    environment=tool_environment(descriptor)
    os.environ.update(environment)
    print('measure-native-ambiguous-default-literal',flush=True)
    if args.default_evidence:
        index['overload_default_arguments']=read_json(args.default_evidence)
        qualify_defaults(index,discovery,config)
        state['reused_default_AST']={'path':str(args.default_evidence),'sha256':sha256(args.default_evidence)}
    else:
        index['overload_default_arguments']=probe_defaults(workspace,config,discovery,index,descriptor['tools']['clang']['path'],root/'default-index',environment)
    print('cumulative-source-emission-with-all-native-overloads',flush=True)
    plan=emit(workspace,config,discovery,index,root/'inputs')
    for name,value in [('index',index),('config',config),('discovery',discovery)]:write_json(root/'inputs'/(name+'.json'),value)
    old_plan=read_json(inputs/'binding-plan.json')
    if not variants(old_plan).keys()<=variants(plan).keys():raise ValueError('An existing admitted native call form disappeared')
    collisions=[r for r in read_json(inputs/'excluded-apis.json')['excluded'] if r['reason']=='same C# signature after const/reference/width mapping']
    wanted=set()
    by_slot={(r['receiver'],r['signature']):r for r in plan['members']}
    for row in collisions:
        key=(row['receiver'],row['identity'])
        member=by_slot.get(key)
        aliases=(member or {}).get('managed_overload_aliases',[])
        if not member or not any(a['arity']==row['parameter_count'] for a in aliases):raise ValueError('An original collision form was not restored: '+row['identity'])
        wanted.add(key)
        wanted.add((row['receiver'],row['selected']['native_signature']))
    chosen=[r for r in plan['members'] if (r['receiver'],r['signature']) in wanted]
    old_ids={r['member_id'] for r in old_plan['members']}
    added=[r for r in plan['members'] if r['member_id'] not in old_ids]
    if any((r['receiver'],r['signature']) not in wanted for r in added):raise ValueError('An unrelated native input category changed')
    state.update(original_collision_forms=len(collisions),aliased_forms=len(plan['overload_aliases']),new_members=len(added),
        old_forms_retained=len(variants(old_plan)),input_members=plan['coverage']['emitted_members'],denominator=plan['coverage']['candidate_public_members'])
    write_json(root/'checks.json',state)
    normalized=normalize_index_types(index)
    normalized['records']+=qualify_bases(index,config)
    assign_type_owners(normalized,config)
    settings={**config,
        'qualified_owned_storage':{r['type'] for r in plan['owned_storage_contracts']},
        'qualified_inline_template_storage':{r['type'] for r in plan['inline_template_storage_contracts']},
        'qualified_owned_iterators':{r['type'] for r in plan['owned_iterator_contracts']}}
    policy=Policy(settings,[Record.from_json(r) for r in normalized['records']],normalized['enums'])
    policy.containers=discover_instances(policy,normalized)
    policy.native_default_arguments=qualify_defaults(index,discovery,config)
    record_bindings=defaultdict(list)
    scope_bindings=defaultdict(list)
    scopes={r['name']:r for r in normalized['scopes']}
    for row in chosen:
        receiver=row['receiver']
        record=policy.records.get(receiver)
        methods=(policy.visible_methods(record) if record.transient else policy.declared_methods(record)) if record else [Method(**{**m,'parameters':[Parameter(**p) for p in m['parameters']]}) for m in scopes[receiver]['methods']]
        matches=[m for m in methods if m.signature==row['signature']]
        if len(matches)!=1:raise ValueError('Focused original declaration is absent/ambiguous')
        binding=policy.method(record,matches[0])
        if binding.reason:raise ValueError('Focused declaration changed policy: '+str(binding.reason))
        used={v['arity'] for v in row['variants']}
        binding.parameter_alternatives=[p for p in arities(binding.parameters) if len(p) in used]
        binding.overload_aliases={a['arity']:{k:v for k,v in a.items() if k!='arity'} for a in row.get('managed_overload_aliases',[])}
        (record_bindings if record else scope_bindings)[receiver].append(binding)
    selected=set(record_bindings)
    enum_names=set()
    all_names=set(plan['type_owners'])|set(policy.enums)
    for bindings in [*record_bindings.values(),*scope_bindings.values()]:
        for b in bindings:
            for spelling in [b.result,*[p.type for p in b.parameters]]:
                for name in references(spelling,all_names):
                    (selected if name in policy.records else enum_names).add(name)
    while True:
        closure=selected|{base for name in selected for base in policy.records[name].bases}
        if closure==selected:break
        selected=closure
    records={name:policy.records[name] for name in selected}
    graph={m['name']:set(m['depends_on']) for m in plan['modules']}
    selected_modules={r.module for r in records.values()}|{scopes[name]['module'] for name in scope_bindings}|{policy.enums[name]['module'] for name in enum_names}
    module_order=[m['name'] for m in plan['modules'] if m['name'] in selected_modules]
    focused=[]
    modules=[]
    stage=root/'generated'
    interfaces=root/'interfaces'
    interfaces.mkdir()
    print('focused-SWIG-entire-overload-collision-batch',flush=True)
    for module in module_order:
        own={name:r for name,r in records.items() if r.module==module}
        headers=sorted({r.header for r in records.values()}|{h for name in scope_bindings for h in scopes[name]['headers']})
        names=ordered_headers(headers,prerequisites(config,discovery))
        lifetime=owner_policy(module,graph)
        lines=[f'%module OCCT{module}','%include "common/AutoSafety.i"','%include "common/Handle.i"','%include "common/Utf8.i"','%include "common/Scalars.i"','%include "common/Containers.i"',
            '%{','#include <sstream>',*(['#include "OcafBindingOwners.hxx"'] if lifetime=='OCCTBinding::OcafOwnerPolicy' else []),
            *['#include <'+h+'>' for h in names],'// OCCTWRAPPER_NESTED_NATIVE_ALIASES','%}','%nodefaultctor;','%nodefaultdtor;']
        lines+=['%import "'+dep+'.i"' for dep in module_order if dep in graph[module]]
        for name,r in own.items():
            if not r.transient:
                if '::' in name or r.concrete_template:lines.append('%rename('+identifier(name)+') '+name+';')
                lines.append('class '+native_alias(r)+';' if r.nested or r.concrete_template else scoped(name,'class '+r.name+';'))
            else:lines.append('class '+r.name+';')
        for name in sorted(enum_names):
            enum=policy.enums[name]
            if enum['module']==module:lines+=emit_enum(enum,config['rid'])
        for name in topological_order({name:{b for b in r.bases if b in own} for name,r in own.items()}):
            record=own[name]
            bindings=record_bindings.get(name,[])
            lines+=_handle(record,bindings,policy,focused,lifetime) if record.transient else _value(record,bindings,settings,focused,lifetime,enums=policy.enums)
        for name,bindings in scope_bindings.items():
            if scopes[name]['module']==module:lines+=_namespace(scopes[name],bindings,focused)
        interface=interfaces/(module+'.i')
        interface.write_text(lower(lines,policy.records,names),encoding='utf-8')
        cs,cpp=stage/'csharp'/module,stage/'cpp'/module
        cs.mkdir(parents=True);cpp.mkdir(parents=True)
        run_logged([descriptor['tools']['swig']['path'],'-c++','-csharp','-I'+str(workspace/'generator/interfaces'),'-I'+str(interfaces),'-namespace','OCCT','-dllimport','OverloadAliasProbe.'+module+'.Native','-outdir',str(cs),'-o',str(cpp/(module+'_wrap.cxx')),str(interface)],workspace,environment,root,'swig-'+module)
        if opaque_generated_types(cs) or re.search(r'\bWarning\s+\d+:',(root/('swig-'+module+'.log')).read_text(encoding='utf-8',errors='replace')):raise ValueError('Focused overload SWIG has opaque/warning output: '+module)
        modules.append({'name':module,'bridge':'OverloadAliasProbe.'+module+'.Native'})
    if variants({'members':focused}).keys()!=variants({'members':chosen}).keys():raise ValueError('Focused original action forms differ from complete input plan')
    attribution=generated({'members':focused,'modules':modules},stage,root)
    write_json(root/'generated-members.json',attribution)
    if attribution['status']!='generated_members_attributed':raise ValueError('Overload native action/PInvoke/CSharp source attribution failed')
    state.update(focused_swig='passed',focused_members=len(focused),focused_variants=len(variants({'members':focused})),focused_modules=len(modules))
    write_json(root/'checks.json',state)
    print('syntax-only-actual-generated-overload-sources',flush=True)
    warning_checks=[]
    for module in module_order:
        flags=[*index['toolkit_flags']['TKernel'],'-I'+str(workspace/'native/common'),'-fsyntax-only','-fno-color-diagnostics']
        if module=='Foundation':flags.append('-DOCCT_WRAPPER_FOUNDATION_EXPORTS')
        run_logged([descriptor['tools']['clang']['path'],*flags,str(stage/'cpp'/module/(module+'_wrap.cxx'))],workspace,environment,root,'syntax-'+module)
        warnings=[line for line in (root/('syntax-'+module+'.log')).read_text(encoding='utf-8',errors='replace').splitlines() if re.search(r'\bwarning:',line)]
        if warnings:warning_checks.append({'module':module,'warnings':warnings})
    if warning_checks:
        write_json(root/'unreviewed-warnings.json',warning_checks)
        raise ValueError('Overload source syntax has unreviewed diagnostics; retain all completed SWIG/source checks')
    state.update(status='passed_overload_alias_inputs_and_focused_SWIG_only',syntax_only='passed_zero_warnings',cumulative_SWIG='not_run',attribution={'path':str(root/'generated-members.json'),'sha256':sha256(root/'generated-members.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)

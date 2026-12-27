"""Measure container aliases once, keep all API IDs, emit and focus SWIG only."""
from pathlib import Path
from collections import defaultdict
import argparse
import os
import re
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import Record,read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now,source_inventory,tool_environment,sdk_inventory,run_logged
from occtwrap.source_batches import cumulative_config
from occtwrap.emit import emit,_value,_handle,identifier,scoped
from occtwrap.container_aliases import probe,qualify
from occtwrap.type_names import normalize_index_types,assign_type_owners
from occtwrap.policy import Policy,references,PRIMITIVES
from occtwrap.containers import discover_instances,emit_instance,key
from occtwrap.source import topological_order
from occtwrap.header_context import prerequisites,ordered_headers
from occtwrap.nested_records import lower,native_alias
from occtwrap.enum_abi import emit_enum
from occtwrap.ownership import owner_policy
from occtwrap.member_evidence import generated,variants
from occtwrap.surface import opaque_generated_types
from occtwrap.overloads import arities

TARGETS=['NCollection_Array1<unsigned char>','NCollection_DataMap<TCollection_ExtendedString, unsigned char>',
         'opencascade::handle<NCollection_HArray1<unsigned char>>']
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--base-inputs',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--alias-evidence',type=Path,help='Reuse and requalify one exact successful semantic alias observation')
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'source_fingerprint':source_inventory(workspace)['fingerprint'],
    'scope':'Compiler scalar identity observation and container-only canonical keys, unchanged original declarations/IDs, focused SWIG',
    'wrapper_syntax_only':'not_run','native_compile':'not_run','managed_compile':'not_run','runtime':'not_run','packages':'not_run'}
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
        if sha256(Path(descriptor['tools'][name]['path']))!=lock['identity']['tools'][name]['sha256']:raise ValueError('Frozen tool changed: '+name)
    if sdk_inventory(Path(descriptor['swig_library']))!=lock['identity']['tools']['swig_library']:raise ValueError('SWIG library changed')
    environment=tool_environment(descriptor)
    os.environ.update(environment)
    print('measure-or-requalify-one-small-compiler-container-alias-observation',flush=True)
    if args.alias_evidence:
        index['container_type_aliases']=read_json(args.alias_evidence)
        state['alias_semantic_probe_execution']='not_run_reused_exact_successful_observation'
    else:
        index['container_type_aliases']=probe(config,index,descriptor['tools']['clang']['path'],root/'alias-probe')
        state['alias_semantic_probe_execution']='libclang_parse_only_no_object_or_wrapper_build'
    aliases=qualify(index,config)
    write_json(root/'container-aliases.json',index['container_type_aliases'])
    state['alias_semantic_observation']='passed'
    write_json(root/'checks.json',state)
    print('cumulative-source-emission-with-one-identity-per-native-container',flush=True)
    plan=emit(workspace,config,discovery,index,root/'inputs')
    for name,value in [('index',index),('config',config),('discovery',discovery)]:write_json(root/'inputs'/(name+'.json'),value)
    previous=read_json(inputs/'binding-plan.json')
    old_forms,new_forms=variants(previous),variants(plan)
    if old_forms.keys()!=new_forms.keys():raise ValueError('Container alias fix changed original API call IDs')
    if (plan['coverage']['emitted_members']!=previous['coverage']['emitted_members']
            or plan['coverage']['candidate_public_members']!=previous['coverage']['candidate_public_members']):
        raise ValueError('Container alias fix changed original OCCT denominator/admission')
    selected=[r for r in plan['members'] if any('uint8_t' in t and 'NCollection_' in t
        for v in r['variants'] for t in [v['result'],*v['parameter_types']])]
    if not selected:raise ValueError('No real OCCT callers exercise the affected container aliases')
    canonical=[r['cpp_type'] if not r['handle_managed'] else 'opencascade::handle<'+r['cpp_type']+'>' for r in plan['containers']]
    if any(canonical.count(t)!=1 for t in TARGETS) or any('uint8_t' in t for t in canonical):
        raise ValueError('A duplicated or noncanonical native container instantiation remains')
    state.update(input_members=plan['coverage']['emitted_members'],denominator=plan['coverage']['candidate_public_members'],
        original_call_forms_preserved=len(old_forms),old_container_instances=len(previous['containers']),
        canonical_container_instances=len(plan['containers']),affected_OCCT_members=len(selected),new_input_slots=0)
    write_json(root/'checks.json',state)
    normalized=normalize_index_types(index)
    assign_type_owners(normalized,config)
    settings={**config,'qualified_owned_storage':{r['type'] for r in plan['owned_storage_contracts']},
        'qualified_inline_template_storage':{r['type'] for r in plan['inline_template_storage_contracts']},
        'qualified_owned_iterators':{r['type'] for r in plan['owned_iterator_contracts']}}
    policy=Policy(settings,[Record.from_json(r) for r in normalized['records']],normalized['enums'])
    policy.containers=discover_instances(policy,normalized)
    wanted_containers=set(TARGETS)
    record_bindings=defaultdict(list)
    for row in selected:
        record=policy.records[row['receiver']]
        methods=policy.visible_methods(record) if record.transient else policy.declared_methods(record)
        matches=[m for m in methods if m.signature==row['signature']]
        if len(matches)!=1:raise ValueError('Affected original declaration absent/ambiguous')
        binding=policy.method(record,matches[0])
        if binding.reason:raise ValueError('Affected caller rejected: '+str(binding.reason))
        used={v['arity'] for v in row['variants']}
        binding.parameter_alternatives=[p for p in arities(binding.parameters) if len(p) in used]
        binding.overload_aliases={a['arity']:{k:v for k,v in a.items() if k!='arity'} for a in row.get('managed_overload_aliases',[])}
        record_bindings[record.qualified_name].append(binding)
    records=set(record_bindings)
    enums=set()
    names=set(plan['type_owners'])|set(policy.enums)
    for bindings in record_bindings.values():
        for b in bindings:
            for spelling in [b.result,*[p.type for p in b.parameters]]:
                container=policy.container(spelling)
                if container:wanted_containers.add(container.binding_type)
                for name in references(spelling,names):(records if name in policy.records else enums).add(name)
    while True:
        old=(records.copy(),wanted_containers.copy())
        records|={base for name in records for base in policy.records[name].bases}
        for name in list(wanted_containers):
            for dep in policy.containers[name].dependencies:
                container=policy.container(dep)
                if container:wanted_containers.add(container.binding_type)
                elif dep in policy.records:records.add(dep)
                elif dep in policy.enums:enums.add(dep)
                elif dep not in PRIMITIVES:raise ValueError('Unknown focused container dependency: '+dep)
        if old==(records,wanted_containers):break
    graph={m['name']:set(m['depends_on']) for m in plan['modules']}
    modules_wanted={policy.records[n].module for n in records}|{policy.containers[n].module for n in wanted_containers}|{policy.enums[n]['module'] for n in enums}
    order=[m['name'] for m in plan['modules'] if m['name'] in modules_wanted]
    interfaces=root/'interfaces'
    interfaces.mkdir()
    stage=root/'generated'
    focused=[]
    modules=[]
    print('focused-SWIG-all-three-canonical-containers-and-real-OCCT-callers',flush=True)
    headers=ordered_headers(sorted({policy.records[n].header for n in records}),prerequisites(config,discovery))
    for module in order:
        own={n:policy.records[n] for n in records if policy.records[n].module==module}
        lifetime=owner_policy(module,graph)
        lines=[f'%module OCCT{module}','%include "common/AutoSafety.i"','%include "common/Handle.i"',
            '%include "common/Utf8.i"','%include "common/Scalars.i"','%include "common/Containers.i"',
            '%{','#include <sstream>',*(['#include "OcafBindingOwners.hxx"'] if lifetime=='OCCTBinding::OcafOwnerPolicy' else []),
            *['#include <'+h+'>' for h in headers],'// OCCTWRAPPER_NESTED_NATIVE_ALIASES','%}','%nodefaultctor;','%nodefaultdtor;']
        lines+=['%import "'+dep+'.i"' for dep in order if dep in graph[module]]
        for name,r in own.items():
            if not r.transient:
                if '::' in name or r.concrete_template:lines.append('%rename('+identifier(name)+') '+name+';')
                lines.append('class '+native_alias(r)+';' if r.nested or r.concrete_template else scoped(name,'class '+r.name+';'))
            else:lines.append('class '+r.name+';')
        for name in sorted(enums):
            if policy.enums[name]['module']==module:lines+=emit_enum(policy.enums[name],config['rid'])
        for name in topological_order({n:{b for b in r.bases if b in own} for n,r in own.items()}):
            r=own[name]
            bindings=record_bindings.get(name,[])
            lines+=_handle(r,bindings,policy,focused,lifetime) if r.transient else _value(r,bindings,settings,focused,lifetime,enums=policy.enums)
        containers={n:policy.containers[n] for n in wanted_containers if policy.containers[n].module==module}
        dependencies={n:{key(d,aliases=aliases) for d in c.dependencies}&containers.keys() for n,c in containers.items()}
        for name in topological_order(dependencies):lines+=emit_instance(containers[name],lifetime)
        interface=interfaces/(module+'.i')
        interface.write_text(lower(lines,policy.records,headers),encoding='utf-8')
        cs,cpp=stage/'csharp'/module,stage/'cpp'/module
        cs.mkdir(parents=True);cpp.mkdir(parents=True)
        run_logged([descriptor['tools']['swig']['path'],'-c++','-csharp','-I'+str(workspace/'generator/interfaces'),
            '-I'+str(interfaces),'-namespace','OCCT','-dllimport','ContainerAliasProbe.'+module+'.Native',
            '-outdir',str(cs),'-o',str(cpp/(module+'_wrap.cxx')),str(interface)],workspace,environment,root,'swig-'+module)
        if opaque_generated_types(cs) or re.search(r'\bWarning\s+\d+:',(root/('swig-'+module+'.log')).read_text(encoding='utf-8',errors='replace')):
            raise ValueError('Focused canonical container SWIG has opaque/warning output: '+module)
        modules.append({'name':module,'bridge':'ContainerAliasProbe.'+module+'.Native'})
    if variants({'members':focused}).keys()!=variants({'members':selected}).keys():raise ValueError('Focused affected API forms changed')
    attribution=generated({'members':focused,'modules':modules},stage,root)
    write_json(root/'generated-members.json',attribution)
    if attribution['status']!='generated_members_attributed':raise ValueError('Affected action/PInvoke/CSharp attribution failed')
    for target in TARGETS:
        container=policy.containers[target]
        sources=list((stage/'csharp').glob('*/'+container.name+'.cs'))
        if len(sources)!=1 or sources[0].parent.name!=container.module:raise ValueError('Canonical helper has no unique generated owner: '+target)
    state.update(status='passed_container_alias_inputs_and_focused_SWIG_only',focused_swig='passed_zero_warnings',
        focused_members=len(focused),focused_variants=len(variants({'members':focused})),focused_modules=len(modules),
        canonical_helper_types=len(wanted_containers),attribution={'path':str(root/'generated-members.json'),'sha256':sha256(root/'generated-members.json')},
        cumulative_SWIG='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)

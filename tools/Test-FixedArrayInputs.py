"""Qualify the complete fixed scalar array-reference category; no compilation."""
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
from occtwrap.fixed_array_arguments import qualify,SHAPES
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

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--descriptor',type=Path,required=True)
parser.add_argument('--base-inputs',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'source_fingerprint':source_inventory(workspace)['fingerprint'],
    'scope':'Whole reviewed primitive fixed-array-reference category, source emission and focused SWIG only',
    'syntax_only':'not_run','native_compile':'not_run','managed_compile':'not_run','runtime':'not_run','packages':'not_run'}
write_json(root/'checks.json',state)
try:
    inputs=args.base_inputs.resolve(strict=True)
    index,discovery=read_json(inputs/'index.json'),read_json(inputs/'discovery.json')
    config=cumulative_config(read_json(workspace/'generator/config/production.json'),read_json(inputs/'config.json'),read_json(inputs.parent/'checks.json'))
    config['source_fingerprint']=state['source_fingerprint']
    descriptor=read_json(args.descriptor)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    if config['production_toolchain']['fingerprint']!=lock['fingerprint']:raise ValueError('Measured toolchain changed')
    if sha256(Path(descriptor['tools']['swig']['path']))!=lock['identity']['tools']['swig']['sha256']:raise ValueError('Frozen SWIG changed')
    if sdk_inventory(Path(descriptor['swig_library']))!=lock['identity']['tools']['swig_library']:raise ValueError('SWIG library changed')
    environment=tool_environment(descriptor)
    os.environ.update(environment)
    print('emit-cumulative-fixed-array-inputs-no-compilation',flush=True)
    plan=emit(workspace,config,discovery,index,root/'inputs')
    for name,value in [('index',index),('config',config),('discovery',discovery)]:write_json(root/'inputs'/(name+'.json'),value)
    old_plan=read_json(inputs/'binding-plan.json')
    if not variants(old_plan).keys()<=variants(plan).keys():raise ValueError('Existing admitted native call form disappeared')
    contracts=plan['fixed_array_argument_contracts']
    wanted={(r['type'],r['signature']) for r in contracts}
    chosen=[r for r in plan['members'] if (r['receiver'],r['signature']) in wanted]
    old_ids={r['member_id'] for r in old_plan['members']}
    added=[r for r in plan['members'] if r['member_id'] not in old_ids]
    if (len(wanted)!=6 or len(chosen)!=6 or len(added)!=6
            or {(r['receiver'],r['signature']) for r in added}!=wanted
            or sum(len(r['parameters']) for r in contracts)!=9):
        raise ValueError('Original whole fixed-array category differs from six members/nine array arguments')
    if plan['coverage']['candidate_public_members']!=old_plan['coverage']['candidate_public_members']:
        raise ValueError('Helper types changed the original OCCT denominator')
    for name in SHAPES.values():
        if plan['support_type_owners'].get(name)!='Foundation' or name in plan['type_owners']:
            raise ValueError('Array helper must have one Foundation owner outside OCCT declarations')
    state.update(new_members=len(added),array_parameters=9,old_forms_retained=len(variants(old_plan)),
        input_members=plan['coverage']['emitted_members'],denominator=plan['coverage']['candidate_public_members'])
    write_json(root/'checks.json',state)
    normalized=normalize_index_types(index)
    assign_type_owners(normalized,config)
    settings={**config,'qualified_owned_storage':{r['type'] for r in plan['owned_storage_contracts']},
        'qualified_inline_template_storage':{r['type'] for r in plan['inline_template_storage_contracts']},
        'qualified_owned_iterators':{r['type'] for r in plan['owned_iterator_contracts']}}
    policy=Policy(settings,[Record.from_json(r) for r in normalized['records']],normalized['enums'])
    policy.containers=discover_instances(policy,normalized)
    policy.fixed_array_arguments=qualify(normalized,discovery,config)
    policy.fixed_array_types={'OCCTBinding::'+name for name in SHAPES.values()}
    bindings_by_type=defaultdict(list)
    for name,signature in sorted(wanted):
        record=policy.records[name]
        methods=policy.visible_methods(record) if record.transient else policy.declared_methods(record)
        matches=[m for m in methods if m.signature==signature]
        if len(matches)!=1:raise ValueError('Original fixed-array declaration is absent/ambiguous')
        binding=policy.method(record,matches[0])
        if binding.reason:raise ValueError('Focused binding rejected: '+str(binding.reason))
        bindings_by_type[name].append(binding)
    selected=set(bindings_by_type)
    enums=set()
    all_names=set(plan['type_owners'])|set(policy.enums)
    for bindings in bindings_by_type.values():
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
    selected_modules={r.module for r in records.values()}|{policy.enums[name]['module'] for name in enums}|{'Foundation'}
    module_order=[m['name'] for m in plan['modules'] if m['name'] in selected_modules]
    interfaces=root/'interfaces'
    interfaces.mkdir()
    stage=root/'generated'
    focused=[]
    modules=[]
    print('focused-SWIG-whole-array-category-and-Foundation-helpers',flush=True)
    for module in module_order:
        own={name:r for name,r in records.items() if r.module==module}
        headers=ordered_headers(sorted({r.header for r in records.values()}),prerequisites(config,discovery))
        lines=[f'%module OCCT{module}','%include "common/AutoSafety.i"','%include "common/Handle.i"',
            '%include "common/Utf8.i"','%include "common/Scalars.i"','%include "common/Containers.i"',
            '%{','#include <sstream>','#include "BindingFixedArrays.hxx"',
            *['#include <'+h+'>' for h in headers],'// OCCTWRAPPER_NESTED_NATIVE_ALIASES','%}','%nodefaultctor;','%nodefaultdtor;']
        lines+=['%import "'+dep+'.i"' for dep in module_order if dep in graph[module]]
        if module=='Foundation':lines+=['%include "common/FixedArrays.i"']
        for name,r in own.items():
            if not r.transient:
                if '::' in name or r.concrete_template:lines.append('%rename('+identifier(name)+') '+name+';')
                lines.append('class '+native_alias(r)+';' if r.nested or r.concrete_template else scoped(name,'class '+r.name+';'))
            else:lines.append('class '+r.name+';')
        for name in sorted(enums):
            if policy.enums[name]['module']==module:lines+=emit_enum(policy.enums[name],config['rid'])
        for name in topological_order({name:{b for b in r.bases if b in own} for name,r in own.items()}):
            record=own[name]
            bindings=bindings_by_type.get(name,[])
            lifetime=owner_policy(module,graph)
            lines+=_handle(record,bindings,policy,focused,lifetime) if record.transient else _value(record,bindings,settings,focused,lifetime,enums=policy.enums)
        interface=interfaces/(module+'.i')
        interface.write_text(lower(lines,policy.records,headers),encoding='utf-8')
        cs,cpp=stage/'csharp'/module,stage/'cpp'/module
        cs.mkdir(parents=True);cpp.mkdir(parents=True)
        run_logged([descriptor['tools']['swig']['path'],'-c++','-csharp','-I'+str(workspace/'generator/interfaces'),
            '-I'+str(interfaces),'-namespace','OCCT','-dllimport','FixedArrayProbe.'+module+'.Native',
            '-outdir',str(cs),'-o',str(cpp/(module+'_wrap.cxx')),str(interface)],workspace,environment,root,'swig-'+module)
        if opaque_generated_types(cs) or re.search(r'\bWarning\s+\d+:',(root/('swig-'+module+'.log')).read_text(encoding='utf-8',errors='replace')):
            raise ValueError('Focused SWIG produced opaque types or unreviewed warning: '+module)
        modules.append({'name':module,'bridge':'FixedArrayProbe.'+module+'.Native'})
    if variants({'members':focused}).keys()!=variants({'members':chosen}).keys():raise ValueError('Focused category forms differ from complete input plan')
    attribution=generated({'members':focused,'modules':modules},stage,root)
    write_json(root/'generated-members.json',attribution)
    if attribution['status']!='generated_members_attributed':raise ValueError('Native action/PInvoke/CSharp source attribution failed')
    helper_sources=[]
    for (element,extent),name in SHAPES.items():
        source=stage/'csharp/Foundation'/(name+'.cs')
        text=source.read_text(encoding='utf-8')
        managed={'int':'int','bool':'bool','double':'double'}[element]
        required=['public static '+name+' From(params '+managed+'[] values)',
            'values.Length != '+str(extent),'public '+managed+'[] ToArray()',
            'internal '+name+'(global::System.IntPtr','ObjectDisposedException','SWIGPendingException',
            'result.Dispose();','getCPtr('+name+' obj)']
        if any(token not in text for token in required) or re.search(r'\b(NAME|MANAGED|EXTENT|Elements)\b',text):
            raise ValueError('Array helper generated source has incomplete scalar/lifetime API: '+name)
        if list((stage/'csharp').glob('*/'+name+'.cs'))!=[source]:raise ValueError('Array helper generated in multiple modules')
        helper_sources.append({'path':str(source),'sha256':sha256(source)})
    mesh=(stage/'cpp/Mesh/Mesh_wrap.cxx').read_text(encoding='utf-8')
    if mesh.count('.Elements()')!=9:raise ValueError('Native array references are not forwarded exactly once per original argument')
    if not re.search(r'GetStructure\(\)\.IsNull\(\).*?->AddTriangle\(',mesh):raise ValueError('Null mesh structure guard does not precede original native call')
    state.update(status='passed_fixed_array_inputs_and_focused_SWIG_only',focused_swig='passed',focused_modules=len(modules),
        focused_members=len(focused),focused_variants=len(variants({'members':focused})),helper_sources=helper_sources,
        attribution={'path':str(root/'generated-members.json'),'sha256':sha256(root/'generated-members.json')},cumulative_SWIG='not_run')
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)

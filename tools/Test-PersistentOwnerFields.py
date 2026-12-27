"""Requalify all190 measured read-only storage accesses without repeating Clang."""
from pathlib import Path
import argparse
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now
from occtwrap.persistent_owners import access_plan,source,nested_access_plan,nested_source
from occtwrap.header_context import prerequisites,ordered_headers
from occtwrap.policy import references
from occtwrap.clang_index import canonical

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--inputs',type=Path,required=True)
parser.add_argument('--inheritance',type=Path,required=True)
parser.add_argument('--measurement',type=Path,required=True)
parser.add_argument('--fields',type=Path,required=True)
parser.add_argument('--nested',type=Path,required=True)
parser.add_argument('--observations',type=Path,action='append',required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'compiler_invocations':0,'new_API_inputs':0,
    'owner_qualification':'not_completed','SWIG':'not_run','wrapper_native_managed_runtime_GC_fault_packages':'not_run'}
try:
    graph=read_json(args.inheritance)
    measured=read_json(args.measurement/'measured-records.json')['records']
    originals=read_json(args.fields)['fields']
    nested=read_json(args.nested)['fields']
    stripped=lambda rows:[{key:value for key,value in row.items() if key!='observed'} for row in rows]
    if access_plan(graph,measured)!=stripped(originals):raise ValueError('Original field receiver/origin plan changed')
    observations=[read_json(path) for path in args.observations]
    if nested_access_plan(originals,observations,graph)!=stripped(nested):raise ValueError('Nested source storage receiver plan changed')
    config,index,discovery=[read_json(args.inputs/(name+'.json')) for name in ['config','index','discovery']]
    headers={row['include']:row for row in discovery['headers']}
    records={row['qualified_name']:row for row in index['records']}
    context=prerequisites(config,discovery)
    lock=read_json(workspace/'versions/production/win-x64.lock.json')
    lib_hash=lock['identity']['tools']['clang'].get('library_sha256')
    evidence=[]
    for path,rows,kind in [(args.fields,originals,'initial'),(args.nested,nested,'nested')]:
        checks=read_json(path.parent/'checks.json')
        if 'observations_only' not in checks.get('status','') or checks['field_identities']['sha256']!=sha256(path):
            raise ValueError('Successful native field identity receipt changed')
        groups={}
        for row in rows:
            receiver=row.get('root_receiver',row.get('receiver'))
            toolkit=headers[graph['records'][receiver]['record']['header']]['toolkit']
            groups.setdefault(toolkit,[]).append(row)
            expected=row.get('source_canonical_type') or row['source_type']
            if canonical(row['observed']['canonical_type'])!=canonical(expected):
                raise ValueError('Compiler field type disagrees with source declaration')
        for toolkit,batch in groups.items():
            probe=read_json(path.parent/toolkit/'canonical-results.json')
            if probe.get('status')!='canonical_returns_observed' or probe.get('diagnostics') or probe.get('parse_error_code')!=0:
                raise ValueError('Native semantic field parse did not pass')
            if sha256(Path(probe['library']))!=probe['library_sha256']:raise ValueError('Frozen semantic SDK changed')
            unit=Path(probe['source'])
            if kind=='initial':
                includes={measured[row['receiver']]['header'] for row in batch}
                for row in batch:includes.update(records[name]['header'] for name in references(row['receiver'],set(records)))
                expected_source=source(batch,ordered_headers(sorted(includes),context))
            else:
                expected_source=nested_source(batch,args.fields.parent/toolkit/'field-identities.cxx')
            if unit.read_text(encoding='utf-8')!=expected_source:raise ValueError('Source replays differ from actual measured field input')
            if any(token in expected_source for token in ['reinterpret_cast','offsetof(','GetAttribute(','PChildren(','Array()']):
                raise ValueError('Ownership inspection introduced a native getter or offset cast')
            if {row['alias_identity'] for row in batch}!=probe['aliases'].keys():raise ValueError('Semantic field aliases omitted a requested access')
            for row in batch:
                if row['observed']!=probe['aliases'][row['alias_identity']]:raise ValueError('Semantic alias metadata changed')
            include=next(value[2:] for value in probe['flags'] if value.startswith('-I') and value.endswith('native\\common'))
            helper=Path(include)/'BindingOwnerFields.hxx'
            if sha256(helper)!=sha256(workspace/'native/common/BindingOwnerFields.hxx'):
                raise ValueError('Native field helper differs from the measured source')
            evidence.append({'kind':kind,'toolkit':toolkit,'fields':len(batch),
                'source':str(unit),'source_sha256':sha256(unit),
                'canonical_results_sha256':sha256(path.parent/toolkit/'canonical-results.json'),
                'native_helper_sha256':sha256(helper)})
        if list(path.parent.rglob('*.obj')) or list(path.parent.rglob('*.dll')):raise ValueError('Unexpected binary in index-only probe output')
    state.update(status='passed_readonly_field_identity_and_source_requalification_only',
        fields=len(originals),receivers_with_fields=len({row['receiver'] for row in originals}),
        private_inherited_field_accesses=sum(row['private_declaring_record'] for row in originals),
        nested_fields=len(nested),nested_storage_types=len({row['receiver_canonical_type'] for row in nested}),
        total_measured_field_accesses=len(originals)+len(nested),native_getter_calls=0,evidence=evidence)
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print({key:state.get(key) for key in ('status','fields','nested_fields','nested_storage_types','total_measured_field_accesses','compiler_invocations')})

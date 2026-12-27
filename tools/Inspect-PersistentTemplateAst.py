"""Inspect frozen persistent-template AST storage before admitting any proxy.

This never calls a compiler or changes the canonical index. Private native
implementation bases are observations, not invented public C# proxy types.
"""
from pathlib import Path
import argparse
import gzip
import json
import sys

workspace=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(workspace/'generator'))
from occtwrap.clang_index import AstReader,canonical
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.model import read_json,write_json,sha256
from occtwrap.provenance import now

HEADERS={'StdObjMgt_Attribute.hxx','StdObjMgt_SharedObject.hxx','StdLPersistent_Value.hxx','StdLPersistent_HString.hxx'}

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--receipt',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--header',action='append',help='Explicit original dependency headers to inspect; defaults preserve the original four-header observation scope')
args=parser.parse_args()
selected_headers=set(args.header or HEADERS)
if any(Path(name).name!=name or not name.endswith('.hxx') for name in selected_headers):
    raise ValueError('Inspection headers must be exact native header basenames')
allowed=resolve_cache_root(workspace)
root=args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root==allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(exist_ok=False)
state={'status':'in_progress','started_at':now(),'scope':'Original persistent-template AST observations only',
    'new_compiler_invocations':0,'SWIG':'not_run','syntax_native_managed_runtime_packages':'not_run'}
write_json(root/'checks.json',state)
try:
    receipt=read_json(args.receipt)
    if receipt.get('exit_code')!=0 or '-ast-dump=json' not in receipt['command']:
        raise ValueError('An original successful complete AST is required')
    raw=args.receipt.parent/receipt['ast']
    if sha256(raw)!=receipt['ast_sha256']:raise ValueError('Original raw AST changed')
    for header in receipt['headers']:
        if sha256(Path(header['path']))!=header['sha256']:raise ValueError('Original source header changed')
    with gzip.open(raw,'rt',encoding='utf-8') as stream:tree=json.load(stream)
    reader=AstReader({},instance_literals=True)
    reader.prepare_locations(tree)
    observations=[]
    stack=[(tree,(),None,None,())]
    while stack:
        node,scope,parent,lexical_access,contexts=stack.pop()
        kind,name=node.get('kind'),node.get('name')
        nested_scope=scope
        if kind=='NamespaceDecl' and name:nested_scope=scope+(name,)
        if kind in ('CXXRecordDecl','ClassTemplateSpecializationDecl') and name and node.get('completeDefinition'):
            arguments=[child.get('type',{}).get('qualType',str(child.get('value','<unmeasured>')))
                for child in node.get('inner',[]) if child.get('kind')=='TemplateArgument']
            spelling=name+('<'+', '.join(canonical(a) for a in arguments)+'>' if arguments else '')
            identity='::'.join((*scope,spelling))
            nested_scope=scope+(spelling,)
            path=reader.source_file(node,None)
            if path and Path(path).name in selected_headers:
                body={**node,'inner':[child for child in node.get('inner',[]) if child.get('kind') not in (
                    'CXXRecordDecl','ClassTemplateDecl','ClassTemplateSpecializationDecl')]}
                observations.append({'identity':identity,'kind':kind,'source':path,'source_sha256':sha256(Path(path)),
                    'lexical_access_in_parent':lexical_access,'declaration_contexts':contexts,
                    'parent_id':parent,'template_arguments':arguments,
                    'template_instantiation_pattern':node.get('TemplateInstantiationPattern'),
                    'bases':node.get('bases',[]),'definition_data':node.get('definitionData',{}),
                    'physical_begin':reader.spelling_location(node.get('range',{}).get('begin',{})),
                    'physical_end':reader.spelling_location(node.get('range',{}).get('end',{})),
                    'node':body})
        child_contexts=contexts
        if kind in ('NamespaceDecl','CXXRecordDecl','ClassTemplateDecl','ClassTemplateSpecializationDecl'):
            child_contexts=(*contexts,{'kind':kind,'name':name,'id':node.get('id'),'access_in_parent':lexical_access})
        member_access=('public' if node.get('tagUsed')=='struct' else 'private') if kind in (
            'CXXRecordDecl','ClassTemplateSpecializationDecl') else None
        children=[]
        for child in node.get('inner',[]):
            if child.get('kind')=='AccessSpecDecl':member_access=child['access']
            children.append((child,nested_scope,node.get('id',parent),member_access,child_contexts))
        stack.extend(reversed(children))
    if not observations:raise ValueError('No persistent-template source records in the selected raw AST')
    write_json(root/'observations.json',{'scope':'source_AST_only_not_qualified_or_admitted','records':observations})
    summary=[{'identity':row['identity'],'kind':row['kind'],'arguments':row['template_arguments'],
        'lexical_access_in_parent':row['lexical_access_in_parent'],
        'private_lexical_contexts':[c['name'] for c in row['declaration_contexts'] if c.get('access_in_parent')=='private'],
        'pattern_link_present':row['template_instantiation_pattern'] is not None,
        'bases':[b['type'].get('desugaredQualType',b['type']['qualType']) for b in row['bases']],
        'fields':[{'name':n.get('name'),'type':n.get('type')} for n in row['node']['inner'] if n.get('kind')=='FieldDecl'],
        'methods':sum(n.get('kind') in ('CXXMethodDecl','CXXConstructorDecl','CXXDestructorDecl') for n in row['node']['inner'])}
        for row in observations]
    write_json(root/'summary.json',summary)
    state.update(status='passed_AST_observations_only_not_proxy_inputs',records=len(observations),selected_headers=sorted(selected_headers),
        concrete_specializations=sum(r['kind']=='ClassTemplateSpecializationDecl' for r in observations),
        original_command={'path':str(args.receipt),'sha256':sha256(args.receipt)},
        original_AST={'path':str(raw),'sha256':receipt['ast_sha256']},
        observations={'path':str(root/'observations.json'),'sha256':sha256(root/'observations.json')},
        summary={'path':str(root/'summary.json'),'sha256':sha256(root/'summary.json')})
except BaseException as error:
    state.update(status='failed',error=type(error).__name__+': '+str(error))
    raise
finally:
    state['finished_at']=now()
    write_json(root/'checks.json',state)
print(json.dumps({k:state.get(k) for k in ('status','records','concrete_specializations','new_compiler_invocations')}))

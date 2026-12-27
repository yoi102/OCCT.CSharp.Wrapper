"""Prove reviewed scalar-array template storage with the actual compiler and AST."""
from pathlib import Path
import json,re,subprocess
from .model import read_json,write_json,sha256

SCALARS={'float','double','int','unsigned int','short','bool','unsigned char','unsigned long long'}

def recipes(config:dict)->list[dict]:
    rows=config.get('inline_template_contracts')
    return rows if rows is not None else read_json(Path(__file__).resolve().parents[1]/'config/inline-template-storage.json').get(config['rid'],[])

def validate_recipe(row:dict)->None:
    if (not re.fullmatch(r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*',row.get('template',''))
            or not re.fullmatch(r'[A-Za-z_]\w*\.hxx',row.get('header',''))
            or row.get('element') not in SCALARS or type(row.get('extent')) is not int or not 0<row['extent']<=1024
            or not re.fullmatch(r'[A-Za-z_]\w*',row.get('field',''))
            or row.get('type')!=row['template']+'<'+row['element']+'>'
            or row.get('semantics')!='trivial_owned_scalar_array'):
        raise ValueError('Inline template storage recipe requires a concrete scalar-array identity')

def _walk(node):
    if isinstance(node,dict):
        yield node
        for child in node.values():yield from _walk(child)
    elif isinstance(node,list):
        for child in node:yield from _walk(child)

def inspect_ast(raw:str,row:dict)->dict:
    validate_recipe(row);decoder=json.JSONDecoder();roots=[]
    while raw.strip():
        raw=raw.lstrip();value,end=decoder.raw_decode(raw);roots.append(value);raw=raw[end:]
    candidates=[]
    for root in roots:
        for node in _walk(root):
            if node.get('kind')!='ClassTemplateSpecializationDecl' or node.get('name')!=row['template'].split('::')[-1] or not node.get('completeDefinition'):continue
            arguments=[x.get('type',{}).get('qualType') for x in node.get('inner',[]) if x.get('kind')=='TemplateArgument']
            if arguments!=[row['element']]:continue
            fields=[{'name':x.get('name'),'type':x.get('type',{}).get('desugaredQualType',x.get('type',{}).get('qualType'))}
                    for x in node.get('inner',[]) if x.get('kind')=='FieldDecl']
            definition=node.get('definitionData',{})
            candidates.append({'type':row['type'],'fields':fields,'bases':node.get('bases',[]),
                'trivially_copyable':definition.get('isTriviallyCopyable',False),
                'standard_layout':definition.get('isStandardLayout',False),'trivial_destructor':definition.get('dtor',{}).get('trivial',False)})
    expected={'type':row['type'],'fields':[{'name':row['field'],'type':row['element']+'['+str(row['extent'])+']'}],
              'bases':[],'trivially_copyable':True,'standard_layout':True,'trivial_destructor':True}
    if not candidates or any(candidate!=expected for candidate in candidates):
        raise ValueError('Actual Clang specialization storage does not match the reviewed scalar-array contract: '+row['type'])
    return expected

def probe(config:dict,discovery:dict,install:Path,clang:str,flags_by_toolkit:dict,output:Path)->list[dict]:
    observed=[];seen=set()
    for position,row in enumerate(recipes(config)):
        validate_recipe(row)
        if row['type'] in seen:raise ValueError('Repeated inline template storage contract: '+row['type'])
        seen.add(row['type']);headers=[h for h in discovery['headers'] if h['include']==row['header']]
        if len(headers)!=1:raise ValueError('Inline template header is absent or ambiguous: '+row['header'])
        header=headers[0];source_header=Path(header['path']);installed=install/'include/opencascade'/row['header']
        if header['sha256']!=row['header_sha256'] or sha256(source_header)!=row['header_sha256'] or sha256(installed)!=row['header_sha256']:
            raise ValueError('Inline template header changed: '+row['header'])
        directory=output/'inline-template-storage'/str(position);directory.mkdir(parents=True,exist_ok=False)
        subject=row['type'];element=row['element'];extent=row['extent']
        source=directory/'probe.cxx';source.write_text('\n'.join(['#include <type_traits>',f'#include <{row["header"]}>',f'using Subject=::{subject};',
            f'static_assert(sizeof(Subject)=={extent}*sizeof({element}));','static_assert(std::is_standard_layout_v<Subject>);',
            'static_assert(std::is_trivially_copyable_v<Subject>);','static_assert(std::is_trivially_destructible_v<Subject>);',
            'static_assert(std::is_nothrow_copy_constructible_v<Subject>);','Subject observed;','']),encoding='utf-8')
        command=[clang,*flags_by_toolkit[header['toolkit']],'-fsyntax-only','-fno-color-diagnostics','-Xclang','-ast-dump=json',
                 '-Xclang','-ast-dump-filter='+row['template'],str(source)]
        with (directory/'ast.jsons').open('wb') as stdout,(directory/'diagnostics.log').open('wb') as stderr:
            process=subprocess.run(command,stdout=stdout,stderr=stderr,check=False)
        receipt={'command':command,'exit_code':process.returncode,'ast_sha256':sha256(directory/'ast.jsons'),
                 'diagnostics_sha256':sha256(directory/'diagnostics.log')}
        write_json(directory/'command.json',receipt)
        if process.returncode:raise RuntimeError('Inline template compiler probe failed: '+str(directory/'diagnostics.log'))
        if re.search(r'\bwarning:',(directory/'diagnostics.log').read_text(encoding='utf-8',errors='replace')):
            raise RuntimeError('Inline template compiler probe emitted a warning: '+str(directory/'diagnostics.log'))
        shape=inspect_ast((directory/'ast.jsons').read_text(encoding='utf-8'),row)
        observed.append({**shape,'status':'clang_scalar_storage_observed','header':row['header'],'header_sha256':row['header_sha256'],
                         'ast_path':str((directory/'ast.jsons').resolve()),'ast_sha256':receipt['ast_sha256'],
                         'command_path':str((directory/'command.json').resolve()),'command_sha256':sha256(directory/'command.json')})
    write_json(output/'inline-template-storage.json',{'status':'clang_scalar_storage_observed','types':observed})
    return observed

def qualify(index:dict,discovery:dict,config:dict)->list[dict]:
    observations=index.get('inline_template_storage',[])
    available={row['type']:row for row in observations};selected=[];seen=set()
    if len(available)!=len(observations):raise ValueError('Repeated inline template storage observation')
    for row in recipes(config):
        validate_recipe(row);observed=available.get(row['type'])
        if not observed:
            if config.get('production_toolchain') and config.get('require_inline_template_storage'):
                raise ValueError('Required inline template storage observation missing: '+row['type'])
            continue
        if row['type'] in seen:raise ValueError('Repeated inline template storage contract: '+row['type'])
        headers=[h for h in discovery['headers'] if h['include']==row['header']]
        expected=[{'name':row['field'],'type':row['element']+'['+str(row['extent'])+']'}]
        if (len(headers)!=1 or headers[0]['sha256']!=row['header_sha256'] or sha256(Path(headers[0]['path']))!=row['header_sha256']
                or observed.get('status')!='clang_scalar_storage_observed' or observed.get('header_sha256')!=row['header_sha256']
                or observed.get('header')!=row['header'] or observed.get('fields')!=expected or observed.get('bases')!=[]
                or not all(observed.get(k) is True for k in ('trivially_copyable','standard_layout','trivial_destructor'))
                or sha256(Path(observed['ast_path']))!=observed['ast_sha256']
                or sha256(Path(observed['command_path']))!=observed['command_sha256']
                or read_json(Path(observed['command_path']))['exit_code']!=0):
            raise ValueError('Inline template storage observation requires review: '+row['type'])
        actual_shape=inspect_ast(Path(observed['ast_path']).read_text(encoding='utf-8'),row)
        if any(observed.get(key)!=value for key,value in actual_shape.items()):
            raise ValueError('Inline template storage summary differs from actual Clang AST: '+row['type'])
        seen.add(row['type']);selected.append({**row,'observation':observed})
    return selected

"""Exact source-reviewed call-borrowed C-array references, never pointer inference."""
from pathlib import Path
import re
from .model import REVIEWED_64BIT_RIDS, read_json, sha256, platform_config
from .source import cmake_list

SHAPES={('int',3):'Int32Array3',('bool',3):'BooleanArray3',('double',2):'DoubleArray2'}


def shape(spelling):
    match=re.fullmatch(r'(const )?(int|bool|double) \(&\)\[(\d+)\]',spelling)
    if not match:return None
    element,extent=match[2],int(match[3])
    proxy=SHAPES.get((element,extent))
    if not proxy:return None
    return {'element':element,'extent':extent,'proxy':proxy,'mode':'read_only' if match[1] else 'mutable',
            'mapped_type':('const ' if match[1] else '')+'OCCTBinding::'+proxy+' &'}


def qualify(index,discovery,config):
    if not config.get('fixed_array_arguments'):return {}
    if config['rid'] not in REVIEWED_64BIT_RIDS:raise ValueError('Fixed scalar array ABI requires a reviewed 64-bit RID')
    records={r['qualified_name']:r for r in index['records']}
    headers={h['include']:h for h in discovery['headers']}
    recipes=read_json(platform_config('fixed-array-arguments.json', config.get('rid', 'win-x64')))['types']
    result={}
    for recipe in recipes:
        record=records.get(recipe['type'])
        if record is None:continue
        methods={m['signature']:m for m in record['methods']}
        pending=[r for r in recipe['methods'] if r['signature'] in methods]
        if not pending and not config.get('production_toolchain'):continue
        if config.get('production_toolchain') and len(pending)!=len(recipe['methods']):
            raise ValueError('Complete original fixed-array declarations required: '+recipe['type'])
        header=headers.get(recipe['header'])
        if not header or record['module']!=recipe['module'] or record['header']!=recipe['header']:
            raise ValueError('Fixed-array argument owner/header changed')
        for source in recipe['sources']:
            path=Path(header['path']).with_name(source['file'])
            if (source['file'] not in cmake_list(path.parent/'FILES.cmake','OCCT_'+header['package']+'_FILES')
                    or sha256(path)!=source['sha256']):
                raise ValueError('Original array extent/borrowing source changed: '+source['file'])
            if source['file'].endswith('.hxx') and headers.get(source['file'],{}).get('sha256')!=source['sha256']:
                raise ValueError('Original array header inventory changed')
        for rule in pending:
            method=methods[rule['signature']]
            for key,value in rule['declaration'].items():
                actual=(method.get('canonical_result') or method['result']) if key=='result' else method.get(key)
                if actual!=value:raise ValueError('Original fixed-array method identity changed: '+rule['signature'])
            if method.get('deleted') or method.get('template') or method.get('variadic'):
                raise ValueError('Unknown fixed-array callable category')
            parameters=[]
            for position,parameter in enumerate(method['parameters']):
                array=shape(parameter['type'])
                if array:
                    if parameter.get('default') is not None:raise ValueError('Array reference defaults need a separate source contract')
                    parameters.append({'index':position,'native_type':parameter['type'],**array})
            if not parameters:raise ValueError('Original array-reference declaration is absent')
            if rule.get('nonnull_structure'):
                getters=[m for m in record['methods'] if m['signature']==recipe['structure_getter']['signature']]
                if len(getters)!=1 or any(getters[0].get(k)!=v for k,v in recipe['structure_getter'].items()):
                    raise ValueError('Mesh structure guard accessor changed')
            result[(record['qualified_name'],method['signature'])]={'type':record['qualified_name'],'module':record['module'],
                'signature':method['signature'],'native_symbol':method['native_symbol'],'parameters':parameters,
                'lifetime':'call_borrowed_original_never_retains_array','exception_writes':'same_owned_native_array_no_copy_back',
                'nonnull_structure':bool(rule.get('nonnull_structure')),'sources':recipe['sources']}
    return result


def constructor_arguments(binding,parameters):
    arrays={r['index']:r for r in binding.fixed_array_arguments['parameters']}
    return ', '.join(p.name+'.Elements()' if position in arrays else p.name for position,p in enumerate(parameters))

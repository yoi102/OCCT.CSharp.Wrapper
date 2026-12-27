"""Exact call-borrowed, counted const-char argv contracts; no pointer inference."""
from pathlib import Path
from .model import read_json,sha256
from .source import cmake_list

NATIVE_TYPE='OCCTBinding::Utf8Arguments'

def qualify(index:dict,discovery:dict,config:dict)->list[dict]:
    recipes=config.get('argument_vector_contracts')
    if recipes is None:
        recipes=read_json(Path(__file__).resolve().parents[1]/'config/argument-vectors.json').get(config['rid'],[])
    records={r['qualified_name']:r for r in index['records']};selected=[];seen=set()
    for recipe in recipes:
        record=records.get(recipe['type'])
        if record is None:continue
        methods={m['signature']:m for m in record['methods']}
        method=methods.get(recipe['signature'])
        if method is None and not config.get('require_argument_contracts',False):continue
        headers=[h for h in discovery['headers'] if h['include']==recipe['header']]
        if (method is None or len(headers)!=1 or record['module']!=recipe['module']
                or headers[0]['sha256']!=recipe['header_sha256'] or sha256(Path(headers[0]['path']))!=recipe['header_sha256']):
            raise ValueError('Argument vector declaration/header requires review: '+recipe['signature'])
        header=headers[0];source=Path(header['path']).parent/recipe['source']
        if (Path(recipe['source']).name!=recipe['source'] or source.is_symlink()
                or recipe['source'] not in cmake_list(source.parent/'FILES.cmake','OCCT_'+header['package']+'_FILES')
                or sha256(source)!=recipe['source_sha256'] or recipe.get('lifetime')!='borrowed_for_call'
                or recipe.get('null_terminated') is not True):
            raise ValueError('Argument vector source/lifetime requires review')
        count,pointer=recipe['count_index'],recipe['pointer_index'];parameters=method['parameters']
        if (type(count) is not int or type(pointer) is not int or count==pointer
                or not 0<=count<len(parameters) or not 0<=pointer<len(parameters)
                or parameters[count]['type']!='int' or parameters[pointer]['type']!='const char *const *'
                or parameters[count].get('default') is not None or parameters[pointer].get('default') is not None
                or method.get('native_symbol')!=recipe['native_symbol'] or method.get('access','public')!='public'
                or method.get('kind')!='CXXMethodDecl' or method.get('deleted') or method.get('template') or method.get('variadic')
                or method.get('linkage')=='missing_native_definition' or (recipe['type'],recipe['signature']) in seen):
            raise ValueError('Argument vector native parameter identity requires review')
        seen.add((recipe['type'],recipe['signature']));selected.append({**recipe,'native_type':NATIVE_TYPE})
    return selected

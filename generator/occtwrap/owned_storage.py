"""Qualify reviewed independent native value storage without inferring raw-pointer ownership."""
from pathlib import Path
from .model import read_json,sha256
from .source import cmake_list

def qualify(index:dict,discovery:dict,config:dict)->list[dict]:
    recipes=config.get('owned_storage_contracts')
    if recipes is None:
        recipes=read_json(Path(__file__).resolve().parents[1]/'config/owned-storage.json').get(config['rid'],[])
    records={r['qualified_name']:r for r in index['records']};selected=[];seen=set()
    for recipe in recipes:
        record=records.get(recipe['type'])
        if record is None:continue  # Focused indexes may not contain this value.
        headers=[h for h in discovery['headers'] if h['include']==recipe['header']]
        if (len(headers)!=1 or record['module']!=recipe['module'] or record['header']!=recipe['header']
                or headers[0]['sha256']!=recipe['header_sha256'] or sha256(Path(headers[0]['path']))!=recipe['header_sha256']):
            raise ValueError('Owned value header/owner needs review: '+recipe['type'])
        header=headers[0];source=Path(header['path']).parent/recipe['source']
        if (Path(recipe['source']).name!=recipe['source'] or source.is_symlink()
                or recipe['source'] not in cmake_list(source.parent/'FILES.cmake','OCCT_'+header['package']+'_FILES')
                or sha256(source)!=recipe['source_sha256']
                or recipe.get('semantics')!='independent_copy_owned_storage'):
            raise ValueError('Owned value source/semantics need review: '+recipe['type'])
        fields=record.get('storage_fields',[])
        if (not record.get('storage_complete') or record.get('storage_bases') or record.get('transient')
                or record.get('template') or not record.get('traits_measured') or not record.get('copyable')
                or not record.get('copy_assignable') or not record.get('public_destructor')
                or not record.get('heap_deletable') or not record.get('nothrow_destructible')
                or len(fields)!=len(recipe['fields']) or {f['name']:f.get('canonical_type') for f in fields}!=recipe['fields']
                or recipe['type'] in seen):
            raise ValueError('Owned value storage/traits need review: '+recipe['type'])
        methods={m['signature']:m for m in record['methods']}
        for kind in ('copy_constructor','destructor'):
            rule=recipe[kind];method=methods.get(rule['signature'])
            expected='CXXConstructorDecl' if kind=='copy_constructor' else 'CXXDestructorDecl'
            if (not method or method.get('kind')!=expected or method.get('access','public')!='public'
                    or method.get('native_symbol')!=rule['native_symbol'] or method.get('linkage')!='installed_native_export'
                    or method.get('deleted')):
                raise ValueError('Owned value copy/destructor needs review: '+recipe['type'])
        seen.add(recipe['type']);selected.append({**recipe,'status':'reviewed_source_and_traits_not_runtime_qualified'})
    return selected

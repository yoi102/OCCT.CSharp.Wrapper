"""Prove document-owner-neutral storage from complete frozen native fields.

No class-name prefix implies neutrality. Pointers/Handles remain recursive work
unless an existing exact owned-value contract has already qualified the storage.
Polymorphic Handle leaves require an exact dynamic-type check in the visitor.
"""
from __future__ import annotations

from pathlib import Path

from .model import sha256
from .policy import PRIMITIVES,bare,handle_target
from .array_fields import fixed_array
from .clang_index import canonical

FUNDAMENTALS=PRIMITIVES|{'char16_t','char32_t','wchar_t'}


def prove(name: str, records: dict, enums: dict, owned: dict) -> dict:
    proof,active={},set()

    def visit(spelling):
        spelling=canonical(spelling)
        if '*' in spelling or '&' in spelling or handle_target(spelling):
            raise ValueError('Storage has a pointer/reference/Handle requiring traversal: '+spelling)
        array=fixed_array(spelling)
        if array:
            visit(array[0])
            return
        value=bare(spelling)
        if value in FUNDAMENTALS:return
        if value in enums:
            if not enums[value].get('measured_abi'):
                raise ValueError('Storage enum has no frozen ABI observation: '+value)
            proof[value]={'kind':'enum','header':enums[value]['header'],'measured_abi':enums[value]['measured_abi']}
            return
        if value in active:raise ValueError('Recursive inline storage identity cannot be neutral: '+value)
        if value in proof:return
        row=records.get(value)
        if not row or row.get('template') or not row.get('storage_complete'):
            raise ValueError('Complete concrete storage declaration is absent: '+value)
        if value in owned:
            proof[value]={'kind':'qualified_owned_value','header':row['header'],'contract':owned[value]}
            return
        if value=='Standard_Transient':
            fields=row['storage_fields']
            if row.get('storage_bases') or len(fields)!=1 or fields[0]['name']!='myRefCount_' or fields[0].get('canonical_type')!='std::atomic<int>':
                raise ValueError('Intrusive native root storage changed')
            proof[value]={'kind':'intrusive_reference_count_only','header':row['header'],'fields':fields}
            return
        active.add(value)
        for base in row.get('storage_bases',[]):visit(base)
        for field in row['storage_fields']:
            if not field.get('canonical_type'):
                raise ValueError('Storage field lacks an actual compiler identity: '+value+'::'+field['name'])
            visit(field['canonical_type'])
        active.remove(value)
        proof[value]={'kind':'inline_owned_fields','header':row['header'],
            'storage_bases':row.get('storage_bases',[]),'fields':row['storage_fields']}

    visit(name)
    return {'type':name,'scope':'native_storage_has_no_document_borrowed_state',
        'declarations':dict(sorted(proof.items())),'runtime':'not_run'}


def qualify(index:dict,discovery:dict,config:dict,requests:list[dict]) -> dict:
    from .owned_storage import qualify as qualify_owned_storage
    owned={row['type']:row for row in qualify_owned_storage(index,discovery,config)}
    records={row['qualified_name']:row for row in index['records']}
    enums={row['name']:row for row in index['enums'] if not row.get('template')}
    headers={row['include']:row for row in discovery['headers']}
    qualified,rejected=[],[]
    for request in requests:
        name=request['type']
        try:
            result=prove(name,records,enums,owned)
        except ValueError as error:
            rejected.append({'type':name,'reason':str(error),'next':'recursive_storage_traversal_required_not_an_API_exclusion'})
            continue
        observed=[]
        for include in sorted({row['header'] for row in result['declarations'].values()}):
            header=headers[include]
            if sha256(Path(header['path']))!=header['sha256']:
                raise ValueError('Owner-neutral declaration header changed: '+include)
            observed.append({'header':include,'path':header['path'],'sha256':header['sha256']})
        result.update(status='source_storage_qualified_not_runtime_verified',headers=observed,
            through_handle=bool(request['through_handle']),exact_dynamic_type_required=bool(request['through_handle']))
        qualified.append(result)
    return {'status':'source_neutral_storage_classification_only','qualified':qualified,'recursive_required':rejected,
        'new_API_inputs':0,'SWIG':'not_run','native_compile_runtime':'not_run'}

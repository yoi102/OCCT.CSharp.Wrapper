"""Plan exact read-only native field access before persistent owner admission."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from .clang_index import canonical
from .policy import handle_target,PRIMITIVES
from .persistent_templates import parent_scope,resolve_base


def access_plan(graph: dict, subjects: dict) -> list[dict]:
    result=[]
    nodes=graph['records']
    for receiver in sorted(subjects):
        if receiver not in nodes or not nodes[receiver]['name_accessible']:
            raise ValueError('Owner field receiver is not an accessible native type')
        fields={}
        active=set()
        def visit(name):
            if name in active:
                raise ValueError('Cyclic ownership field inheritance')
            active.add(name)
            row=nodes[name]['record']
            # OCCT's atomic intrusive refcount is already handled by Handle,
            # not a borrowed document field or ownership traversal edge.
            if name!='Standard_Transient':
                if not row.get('storage_complete'):
                    raise ValueError('Owner field source storage is incomplete: '+name)
                for field in row['storage_fields']:
                    key=field['name']
                    if key in fields or not re.fullmatch(r'[A-Za-z_]\w*',key) or field.get('bitfield') or field.get('static'):
                        raise ValueError('Ambiguous or unsupported owner field: '+receiver+'::'+key)
                    fields[key]=(name,field)
            for base in nodes[name]['resolved_storage_bases']:
                visit(base)
            active.remove(name)
        visit(receiver)
        for field,(owner,declaration) in sorted(fields.items()):
            identity=hashlib.sha256((receiver+'::'+owner+'::'+field).encode()).hexdigest()[:24]
            result.append({'receiver':receiver,'declaring_record':owner,'field':field,
                'source_type':declaration['type'],'source_canonical_type':declaration.get('canonical_type'),
                'tag':'Tag_'+identity,'type_alias':'FieldType_'+identity,
                'alias_identity':'OCCTBinding::OwnerStorage::FieldType_'+identity,
                'private_declaring_record':not nodes[owner]['name_accessible']})
    return result


def source(plan: list[dict], headers: list[str]) -> str:
    lines=['#include "BindingOwnerFields.hxx"','#include <type_traits>','#include <utility>',
        *['#include <'+header+'>' for header in headers],'namespace OCCTBinding::OwnerStorage {']
    for row in plan:
        tag=row['tag']
        lines.extend([
            f'struct {tag} {{ using Receiver = ::{row["receiver"]}; friend const auto& BindingOwnerField({tag}, const Receiver&) noexcept; }};',
            f'template struct FieldAccess<{tag}, &{row["receiver"]}::{row["field"]}>;',
            f'using {row["type_alias"]} = std::remove_cv_t<std::remove_reference_t<decltype(BindingOwnerField({tag}{{}},std::declval<const ::{row["receiver"]}&>()))>>;',
            f'static_assert(std::is_lvalue_reference_v<decltype(BindingOwnerField({tag}{{}},std::declval<const ::{row["receiver"]}&>()))>);',
            f'static_assert(std::is_const_v<std::remove_reference_t<decltype(BindingOwnerField({tag}{{}},std::declval<const ::{row["receiver"]}&>()))>>);'])
    lines.append('}')
    return '\n'.join(lines)+'\n'


def nested_access_plan(initial: list[dict], observations: list[dict], graph: dict) -> list[dict]:
    """Follow concrete source fields while keeping private names out of C++ RHSs.

    Receivers are deduced from a previously measured field value or the element
    type of its actual OCCT Handle. Original complete ASTs supply field names;
    new aliases still require compiler measurement before owner qualification.
    """
    declarations={}
    for batch in observations:
        for row in batch['records']:
            name=canonical(row['identity'])
            shape=[(f.get('name'),f.get('type')) for f in row['node'].get('inner',[]) if f.get('kind')=='FieldDecl']
            if name in declarations:
                old=declarations[name]
                old_shape=[(f.get('name'),f.get('type')) for f in old['node'].get('inner',[]) if f.get('kind')=='FieldDecl']
                if shape!=old_shape or row['source_sha256']!=old['source_sha256']:
                    raise ValueError('Nested ownership storage differs between original ASTs: '+name)
            declarations[name]=row
    result,queue,seen=[],[],set()
    for row in initial:
        queue.append((row['observed']['canonical_type'],row['type_alias'],row['receiver']))
    for spelling,parent_alias,root_receiver in queue:
        target=handle_target(spelling)
        name=target or spelling
        if name in graph['records'] or name not in declarations:
            continue  # Already planned native family, or a separate leaf contract.
        if name in seen:
            continue
        seen.add(name)
        row=declarations[name]
        fields=[]
        active=set()
        def collect(current):
            if current in active:raise ValueError('Cyclic nested storage inheritance')
            if current in graph['records']:return
            active.add(current)
            original=declarations[current]
            for field in original['node'].get('inner',[]):
                if field.get('kind')=='FieldDecl':fields.append((current,original,field))
            for base in original.get('bases',[]):
                native=base['type'].get('desugaredQualType',base['type']['qualType'])
                base_name=resolve_base(native,current,set(declarations)|set(graph['records']),{})
                collect(base_name)
            active.remove(current)
        collect(name)
        field_names=set()
        for owner,original,field in fields:
            member=field.get('name','')
            if not re.fullmatch(r'[A-Za-z_]\w*',member) or field.get('isBitfield') or member in field_names:
                raise ValueError('Nested storage field cannot be read unambiguously: '+name)
            field_names.add(member)
            value=canonical(field['type'].get('desugaredQualType',field['type']['qualType']))
            digest=hashlib.sha256((name+'::'+owner+'::'+member).encode()).hexdigest()[:24]
            item={'root_receiver':root_receiver,'receiver_canonical_type':name,
                'receiver_expression':('typename '+parent_alias+'::element_type') if target else parent_alias,
                'parent_alias':parent_alias,'declaring_record':owner,'field':member,
                'source_type':value,'source_header':Path(original['source']).name,
                'source_sha256':original['source_sha256'],'original_node_id':original['node']['id'],
                'tag':'NestedTag_'+digest,'type_alias':'NestedFieldType_'+digest,
                'alias_identity':'OCCTBinding::OwnerStorage::NestedFieldType_'+digest}
            result.append(item)
            queue.append((value,item['type_alias'],root_receiver))
    return result


def nested_source(plan: list[dict], initial_source: Path | None) -> str:
    lines=([f'#include "{initial_source.as_posix()}"'] if initial_source is not None else [])
    lines.append('namespace OCCTBinding::OwnerStorage {')
    for row in plan:
        tag=row['tag']
        lines.extend([
            f'struct {tag} {{ using Receiver = {row["receiver_expression"]}; friend const auto& BindingOwnerField({tag}, const Receiver&) noexcept; }};',
            f'template struct FieldAccess<{tag}, &{tag}::Receiver::{row["field"]}>;',
            f'using {row["type_alias"]} = std::remove_cv_t<std::remove_reference_t<decltype(BindingOwnerField({tag}{{}},std::declval<const {tag}::Receiver&>()))>>;',
            f'static_assert(std::is_lvalue_reference_v<decltype(BindingOwnerField({tag}{{}},std::declval<const {tag}::Receiver&>()))>);',
            f'static_assert(std::is_const_v<std::remove_reference_t<decltype(BindingOwnerField({tag}{{}},std::declval<const {tag}::Receiver&>()))>>);'])
    lines.append('}')
    return '\n'.join(lines)+'\n'


def traversal_plan(initial: list[dict], nested: list[dict], index: dict, graph: dict,
                   neutral_contracts=(), structured_fields=(), persistent_targets=()) -> dict:
    """Classify every measured field; unknown leaves remain explicit inputs work."""
    from collections import Counter
    from .containers import template_parts
    records={row['qualified_name']:row for row in index['records']}
    private_types={row['receiver_canonical_type'] for row in nested}
    family={name for name,row in graph['records'].items() if row['name_accessible']}
    neutral={row['type']:row for row in neutral_contracts}
    structured={row['receiver'] for row in structured_fields}
    measured_targets={row['type']:row for row in persistent_targets}
    pending=set()

    def attribute(name,active=()):
        if name=='TDF_Attribute':return True
        if name in active:raise ValueError('Cyclic native attribute inheritance')
        row=records.get(name)
        return bool(row and any(attribute(base,(*active,name)) for base in row.get('bases',[])))

    def classify(info):
        name=canonical(info['canonical_type'])
        if name in PRIMITIVES:
            return {'role':'independent_scalar','type':name}
        target=handle_target(name)
        if target:
            args=info.get('template_arguments',[])
            if len(args)!=1 or not args[0] or canonical(args[0]['canonical_type'])!=target:
                raise ValueError('Native Handle target is not backed by actual semantic arguments: '+name)
            actual=args[0]
            if attribute(target):
                return {'role':'attribute_dependency','type':target,'subject_usr':actual['declaration_usr']}
            if target in family or target in measured_targets:
                if target in measured_targets and actual['declaration_usr']!=measured_targets[target]['declaration_usr']:
                    raise ValueError('Measured persistent target declaration identity changed')
                return {'role':'persistent_dynamic_handle','type':target,'subject_usr':actual['declaration_usr'],
                    **({'inheritance_observation':measured_targets[target]} if target in measured_targets else {})}
            if target in private_types:
                return {'role':'private_storage_handle','type':target,'subject_usr':actual['declaration_usr']}
            if target in neutral:
                if not neutral[target].get('exact_dynamic_type_required'):
                    raise ValueError('Polymorphic neutral Handle requires an exact dynamic-type contract')
                return {'role':'owner_neutral_handle','type':target,'subject_usr':actual['declaration_usr'],
                    'contract_type':target,'exact_dynamic_type_required':True}
            parts=template_parts(target)
            if parts and parts[0] in ('NCollection_HArray1','NCollection_HArray2'):
                elements=actual.get('template_arguments',[])
                if len(elements)!=1 or not elements[0] or len(parts[1])!=1 or canonical(elements[0]['canonical_type'])!=parts[1][0]:
                    raise ValueError('Owned array element lacks an actual semantic identity')
                return {'role':'owned_array_handle','type':target,'family':parts[0],
                        'element':classify(elements[0]),'subject_usr':actual['declaration_usr']}
            pending.add(target)
            return {'role':'unmapped_storage_leaf','type':target,'through_handle':True,
                'reason':'Exact source-owned storage/document lifetime contract is not qualified.'}
        if name in private_types:
            return {'role':'private_storage_value','type':name,'subject_usr':info['declaration_usr']}
        if name in structured:
            return {'role':'structured_storage_value','type':name,'subject_usr':info['declaration_usr']}
        if name in neutral:
            return {'role':'owner_neutral_value','type':name,'contract_type':name}
        pending.add(name)
        return {'role':'unmapped_storage_leaf','type':name,'through_handle':False,
            'reason':'Exact source-owned storage/document lifetime contract is not qualified.'}

    rows=[]
    for item in [*initial,*nested,*structured_fields]:
        if not item.get('observed'):raise ValueError('Owner traversal requires measured field identities')
        operation=classify(item['observed'])
        rows.append({'receiver':item.get('receiver',item.get('receiver_canonical_type')),
            'declaring_record':item['declaring_record'],'field':item['field'],
            'tag':item['tag'],'type_alias':item['type_alias'],'operation':operation})
    return {'status':'traversal_inputs_classified_not_owner_qualified_or_emitted','fields':rows,
        'summary':{'measured_fields':len(rows),'roles':dict(sorted(Counter(row['operation']['role'] for row in rows).items())),
            'unmapped_leaf_types':len(pending)},'unmapped_leaf_types':sorted(pending),
        'dynamic_dispatch':'not_implemented','owner_qualification':'not_completed','new_API_inputs':0}

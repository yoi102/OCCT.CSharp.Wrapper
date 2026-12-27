"""Replay concrete persistent-template declarations without admitting proxies.

Original JSON supplies specialization children that CIndex intentionally omits.
Semantic type arguments and primary source locations tie abbreviated CIndex
spellings back to those original declarations. No USR is parsed as a type name.
"""
from __future__ import annotations

from pathlib import Path
from copy import deepcopy

from .clang_index import AstReader, canonical
from .model import Header, read_json, sha256
from .concrete_templates import declaration_identity


def parent_scope(name: str) -> str:
    depth, last = 0, -1
    for position, char in enumerate(name):
        if char == '<':
            depth += 1
        elif char == '>':
            depth -= 1
        elif char == ':' and not depth and name[position:position+2] == '::':
            last = position
    return name[:last] if last >= 0 else ''


def resolve_base(spelling: str, owner: str, names: set[str], aliases: dict[str, str]) -> str:
    spelling = canonical(spelling)
    if spelling in aliases:
        return aliases[spelling]
    context = owner
    while context:
        candidate = context+'::'+spelling
        if candidate in names:
            return candidate
        context = parent_scope(context)
    if spelling in names:
        return spelling
    raise ValueError('Concrete base declaration is not closed: '+owner+' -> '+spelling)


def concrete_access(row: dict, primary: dict) -> bool:
    """Use the original lexical declaration, never specialization access=0."""
    if row.get('lexical_access_in_parent') in ('private', 'protected'):
        return False
    context = [*row.get('declaration_contexts', []), *primary.get('declaration_contexts', [])]
    if any(item.get('access_in_parent') in ('private', 'protected') for item in context):
        return False
    if primary.get('lexical_access_in_parent') in ('private', 'protected'):
        return False
    # A top-level template has no enclosing record. Nested names need explicit
    # public lexical evidence, not the absence of an observed private marker.
    if not parent_scope(row['identity']):
        return True
    return (row.get('lexical_access_in_parent') == 'public'
            or primary.get('lexical_access_in_parent') == 'public'
            or any(item.get('kind') == 'ClassTemplateDecl' and item.get('name') == row['node']['name']
                   and item.get('access_in_parent') == 'public' for item in context))


def semantic_match(row: dict, observations: list[dict]) -> dict:
    """Require an exact original primary location and actual type arguments."""
    # An explicit-instantiation declaration has its own source location; the
    # specialized template cursor still identifies the original primary.
    source = (row.get('specialized_template') or {}).get('source') or row['source']
    candidates = [item for item in observations if item['source_sha256'] == source['sha256']
                  and item['node']['name'] == row['name']
                  and item['node'].get('loc', {}).get('offset') == source['offset']]
    direct = [item for item in candidates if item['identity'] == canonical(row['canonical_type'])]
    if direct:
        candidates = direct
    arguments = row.get('template_arguments', [])
    if arguments:
        if not arguments or any(argument is None for argument in arguments):
            raise ValueError('Semantic specialization arguments are not measured: '+row['canonical_type'])
        actual = [canonical(argument['canonical_type']) for argument in arguments]
        candidates = [item for item in candidates if [canonical(a) for a in item['template_arguments']] == actual]
    elif not direct:
        raise ValueError('Semantic specialization arguments are not measured: '+row['canonical_type'])
    if len(candidates) != 1:
        raise ValueError('Semantic/original specialization identity is absent or ambiguous: '+row['canonical_type'])
    return candidates[0]


def assemble(observation_batches: list[dict], semantic_batches: list[dict], index: dict,
             discovery: dict, requested: set[str]) -> dict:
    source_headers = {row['include']: Header(**row) for row in discovery['headers']}
    observations, replays, access, origins = {}, {}, {}, {}
    for batch in observation_batches:
        by_id = {row['node']['id']: row for row in batch['records']}
        for row in batch['records']:
            pattern = row.get('template_instantiation_pattern')
            if not pattern:
                continue
            primary = by_id.get(pattern)
            if (not primary or primary['node']['kind'] != 'CXXRecordDecl'
                    or primary['source_sha256'] != row['source_sha256']
                    or not row['node'].get('completeDefinition')):
                raise ValueError('Concrete specialization has no original primary declaration: '+row['identity'])
            header = source_headers.get(Path(row['source']).name)
            if not header or header.sha256 != row['source_sha256']:
                raise ValueError('Concrete declaration has no unique original header owner')
            name = row['identity']
            reader = AstReader({str(Path(row['source']).resolve()): header})
            record = reader.read_record(row['node'], (), row['source'], bool(parent_scope(name)), False, header, name).json()
            public = concrete_access(row, primary)
            if name in replays and (declaration_identity(record) != declaration_identity(replays[name]) or access[name] != public):
                raise ValueError('Original concrete declarations disagree across translation units: '+name)
            observations[name], replays[name], access[name] = row, record, public
            origins.setdefault(name, []).append({'node_id': row['node']['id'], 'primary_id': pattern,
                'source_sha256': row['source_sha256'], 'template_arguments': row['template_arguments']})
    # Match only concrete original observations. Ordinary native roots remain
    # their original indexed declarations, with their existing traits untouched.
    aliases, semantic_names, semantic_roots = {}, {}, {}
    for semantic in semantic_batches:
        for usr, row in semantic['records'].items():
            if row.get('specialized_template'):
                original = semantic_match(row, list(observations.values()))
                name = original['identity']
            else:
                name = canonical(row['canonical_type'])
            for printed in (row['canonical_type'], row['written_type']):
                printed = canonical(printed)
                if printed in aliases and aliases[printed] != name:
                    raise ValueError('Abbreviated semantic type has conflicting actual arguments: '+printed)
                aliases[printed] = name
            if usr in semantic_names and semantic_names[usr] != name:
                raise ValueError('Native declaration identity changed across translation units')
            semantic_names[usr] = name
        semantic_roots.update(semantic['roots'])
    for semantic in semantic_batches:
        for row in semantic['records'].values():
            for edge in row['bases']:
                printed = canonical(edge['canonical_type'])
                name = semantic_names[edge['target_usr']]
                if printed in aliases and aliases[printed] != name:
                    raise ValueError('Semantic base spelling has conflicting actual declarations: '+printed)
                aliases[printed] = name
    records = {row['qualified_name']: row for row in index['records'] if not row.get('template')}
    for name, row in replays.items():
        if name in records and declaration_identity(records[name]) != declaration_identity(row):
            raise ValueError('Concrete replay would replace a different indexed declaration: '+name)
        records[name] = row
    names, closure, active = set(records), {}, set()

    def visit(name):
        if name in active:
            raise ValueError('Cyclic original concrete inheritance: '+name)
        if name in closure:
            return
        if name not in records:
            raise ValueError('Original concrete root is missing: '+name)
        active.add(name)
        row = records[name]
        bases = [resolve_base(base, name, names, aliases) for base in row.get('storage_bases', row['bases'])]
        for base in bases:
            visit(base)
        active.remove(name)
        closure[name] = {'record': row, 'resolved_storage_bases': bases,
            'name_accessible': access[name] if name in access else not row.get('nested') or row.get('nested_public', False),
            'origin': origins.get(name, []), 'source_kind': 'original_concrete_AST' if name in replays else 'original_index'}

    for name in sorted(requested):
        visit(name)
    for semantic in semantic_batches:
        for root, usr in semantic['roots'].items():
            if root not in requested:
                raise ValueError('Unexpected semantic root')
            measured = [semantic_names[edge['target_usr']] for edge in semantic['records'][usr]['bases']]
            if measured != closure[root]['resolved_storage_bases']:
                raise ValueError('Original direct bases disagree with measured native identities: '+root)
    if semantic_roots.keys() != requested:
        raise ValueError('Not all requested owners have actual semantic base observations')
    return {'schema_version': 1, 'status': 'complete_original_AST_inheritance_replay_not_proxy_or_ownership_qualification',
        'roots': sorted(requested), 'records': dict(sorted(closure.items())), 'semantic_type_spellings': aliases,
        'summary': {'roots': len(requested), 'records': len(closure),
            'base_edges': sum(len(row['resolved_storage_bases']) for row in closure.values()),
            'concrete_records': sum(row['source_kind'] == 'original_concrete_AST' for row in closure.values()),
            'private_implementation_records': sum(not row['name_accessible'] for row in closure.values()),
            'original_methods': sum(len(row['record']['methods']) for row in closure.values()),
            'storage_fields': sum(len(row['record']['storage_fields']) for row in closure.values())},
        'new_proxy_inputs': 0, 'SWIG': 'not_run', 'wrapper_compile_runtime_packages': 'not_run'}


def validate_public_subject(row: dict, graph: dict) -> bool:
    """Admit a trait subject only from the complete, name-accessible replay."""
    original = graph['records'].get(row['qualified_name'])
    return bool(graph.get('status') == 'complete_original_AST_inheritance_replay_not_proxy_or_ownership_qualification'
                and original and original['name_accessible'] and not row.get('template')
                and declaration_identity(row) == declaration_identity(original['record']))


def public_subjects(graph: dict) -> dict:
    subjects = {}

    def transient(name, active=()):
        if name in active:
            raise ValueError('Cyclic native trait subject inheritance')
        return name == 'Standard_Transient' or any(transient(base, (*active, name))
            for base in graph['records'][name]['resolved_storage_bases'])

    for name, item in graph['records'].items():
        if not item['name_accessible'] or name in ('Standard_Transient', 'StdObjMgt_Persistent'):
            continue
        row = deepcopy(item['record'])
        if not validate_public_subject(row, graph) or not transient(name):
            raise ValueError('Persistent public trait subject is not qualified: '+name)
        row['transient'] = True
        if row['nested']:
            row['nested_public'] = True
        subjects[name] = row
    return subjects


def project_public_inheritance(graph: dict, subjects: dict) -> dict:
    """Prepare a proxy view while preserving private native declaration origins.

    This does not admit anything to emit. Storage/ownership qualification and
    source/trait requalification remain mandatory at that boundary.
    """
    nodes, projected, active = graph['records'], {}, set()

    def project(name):
        if name in active:
            raise ValueError('Cyclic private implementation inheritance')
        if name in projected:
            return projected[name]
        active.add(name)
        node = nodes[name]
        record = deepcopy(node['record'])
        if record.get('public_using') or record.get('field_declarations'):
            raise ValueError('Persistent inherited using/field exposure needs an explicit mapping: '+name)
        if len(record['bases']) != len(record['storage_bases']):
            raise ValueError('Persistent nonpublic inheritance needs an explicit mapping: '+name)
        own_names = {method['name'] for method in record['methods']} | set(record['hidden_names'])
        bases, methods, hidden, inherited = [], [], set(record['hidden_names']), []
        for base in node['resolved_storage_bases']:
            if nodes[base]['name_accessible']:
                bases.append(base)
                continue
            implementation = project(base)
            bases.extend(implementation['bases'])
            for method in implementation['methods']:
                # C++ name hiding includes private/protected declarations.
                if method['name'] not in own_names and method['kind'] not in ('CXXConstructorDecl', 'CXXDestructorDecl'):
                    if method['access'] == 'public':
                        methods.append(deepcopy(method))
                        inherited.append({'signature': method['signature'], 'through_private_base': base})
            hidden.update(implementation['hidden_names'])
            hidden.update(method['name'] for method in implementation['methods'])
        if len(set(bases)) != len(bases):
            raise ValueError('Persistent repeated native base paths need conversion qualification: '+name)
        record['methods'] = [*methods, *record['methods']]
        record['bases'] = bases
        record['hidden_names'] = sorted(hidden)
        record['persistent_template'] = {'family': 'persistent_inheritance_v1',
            'original_native_bases': node['record']['bases'], 'resolved_native_storage_bases': node['resolved_storage_bases'],
            'public_proxy_bases': bases, 'private_inherited_methods': inherited,
            'name_accessible': node['name_accessible'], 'qualification': 'prepared_not_owner_qualified_or_emitted'}
        active.remove(name)
        projected[name] = record
        return record

    result = {}
    for name, measured in sorted(subjects.items()):
        if (not validate_public_subject(measured, graph) or not measured.get('traits_measured')
                or not measured.get('transient')):
            raise ValueError('Persistent projection requires actual public Handle traits: '+name)
        view = project(name)
        for key in ('traits_measured','default_constructible','copyable','public_destructor',
                    'heap_deletable','copy_assignable','nothrow_destructible','transient','nested_public'):
            if key in measured:
                view[key] = measured[key]
        result[name] = view
    if any(not nodes[name]['name_accessible'] for name in result):
        raise ValueError('A private implementation escaped into public proxy subjects')
    return result


def reject_unqualified_projections(index: dict, qualified: dict | None = None) -> None:
    # Preparation is intentionally not a production permission bit. All paths
    # into emit must first implement and verify the missing owner contracts.
    qualified = qualified or {}
    observed = [row['qualified_name'] for row in index['records'] if row.get('persistent_template')]
    if qualified and (set(observed) != qualified.keys() or len(observed) != len(qualified)):
        raise ValueError('Persistent projection family differs from its complete source qualification')
    pending = [row['qualified_name'] for row in index['records'] if row.get('persistent_template')
               and (row['qualified_name'] not in qualified or row != qualified[row['qualified_name']])]
    if pending:
        raise ValueError('Persistent inheritance projections require source/Handle-OCAF ownership qualification before emit: '+', '.join(pending))


def qualify_public_preparation(graph_path: Path, measurement: Path, discovery: dict) -> dict:
    """Requalify real traits and private-base projection, never production admission."""
    checks = read_json(measurement/'checks.json')
    if (checks.get('status') != 'passed_public_traits_and_proxy_view_preparation_only'
            or checks.get('new_proxy_inputs') != 0 or checks.get('private_implementation_proxies') != 0
            or checks['inheritance']['sha256'] != sha256(graph_path)):
        raise ValueError('Public persistent preparation provenance changed')
    for key in ('public_traits','measured_records','projected_records'):
        proof = checks[key]
        if sha256(Path(proof['path'])) != proof['sha256']:
            raise ValueError('Public persistent preparation evidence changed: '+key)
    graph = read_json(graph_path)
    actual = read_json(measurement/'measured-records.json')['records']
    projection = read_json(measurement/'projected-records.json')['records']
    expected = public_subjects(graph)
    if actual.keys() != expected.keys():
        raise ValueError('Public persistent family was changed or narrowed')
    headers = {row['include']:row for row in discovery['headers']}
    for node in graph['records'].values():
        row = headers[node['record']['header']]
        if sha256(Path(row['path'])) != row['sha256']:
            raise ValueError('Persistent preparation header changed')
    traits = read_json(measurement/'type-traits.json')
    if traits['status'] != 'clang_traits_observed_not_swig_generated' or traits.get('failures') or traits['types'].keys() != actual.keys():
        raise ValueError('Persistent public traits are not complete')
    for name,row in actual.items():
        if not validate_public_subject(row,graph) or not row.get('traits_measured'):
            raise ValueError('Persistent trait declaration changed: '+name)
        if any(row.get(key) != value for key,value in traits['types'][name].items()):
            raise ValueError('Persistent measured trait was overwritten: '+name)
    if project_public_inheritance(graph,actual) != projection:
        raise ValueError('Private inherited API projection changed or omitted declarations')
    return {'status':'passed_public_traits_and_inheritance_projection_only',
        'public_types':len(actual),
        'concrete_public_types':sum(graph['records'][name]['source_kind']=='original_concrete_AST' for name in actual),
        'private_implementation_proxies':0,'private_inherited_methods':sum(
            len(row['persistent_template']['private_inherited_methods']) for row in projection.values()),
        'public_traits':checks['public_traits'],'graph':checks['inheritance'],
        'measurement':{'path':str(measurement/'checks.json'),'sha256':sha256(measurement/'checks.json')},
        'new_API_inputs':0,'owner_qualification':'not_completed','SWIG':'not_run',
        'native_managed_runtime_GC_fault_packages':'not_run'}

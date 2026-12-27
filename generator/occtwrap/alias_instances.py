"""D179: index class-template specializations that OCCT itself names with a public alias.

OCCT publishes many concrete types only as aliases of a class template
specialization (BRepGraph_EdgeId = BRepGraph_NodeId::Typed<Kind::Edge>,
Graphic3d_BndBox3d = BVH_Box<double, 3>, TColStd_PackedMapOfInteger =
NCollection_PackedMap<int>). Their members are template patterns until one
concrete instance is indexed. For each namespace-scope alias whose target is such
a specialization, one probe translation unit explicitly instantiates exactly that
target with the frozen production compiler and flags, and names it once more with
a probe alias. The probe alias links (by AST declaration ID, never by spelling) to
the one specialization whose declarations are read. Instantiation errors or
warnings leave that type pending; nothing else is inferred.

The indexed record then passes every ordinary trait, storage, linkage, ownership
and binding policy, exactly like a non-template class. Reviewed recipe families
(NCollection_Vec*, math_VectorBase) and approved container families are left to
their own contracts, and a target already indexed elsewhere is skipped.
"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import re
import subprocess

from .canonical_spellings import apply as apply_spelling
from .model import Header, sha256, write_json

SEMANTICS = 'auto_alias_template_instance_D179'
PROBE_SUFFIX = '_OCCTAliasInstance'
TEMPLATE = re.compile(r'([A-Za-z_]\w*(?:::[A-Za-z_]\w*)*)<(.*)>')
# A conservative type-id grammar: identifiers, scopes, template brackets, commas,
# integer literals, pointers/references and the words of fundamental types.
TARGET = re.compile(r'[A-Za-z_][\w:<>, *&]*')


def split_arguments(text: str) -> list[str] | None:
    depth, start, result = 0, 0, []
    for position, character in enumerate(text):
        if character == '<':
            depth += 1
        elif character == '>':
            depth -= 1
            if depth < 0:
                return None
        elif character == ',' and depth == 0:
            result.append(text[start:position].strip())
            start = position + 1
    if depth:
        return None
    result.append(text[start:].strip())
    return result


def reviewed_families(config: dict) -> set[str]:
    from .containers import FAMILIES
    families = set(FAMILIES)
    for name in config.get('concrete_template_types', []):
        match = TEMPLATE.fullmatch(name)
        if match:
            families.add(match.group(1))
    return families


def split_scopes(name: str) -> list[str]:
    """Split a qualified name at its top-level `::`, keeping template arguments whole."""
    depth, start, parts = 0, 0, []
    position = 0
    while position < len(name):
        character = name[position]
        if character == '<':
            depth += 1
        elif character == '>':
            depth -= 1
        elif depth == 0 and name.startswith('::', position):
            parts.append(name[start:position])
            start = position + 2
            position += 1
        position += 1
    parts.append(name[start:])
    return parts


def split_template(name: str) -> tuple[str, str] | None:
    """(template, argument text) of a specialization; its scopes may be instances themselves
    (NCollection_DynamicArray<int>::DynamicIterator<true>)."""
    *scopes, last = split_scopes(name)
    match = re.fullmatch(r'([A-Za-z_]\w*)<(.*)>', last)
    if not match or not all(re.fullmatch(r'[A-Za-z_]\w*(?:<.*>)?', scope) for scope in scopes):
        return None
    return '::'.join([*scopes, match.group(1)]), match.group(2)


def enclosing_scopes(qualified: str) -> list[str]:
    """The record itself, then each enclosing class/namespace, innermost first."""
    parts = split_scopes(qualified)
    return ['::'.join(parts[:count]) for count in range(len(parts), 0, -1)]


def resolve_scoped(spelling: str, scopes: list[str], known: set[str]) -> str:
    """D179: Clang prints a base or injected class name as written. Inside a class or
    namespace an unqualified name denotes the innermost enclosing scope that declares
    it (MathOpt::GlobalConfig : NDimConfig is MathOpt::NDimConfig). A name that is
    already known, already qualified, or declared by no enclosing scope is unchanged."""
    head = spelling.split('<', 1)[0].strip()
    if not re.fullmatch(r'[A-Za-z_]\w*', head) or spelling in known or head in known:
        return spelling
    for scope in scopes:
        if scope + '::' + head in known:
            return scope + '::' + spelling
    return spelling


def qualify_scoped_bases(records: dict, enums: dict) -> list[dict]:
    """Resolve unqualified base spellings of ordinary records after all fragments merge.

    Concrete instances are skipped: their declarations are re-read from their own
    probe AST by qualify(), and their spellings are fixed by injected_class_name()."""
    known = set(records) | set(enums)
    changes = []
    for name in sorted(records):
        row = records[name]
        if row.get('concrete_template'):
            continue
        scopes = enclosing_scopes(name)[1:]  # A class cannot derive from its own member.
        for key in ('bases', 'storage_bases'):
            resolved = [resolve_scoped(base, scopes, known) for base in row.get(key, [])]
            if resolved != row.get(key, []):
                changes.append({'record': name, 'field': key, 'written': row[key], 'resolved': resolved})
                row[key] = resolved
    return changes


def directive_base_candidates(records: dict) -> list[tuple[str, str, str]]:
    """(record, written base, namespace-scope record of that name) for unresolved bases."""
    by_last: dict[str, list[str]] = {}
    for name, row in records.items():
        scope = '::'.join(split_scopes(name)[:-1])
        if scope and scope not in records and not row.get('template') and '<' not in name:
            by_last.setdefault(split_scopes(name)[-1], []).append(name)
    rows = []
    for name in sorted(records):
        row = records[name]
        if row.get('template') or row.get('concrete_template'):
            continue
        for base in row.get('bases', []):
            if base not in records and re.fullmatch(r'[A-Za-z_]\w*', base):
                rows += [(name, base, target) for target in sorted(by_last.get(base, [])) if target != name]
    return rows


def prove_directive_bases(records: dict, clang: str, flags_by_header: dict, output: Path) -> list[dict]:
    """Resolve a base named through a using-directive (MathOpt::GlobalConfig : NDimConfig is
    MathUtils::NDimConfig). Clang's AST prints only the written name, so every namespace-scope
    record with that name is compiled against the derived class with __is_base_of; the
    spelling is replaced only when exactly one candidate is a base."""
    results: dict[tuple, list[str]] = {}
    changes = []
    for position, (name, base, target) in enumerate(directive_base_candidates(records)):
        header, target_header = records[name]['header'], records[target]['header']
        directory = output / 'directive-bases' / str(position)
        directory.mkdir(parents=True, exist_ok=False)
        source = directory / 'base.cxx'
        source.write_text(f'#include <{header}>\n#include <{target_header}>\n'
                          f'static_assert(__is_base_of(::{target}, ::{name}) && !__is_same(::{target}, ::{name}));\n', encoding='utf-8')
        command = [clang, *flags_by_header[header], '-fsyntax-only', '-fno-color-diagnostics', str(source)]
        process = subprocess.run(command, capture_output=True, check=False)
        (directory / 'diagnostics.log').write_bytes(process.stderr)
        write_json(directory / 'command.json', {'command': command, 'exit_code': process.returncode,
                                                'source_sha256': sha256(source), 'record': name, 'base': base, 'candidate': target})
        if process.returncode == 0:
            results.setdefault((name, base), []).append(target)
    for (name, base), targets in sorted(results.items()):
        if len(targets) != 1:
            continue
        for key in ('bases', 'storage_bases'):
            row = records[name]
            resolved = [targets[0] if item == base else item for item in row.get(key, [])]
            if resolved != row.get(key, []):
                changes.append({'record': name, 'field': key, 'written': row[key], 'resolved': resolved, 'proof': 'is_base_of'})
                row[key] = resolved
    return changes


def size_container_spellings(records: dict, rid: str) -> list[dict]:
    """Spell one native container identity once when an instance desugars size_t.

    A concrete instance's AST prints NCollection_Array1<unsigned long long> where ordinary
    declarations write NCollection_Array1<size_t>. Both are the same C++ type on the RID, so
    a second %template would be a duplicate. Only instance spellings change, and only when an
    ordinary declaration already names the size_t form. Map keys and record templates
    (NCollection_Vec3) keep their measured names. Runs on the normalized index copy: the
    recorded instance declarations stay byte-identical to their AST evidence."""
    from .containers import FAMILIES, MAP_FAMILIES
    native = 'unsigned long long' if rid.startswith('win-') else 'unsigned long'
    family = '(' + '|'.join(re.escape(name) for name in sorted(FAMILIES - MAP_FAMILIES.keys())) + ')'
    single = re.compile(r'(?<![\w:])' + family + '<' + native + '>')
    sized = re.compile(r'(?<![\w:])' + family + '<(?:std::)?size_t>')

    def spellings(row):
        for method in row.get('methods', []):
            yield method['result']
            yield from (item['type'] for item in method['parameters'])
        yield from (item['type'] for item in row.get('field_declarations', []))

    written = {family for row in records.values() if not row.get('concrete_template')
               for text in spellings(row) for family in sized.findall(text or '')}
    changes = []

    def fix(text):
        return single.sub(lambda match: match.group(1) + '<size_t>' if match.group(1) in written else match.group(0), text) if text else text

    for name in sorted(records):
        row = records[name]
        if not row.get('concrete_template'):
            continue
        for method in row.get('methods', []):
            before = [method['result'], *(item['type'] for item in method['parameters'])]
            method['result'] = fix(method['result'])
            for item in method['parameters']:
                item['type'] = fix(item['type'])
            after = [method['result'], *(item['type'] for item in method['parameters'])]
            if before != after:
                changes.append({'record': name, 'signature': method['signature'], 'written': before, 'resolved': after})
    return changes


def injected_class_name(record) -> None:
    """Qualify the injected class name of a nested class-template instance.

    Inside BRepGraph_NodeId::Typed<Kind::Edge> Clang prints its own type as
    `Typed<BRepGraph_NodeId::Kind::Edge>`. In that scope the unqualified template name
    can only denote the enclosing BRepGraph_NodeId::Typed, so every spelling of the
    record's declarations is rewritten to that qualified family name."""
    match = split_template(record.qualified_name)
    if not match or len(split_scopes(match[0])) < 2:
        return
    family = match[0]
    last = split_scopes(family)[-1]
    pattern = re.compile(r'(?<![\w:])' + re.escape(last) + r'(?=\s*<)')

    def fix(value):
        return pattern.sub(family, value) if value else value
    record.bases = [fix(item) for item in record.bases]
    record.storage_bases = [fix(item) for item in record.storage_bases]
    for field in (*record.storage_fields, *record.field_declarations):
        field.type = fix(field.type)
    for method in record.methods:
        method.result = fix(method.result)
        for parameter in method.parameters:
            parameter.type = fix(parameter.type)
        owner = record.qualified_name + '::'
        if method.signature.startswith(owner):
            method.signature = owner + fix(method.signature[len(owner):])


USED_ORIGIN = 'used_type'
HANDLE = re.compile(r'(?:opencascade|occ)::handle<(.*)>')


def used_type(spelling: str) -> str:
    """The class type a declaration names: cv-qualifiers, references, pointers and an
    outer Handle removed. Function-pointer and array spellings fail TARGET later."""
    if '<' in (spelling or ''):
        # Marks inside the argument list belong to the arguments (NCollection_Map<const T *>).
        begin, end = spelling.index('<'), spelling.rindex('>') + 1
        outer = re.sub(r'\b(?:const|volatile)\b|[&*]+', ' ', spelling[:begin] + '\x01' + spelling[end:]).strip()
        value = re.sub(r'\s+', ' ', outer).replace('\x01', spelling[begin:end])
        if HANDLE.fullmatch(re.sub(r'\s*([<>,])\s*', r'\1', value)):
            # Only the Handle's own argument loses its qualifier (handle<const T>); a qualifier inside
            # that argument is part of the type (handle<NCollection_Shared<NCollection_Map<const T *>>>, D187).
            value = re.sub(r'((?:opencascade|occ)::handle\s*<)\s*(?:const|volatile)\s+', r'\1', value)
    else:
        value = re.sub(r'\b(?:const|volatile)\b', ' ', spelling or '')
        value = re.sub(r'[&*]+', ' ', value).strip()
    value = re.sub(r'\s+', ' ', value)
    value = re.sub(r'\s*([<>,])\s*', lambda match: match.group(1) + (' ' if match.group(1) == ',' else ''), value)
    match = HANDLE.fullmatch(value)
    return used_type(match.group(1)) if match else value


def instance_aliases(node: dict) -> dict[str, str]:
    """Member alias names of one specialization with the class types the compiler gives them."""
    result = {}
    for child in node.get('inner', []):
        if child.get('kind') in ('TypeAliasDecl', 'TypedefDecl') and child.get('name'):
            target = child['type'].get('desugaredQualType', child['type']['qualType'])
            if re.search(r'[<:]', target) and TARGET.fullmatch(target) and not target.startswith(('typename ', 'std::')):
                result[child['name']] = target
    return result


def substitute_aliases(spelling: str, aliases: dict[str, str]) -> str:
    """The compiler's type for a declaration that is only a member alias with cv/ref/pointer marks."""
    match = re.fullmatch(r'(const )?([A-Za-z_]\w*)(\s*[&*]*)', spelling or '')
    return (match.group(1) or '') + aliases[match.group(2)] + match.group(3) if match and match.group(2) in aliases else spelling


def spelling_names(fragments: list[dict]):
    """The lexical resolver of the indexed declarations, with the names it can resolve to."""
    from .type_names import TypeNames
    records = {row['qualified_name']: row for fragment in fragments for row in fragment['records']}
    templates = {name for name, row in records.items() if row.get('template')}
    known = set(records) | {row['name'] for fragment in fragments for row in fragment.get('enums', [])}
    return TypeNames([row for fragment in fragments for row in fragment['aliases']
                      if not any(row['name'].startswith(template + '::') for template in templates)], known), known, templates


def probe_spellings(config: dict, fragments: list[dict], headers: dict, clang: str, flags_by_toolkit: dict, output: Path) -> list[dict]:
    """One round of canonical_spellings for every record that is not a template pattern."""
    from .canonical_spellings import probe as probe_canonical
    from .policy import PRIMITIVES
    names, known, templates = spelling_names(fragments)
    records = [row for fragment in fragments for row in fragment['records']
               if not row.get('template') and not any(row['qualified_name'].startswith(name + '::') for name in templates)
               and not row['qualified_name'] in config.get('exclude_types', [])
               and (not row.get('nested') or row.get('nested_public', True))]
    return probe_canonical(records, names, known | templates, set(PRIMITIVES), headers, clang, flags_by_toolkit, output)


def candidates(config: dict, fragments: list[dict]) -> list[dict]:
    records = {row['qualified_name']: row for fragment in fragments for row in fragment['records']}
    templates = {name for name, row in records.items() if row.get('template')}
    families = reviewed_families(config)
    rows: dict[str, dict] = {}
    if config.get('auto_used_template_instances'):
        # D179: a class-template specialization that a non-template public declaration
        # names as a base, parameter, result or field type, probed exactly like an alias
        # target, from the header of a class that names it (so its arguments are visible).
        known = set(records) | {row['name'] for fragment in fragments for row in fragment.get('enums', [])}
        uses: dict[str, set] = {}
        # Bindings see normalized spellings: an alias argument (BRepGraph_EdgeId, GLuint64) is
        # already resolved there, so the instance must carry the resolved name as well.
        from .type_names import TypeNames
        names = TypeNames([row for fragment in fragments for row in fragment['aliases']
                           if not any(row['name'].startswith(template + '::') for template in templates)], known)
        resolved: dict[tuple, str] = {}

        def note(spelling, user_scopes, header):
            target = resolve_scoped(used_type(spelling), user_scopes, known)
            # D187: a member or namespace alias (BRepGraph_Tool::CoEdgeUsage written as CoEdgeUsage,
            # IMeshData::VectorOfInteger) names its specialization only through the resolver.
            if '<' in target or target not in known:
                context = user_scopes[0] if user_scopes else ''
                if (target, context) not in resolved:
                    resolved[target, context] = used_type(names.resolve(target, context))
                target = resolved[target, context]
            uses.setdefault(target, set()).add(header)
        for fragment in fragments:
            for record in fragment['records']:
                if record.get('template'):
                    continue
                user_scopes = enclosing_scopes(record['qualified_name'])
                spell = lambda value: apply_spelling(value, record.get('type_spellings'))
                for base in record.get('bases', []):
                    note(base, user_scopes, record['header'])
                for target in record.get('concrete_template', {}).get('member_aliases', {}).values() if record.get('concrete_template') else ():
                    if config.get('auto_instance_member_types'):
                        note(target, user_scopes, record['header'])
                for method in record.get('methods', []):
                    if method.get('access', 'public') != 'public' or method.get('template'):
                        continue
                    note(spell(method.get('canonical_result') or method.get('result')), user_scopes, record['header'])
                    for parameter in method.get('parameters', []):
                        note(spell(parameter['type']), user_scopes, record['header'])
                for field in record.get('field_declarations', []):
                    note(re.sub(r'\[[^\]]*\]', '', field.get('canonical_type') or field['type']), user_scopes, record['header'])
            for scope in fragment.get('scopes', []):
                headers = scope.get('headers') or [fragment['header']['include']]
                for method in scope.get('methods', []):
                    if method.get('template'):
                        continue
                    for spelling in (method.get('canonical_result') or method.get('result'),
                                     *(item['type'] for item in method.get('parameters', []))):
                        note(spelling, enclosing_scopes(scope['name']) if scope.get('name') else [], headers[0])
        for target, headers in sorted(uses.items()):
            owner, _, member = target.rpartition('::')
            if (config.get('auto_instance_member_classes') and target not in records and TARGET.fullmatch(target)
                    and re.fullmatch(r'[A-Za-z_]\w*', member) and owner in records and records[owner].get('concrete_template')
                    and split_template(owner) and '::' not in split_template(owner)[0]):
                # D179 batch 6: a member class of an indexed instance (NCollection_FlatMap<K>::Iterator).
                rows[target] = {'semantics': SEMANTICS, 'origin': USED_ORIGIN, 'type': target, 'template': split_template(owner)[0],
                                'member_of': owner, 'aliases': [], 'alias_headers': [], 'use_headers': sorted(headers)}
                continue
            match = split_template(target) if config.get('auto_instance_member_types') else (
                TEMPLATE.fullmatch(target).groups() if TEMPLATE.fullmatch(target) else None)
            if not match or not TARGET.fullmatch(target):
                continue
            family, arguments = match[0], split_arguments(match[1])
            scope = '::'.join(split_scopes(family)[:-1]) or None
            if (arguments is None or family.startswith(('std::', 'opencascade::')) or family in families
                    or target in records or not (family in templates or scope in records)):
                continue
            rows[target] = {'semantics': SEMANTICS, 'origin': USED_ORIGIN, 'type': target, 'template': family,
                            'aliases': [], 'alias_headers': [], 'use_headers': sorted(headers)}
    for fragment in fragments:
        for alias in fragment['aliases']:
            target = alias['type'].strip()
            match = TEMPLATE.fullmatch(target)
            if alias.get('nested') or '::' in alias['name'] or not match or not TARGET.fullmatch(target):
                continue
            family, arguments = match.group(1), split_arguments(match.group(2))
            scope = family.rsplit('::', 1)[0] if '::' in family else None
            if (not arguments or family.startswith(('std::', 'opencascade::')) or family in families
                    or target in records or not (family in templates or scope in records)):
                continue
            row = rows.get(target)
            if row is None or row.get('origin') == USED_ORIGIN:
                # A public alias is the stronger identity; it replaces a use-site candidate.
                row = rows[target] = {'semantics': SEMANTICS, 'type': target, 'template': family,
                                      'aliases': [], 'alias_headers': []}
            if alias['name'] not in row['aliases']:
                row['aliases'].append(alias['name'])
            if alias['header'] not in row['alias_headers']:
                row['alias_headers'].append(alias['header'])
    for entry in config.get('explicit_template_instances', []):
        target = entry['type'].strip()
        header = entry['header'].strip()
        match = split_template(target)
        if not match or not TARGET.fullmatch(target) or target in records or target in rows:
            continue
        family, arguments = match[0], split_arguments(match[1])
        scope = '::'.join(split_scopes(family)[:-1]) or None
        if arguments is None or family.startswith(('std::', 'opencascade::')) or family in families or not (family in templates or scope in records):
            continue
        rows[target] = {'semantics': SEMANTICS, 'origin': 'explicit', 'type': target, 'template': family,
                        'aliases': [], 'alias_headers': [], 'use_headers': [header]}
    for row in rows.values():
        if config.get('auto_instance_member_types'):
            row['member_types'] = True
        row['aliases'].sort()
        row['alias_headers'].sort()
        found = None if row.get('member_of') else split_template(row['type'])
        argument_headers = sorted({records[name]['header'] for name in re.findall(r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*', found[1])
                                   if name in records and records[name].get('header') and not records[name].get('template')}
                                  if found else ())
        if argument_headers:
            row['argument_headers'] = argument_headers
    return [rows[name] for name in sorted(rows)]


def probe_alias(row: dict) -> str:
    """A filter-visible name: Clang's -ast-dump-filter matches the template's last component."""
    return row['template'].split('::')[-1] + PROBE_SUFFIX


def instance_id(nodes: list[dict], row: dict) -> str | None:
    """The specialization declaration the probe alias names, from its RecordType link."""
    def walk(node):
        # Template arguments name their own specializations (Vec2<double> inside
        # LinearVector<Vec2<double>>); only the aliased type itself is followed.
        yield node
        for child in node.get('inner', []):
            if child.get('kind') != 'TemplateArgument':
                yield from walk(child)
    found = []
    for node in nodes:
        if node.get('kind') == 'TypeAliasDecl' and node.get('name') == probe_alias(row):
            found += [item['decl']['id'] for item in walk(node)
                      if item.get('kind') == 'RecordType' and item.get('decl', {}).get('kind') == (
                          'CXXRecordDecl' if row.get('member_of') else 'ClassTemplateSpecializationDecl')]
    return found[0] if len(set(found)) == 1 else None


def partial_specialization(nodes: list[dict], row: dict) -> dict | None:
    """The partial specialization the target is instantiated from, when it is not the primary."""
    target = instance_id(nodes, row)
    pattern = next((node.get('TemplateInstantiationPattern') for node in nodes if node.get('id') == target), None)
    found = [node for node in nodes if pattern and node.get('id') == pattern
             and node.get('kind') == 'ClassTemplatePartialSpecializationDecl' and node.get('completeDefinition')
             and node.get('name') == row['template'].split('::')[-1]]
    return found[0] if len(found) == 1 else None


def primary_header(raw: str, row: dict, installed: dict[str, Header]) -> Header | None:
    """The header of the definition the target is instantiated from, read from the AST:
    its partial specialization (BVH_Tree<T, N, BVH_BinaryTree>) or the complete primary."""
    from .clang_index import AstReader
    from .concrete_templates import roots
    nodes = roots(raw)
    reader = AstReader(installed)
    reader.prepare_locations({'inner': nodes})
    special = partial_specialization(nodes, row)
    paths = {reader.source_file(special, None)} if special else {
             reader.source_file(child, None) for root in nodes if root.get('kind') == 'ClassTemplateDecl'
             and root.get('name') == row['template'].split('::')[-1]
             for child in root.get('inner', []) if child.get('kind') == 'CXXRecordDecl' and child.get('completeDefinition')}
    paths.discard(None)
    if len(paths) != 1:
        return None
    return installed.get(next(iter(paths)))


def native_identity(nodes: list[dict], row: dict) -> tuple | None:
    """The specialization's canonical template arguments, independent of the written spelling."""
    if row.get('member_of'):
        return None
    target = instance_id(nodes, row)
    for node in nodes:
        if node.get('id') != target or node.get('kind') != 'ClassTemplateSpecializationDecl':
            continue
        arguments = []
        written = split_arguments(split_template(row['type'])[1]) or []
        for position, item in enumerate(child for child in node.get('inner', []) if child.get('kind') == 'TemplateArgument'):
            if 'type' in item:
                arguments.append(item['type'].get('desugaredQualType', item['type']['qualType']))
            elif 'value' in item:
                arguments.append(str(item['value']))
            else:
                arguments.append(written[position] if position < len(written) else '')
        return (row['template'], *arguments) if arguments else None
    return None


def relocate(record: dict, header: Header) -> None:
    """Own the instance at the header that declares it together with its arguments."""
    record['header'], record['module'] = header.include, header.module


def probe(config: dict, discovery: dict, fragments: list[dict], install: Path, clang: str,
          flags_by_toolkit: dict, output: Path) -> list[dict]:
    headers = {header['include']: Header(**header) for header in discovery['headers']}
    installed = {}
    for header in headers.values():
        path = install / 'include/opencascade' / header.include
        installed[str(path.resolve())] = Header(str(path), header.include, header.toolkit, header.package, header.module, header.sha256)
    results, fragments_out = [], []
    rank = module_rank(config)
    tried: set[str] = set()
    identities: dict[tuple, str] = {}
    position = 0
    # An indexed instance can itself name further specializations (BVH_Box<double, 3>
    # derives from BVH_BaseBox<double, 3, BVH_Box>); a bounded number of rounds follows them.
    spellings: list[dict] = []
    for round_number in range(USED_ROUNDS if config.get('auto_used_template_instances') else 1):
        if config.get('auto_canonical_spellings'):
            spellings += probe_spellings(config, [*fragments, *fragments_out], headers, clang, flags_by_toolkit,
                                         output / 'canonical-spellings' / str(round_number))
        pending = [row for row in candidates(config, [*fragments, *fragments_out]) if row['type'] not in tried]
        if not pending:
            break
        # A published alias target keeps its identity before any use-site spelling of it.
        for row in sorted(pending, key=lambda item: (item.get('origin') == USED_ORIGIN, item['type'])):
            tried.add(row['type'])
            directory = output / 'alias-instances' / str(position)
            position += 1
            probe_one(row, directory, round_number, headers, installed, flags_by_toolkit, clang, rank, results, fragments_out, identities, config)
    if config.get('auto_canonical_spellings'):
        spellings += probe_spellings(config, [*fragments, *fragments_out], headers, clang, flags_by_toolkit,
                                     output / 'canonical-spellings' / 'final')
        write_json(output / 'canonical-spellings.json', {'status': 'compiler_types_observed', 'spellings': spellings})
    write_json(output / 'alias-instances.json', {'status': 'alias_instances_probed_not_swig_generated',
                                                 'semantics': SEMANTICS, 'candidates': results})
    return fragments_out


USED_ROUNDS = 4


def module_rank(config: dict):
    """Fewer transitive module dependencies first: the most basic module that can own a use-site instance."""
    graph = {item['name']: set(item.get('depends_on', [])) for item in config.get('modules', [])}

    def closure(module):
        seen, pending = set(), [module]
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(graph.get(current, ()))
        return len(seen)
    return closure


def probe_one(row, directory, round_number, headers, installed, flags_by_toolkit, clang, rank, results, fragments_out, identities, config=None):
    from .concrete_templates import extract, roots
    directory.mkdir(parents=True, exist_ok=False)
    status = {'type': row['type'], 'aliases': row['aliases'], 'origin': row.get('origin', 'alias'),
              'round': round_number, 'directory': str(directory)}
    if row['alias_headers']:
        include = row['alias_headers'][0]
    else:
        usable = [item for item in row['use_headers'] if item in headers]
        include = min(usable, key=lambda item: (rank(headers[item].module), item)) if usable else row['use_headers'][0]
    if include not in headers:
        results.append(status | {'status': 'skipped', 'reason': 'alias header is not a discovered public header'})
        return
    source, ast, diagnostics = directory/'instantiate.cxx', directory/'ast.jsons', directory/'diagnostics.log'
    command = [clang, *flags_by_toolkit[headers[include].toolkit], '-fsyntax-only', '-fno-color-diagnostics',
               '-Xclang', '-ast-dump=json', '-Xclang', '-ast-dump-filter=' + row['template'].split('::')[-1], str(source)]

    def run(text, log):
        source.write_text(text, encoding='utf-8')
        with ast.open('wb') as stdout, log.open('wb') as stderr:
            result = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
        return result, log, log.read_text(encoding='utf-8', errors='replace')

    prereqs = [item for item in (config or {}).get('header_prerequisites', {}).get(include, ()) if item != include and item in headers]
    includes = ''.join(f'#include <{item}>\n' for item in prereqs) + f'#include <{include}>\n'
    named = f'using {probe_alias(row)} = ::{row["type"]};\n'
    # The class-key must match the primary declaration (-Wmismatched-tags); the
    # other key is tried once, and any other diagnostic still leaves it pending.
    for key in ('class', 'struct'):
        process, log, text = run(includes + f'template {key} {row["type"]};\n' + named, diagnostics)
        if 'mismatched-tags' not in text:
            break
    failed = lambda: bool(process.returncode or re.search(r'\b(?:warning|error):', text))
    # D187: an alias header may only declare an argument (IntPolyh_ArrayOfTriangles.hxx and
    # IntPolyh_Triangle); a second attempt also includes the headers of the argument classes.
    extra = [item for item in row.get('argument_headers', []) if item != include and item in headers]
    used_extra: list[str] = []
    if failed() and extra:
        # Kept only when it compiles, or leaves fewer failing member bodies: with the argument
        # incomplete, IntPolyh_Array<IntPolyh_Triangle> also fails in its constructor and Value.
        first = member_failures(text, source, row['type'])
        with_arguments = includes + ''.join(f'#include <{item}>\n' for item in extra)
        second = run(with_arguments + f'template {key} {row["type"]};\n' + named, directory/'diagnostics-arguments.log')
        second_failed = bool(second[0].returncode or re.search(r'\b(?:warning|error):', second[2]))
        members = member_failures(second[2], source, row['type']) if second_failed else []
        if not second_failed or (members and (not first or len(members) < len(first))):
            includes, used_extra = with_arguments, extra
            process, log, text = second
        elif not first:
            # The first attempt stands and nothing runs after it: write its source and AST again,
            # so that the receipt describes the attempt whose diagnostics are kept.
            process, log, text = run(includes + f'template {key} {row["type"]};\n' + named, diagnostics)
    # D187: when every error is inside the body of a member that explicit instantiation compiles
    # (IntPolyh_Array<IntPolyh_Edge>::Dump calls the element's Dump() without its argument), the
    # class itself is instantiated implicitly and those members are excluded, not the class.
    uninstantiable = member_failures(text, source, row['type']) if failed() else []
    if uninstantiable:
        process, log, text = run(includes + named + implicit_probe(row['type']), directory/'diagnostics-implicit.log')
    receipt = directory/'command.json'

    def record_attempt():
        write_json(receipt, {'command': command, 'exit_code': process.returncode, 'cwd': str(Path.cwd()),
                             'ast_sha256': sha256(ast), 'source_sha256': sha256(source), 'diagnostics_sha256': sha256(log)})
    record_attempt()
    if failed():
        reason = ('implicit instance fails where the wrapper uses an object (destructor or vtable)' if uninstantiable
                  else 'explicit instantiation failed or warned')
        results.append(status | {'status': 'pending', 'reason': reason, 'diagnostics': str(diagnostics)})
        return
    raw = ast.read_text(encoding='utf-8')
    header = primary_header(raw, row, installed)
    if header is None:
        results.append(status | {'status': 'pending', 'reason': 'primary template definition header is absent or ambiguous'})
        return
    recipe = {name: value for name, value in row.items() if name != 'argument_headers'} | {'header': header.include, 'header_sha256': header.sha256}
    if used_extra:
        recipe['argument_headers'] = used_extra
    if uninstantiable:
        recipe['implicit_instance'] = True
    try:
        fragment = extract(raw, recipe, header)
    except (ValueError, KeyError) as error:
        results.append(status | {'status': 'pending', 'reason': 'instance declarations not proven: ' + str(error)})
        return
    if uninstantiable:
        # D192: an implicit instance carries no member bodies, so every other member of
        # IntPolyh_Array<IntPolyh_Edge> looked like a declaration without a definition. Each one
        # is now instantiated by name; the AST then shows its body as it does for a whole class.
        instance = includes + named + implicit_probe(row['type'])
        process, log, text = run(instance + member_instantiations(fragment['records'][0], uninstantiable),
                                 directory/'diagnostics-members.log')
        if failed():
            process, log, text = run(instance, directory/'diagnostics-implicit.log')
        record_attempt()
        fragment = extract(ast.read_text(encoding='utf-8'), recipe, header)
    virtual = virtual_failures(fragment['records'][0], uninstantiable)
    if virtual:
        results.append(status | {'status': 'pending', 'reason': 'virtual member body does not compile: ' + ', '.join(virtual),
                                 'diagnostics': str(diagnostics)})
        return
    identity = native_identity(roots(raw), row)
    if identity is not None and identities.setdefault(identity, row['type']) != row['type']:
        results.append(status | {'status': 'equivalent', 'same_native_type_as': identities[identity]})
        return
    # The record's own header is what every later probe and wrapper includes. Use the
    # template's header when it alone instantiates the target (BVH_Box<double, 3>);
    # otherwise the alias header, which also declares the arguments (Extrema_ExtPC).
    record_header = include
    if header.include != include and not uninstantiable and not used_extra:
        alone = directory/'instantiate-primary-header.cxx'
        alone.write_text(f'#include <{header.include}>\ntemplate {key} {row["type"]};\n', encoding='utf-8')
        check = subprocess.run([clang, *flags_by_toolkit[header.toolkit], '-fsyntax-only', '-fno-color-diagnostics', str(alone)],
                               capture_output=True, check=False)
        (directory/'primary-header-diagnostics.log').write_bytes(check.stderr)
        if not check.returncode and not re.search(rb'\b(?:warning|error):', check.stderr):
            record_header = header.include
    recipe['record_header'] = record_header
    relocate(fragment['records'][0], headers[record_header])
    source_header = headers[record_header]
    fragment['header'] = asdict(source_header)
    fragment['records'][0]['concrete_template'] = {
        'template': row['template'], 'storage_semantics': SEMANTICS, 'recipe': recipe,
        'header_sha256': header.sha256, 'ast_path': str(ast.resolve()), 'ast_sha256': sha256(ast),
        'command_path': str(receipt.resolve()), 'command_sha256': sha256(receipt),
        'primary_header_path': header.path}
    used = fragment.pop('member_aliases', None)
    if used:
        fragment['records'][0]['concrete_template']['member_aliases'] = used
    if uninstantiable:
        fragment['records'][0]['concrete_template']['uninstantiable_members'] = uninstantiable
    fragments_out.append(fragment)
    results.append(status | {'status': 'indexed', 'header': header.include,
                             **({'uninstantiable_members': uninstantiable, 'first_diagnostics': str(diagnostics)} if uninstantiable else {}),
                             **({'argument_headers': used_extra} if used_extra else {})})


DIAGNOSTIC = re.compile(r'(?P<file>.*?):(?P<line>\d+):(?P<column>\d+): (?P<kind>error|warning|note): (?P<text>.*)')
REQUESTED = re.compile(r"in instantiation of member function '(?P<name>.+)' requested here")


def implicit_probe(type_name: str) -> str:
    """D187: the implicit instance is used as the wrapper uses it. Deleting an object defines the
    destructor and, for a polymorphic class, the vtable, which instantiates every virtual member:
    BOPTools_PairSelector<2>::RejectNode (an override) does not compile, so no object of that type
    can exist in C++ either (lp35 native build)."""
    return (f'static_assert(sizeof(::{type_name}) > 0, "complete class");\n'
            '#include <type_traits>\n'
            'template <class T> void OCCT_ProbeObjectUse(T *object) { if constexpr (std::is_destructible_v<T>) delete object; }\n'
            f'template void OCCT_ProbeObjectUse<::{type_name}>(::{type_name} *);\n')


def member_instantiations(record: dict, uninstantiable: list[str]) -> str:
    """D192: one explicit instantiation for each public member that does compile."""
    lines = []
    for method in record.get('methods', []):
        if (method['kind'] not in ('CXXMethodDecl', 'CXXConstructorDecl') or method['name'] in uninstantiable
                or method.get('access', 'public') != 'public' or method.get('friend_owner')
                or any(method.get(key) for key in ('template', 'deleted', 'variadic', 'abstract', 'ref_qualifier'))):
            continue
        returned = '' if method['kind'] == 'CXXConstructorDecl' else method['result'] + ' '
        lines.append(f"template {returned}{record['qualified_name']}::{method['name']}("
                     + ', '.join(parameter['type'] for parameter in method['parameters']) + ')'
                     + (' const' if method.get('const') else '') + ';\n')
    return ''.join(lines)


def virtual_failures(record: dict, names: list[str]) -> list[str]:
    """D187: uninstantiable members that are virtual; every object needs their bodies (vtable)."""
    return sorted({method['name'] for method in record.get('methods', [])
                   if method['name'] in names and (method.get('virtual_method') or method.get('abstract'))})


def member_failures(text: str, source: Path, type_name: str) -> list[str]:
    """D187: the members of the probed class whose bodies fail explicit instantiation, or [] when
    any diagnostic is a warning or an error that no such member body explains."""
    groups: list[list[re.Match]] = []
    for line in text.splitlines():
        match = DIAGNOSTIC.fullmatch(line.strip())
        if not match:
            # A diagnostic without a location ("fatal error: too many errors emitted" at Clang's
            # error limit) means the list of failing members may be incomplete.
            if re.search(r'\b(?:error|warning):', line):
                return []
            continue
        if match['kind'] != 'note':
            groups.append([match])
        elif groups:
            groups[-1].append(match)
    names = set()
    for group in groups:
        if group[0]['kind'] != 'error':
            return []
        requested = [REQUESTED.fullmatch(note['text']) for note in group[1:] if Path(note['file']).name == source.name]
        requested = [item for item in requested if item]
        if not requested:
            return []
        *owner, member = split_scopes(requested[-1]['name'])
        if re.sub(r'\s+', '', '::'.join(owner)) != re.sub(r'\s+', '', type_name) or not re.fullmatch(r'[A-Za-z_]\w*|operator\W+', member):
            return []
        names.add(member)
    return sorted(names)


def qualify(record: dict, discovery: dict) -> None:
    """Re-read the recorded instance from its exact AST and compare its declarations."""
    from .concrete_templates import extract, declaration_identity
    from .model import read_json
    proof = record['concrete_template']
    recipe = proof['recipe']
    if proof.get('storage_semantics') != SEMANTICS or recipe.get('semantics') != SEMANTICS or recipe['type'] != record['qualified_name']:
        raise ValueError('Alias template instance identity changed: ' + record['qualified_name'])
    headers = [Header(**header) for header in discovery['headers'] if header['include'] == recipe['header']]
    ast, command, installed = Path(proof['ast_path']), Path(proof['command_path']), Path(proof['primary_header_path'])
    if (len(headers) != 1 or sha256(ast) != proof['ast_sha256'] or sha256(command) != proof['command_sha256']
            or read_json(command)['exit_code'] != 0 or read_json(command)['ast_sha256'] != sha256(ast)
            or headers[0].sha256 != recipe['header_sha256'] or sha256(Path(headers[0].path)) != headers[0].sha256
            or sha256(installed) != headers[0].sha256):
        raise ValueError('Alias template instance evidence changed: ' + record['qualified_name'])
    header = headers[0]
    fragment = extract(ast.read_text(encoding='utf-8'), recipe,
                       Header(str(installed), header.include, header.toolkit, header.package, header.module, header.sha256))
    owners = [Header(**item) for item in discovery['headers'] if item['include'] == recipe.get('record_header')]
    if len(owners) != 1:
        raise ValueError('Alias template instance record header is absent: ' + record['qualified_name'])
    relocate(fragment['records'][0], owners[0])
    if declaration_identity(fragment['records'][0]) != declaration_identity(record) or not record.get('traits_measured'):
        raise ValueError('Alias template instance declarations or traits are not qualified: ' + record['qualified_name'])

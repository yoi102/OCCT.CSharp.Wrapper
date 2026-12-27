"""Index explicitly reviewed template instances without admitting use-site ASTs.

The first contract is an independently owned inline scalar array. It establishes
storage eligibility, not permission to expose arbitrary pointers or references.
Every member still passes the ordinary binding, linkage and ownership policies.
"""
from dataclasses import asdict
from pathlib import Path
import json
import re
import subprocess

from .inline_template_storage import recipes, validate_recipe, inspect_ast, SCALARS
from .model import Header, read_json, write_json, sha256
from . import template_members
from . import dynamic_numeric_storage


IDENTIFIER = r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*'


def valid_subject(row: dict) -> bool:
    name = row['qualified_name']
    if re.fullmatch(IDENTIFIER, name):
        return True
    concrete = row.get('concrete_template') or {}
    from . import alias_instances
    if concrete.get('storage_semantics') == alias_instances.SEMANTICS:
        # The identity is the compiler-printed alias target, re-checked against the
        # recorded probe recipe and the conservative type-id grammar.
        return bool(alias_instances.TARGET.fullmatch(name) and (concrete.get('recipe') or {}).get('type') == name
                    and name.startswith(concrete.get('template', '') + '<'))
    template, element = concrete.get('template', ''), concrete.get('element', '')
    return bool(re.fullmatch(IDENTIFIER, template) and element in SCALARS
                and name == template + '<' + element + '>')


def selected_recipes(config: dict) -> list[dict]:
    template_members.selected_types(config)
    selected = config.get('concrete_template_types', [])
    if not isinstance(selected, list) or any(not isinstance(name, str) for name in selected) or len(set(selected)) != len(selected):
        raise ValueError('Concrete template types must be a list of unique reviewed identities')
    available = {}
    for row in [*recipes(config), *dynamic_numeric_storage.recipes(config)]:
        (dynamic_numeric_storage.validate_recipe if row.get('semantics') == dynamic_numeric_storage.SEMANTICS else validate_recipe)(row)
        if row['type'] in available:
            raise ValueError('Repeated concrete template storage recipe: ' + row['type'])
        available[row['type']] = row
    if set(selected) - available.keys():
        raise ValueError('Concrete template API requires a reviewed storage recipe: ' + ', '.join(sorted(set(selected) - available.keys())))
    return [available[name] for name in sorted(selected)]


def conversion_sources(row: dict, config: dict) -> list[dict]:
    """A closed set of other, independently reviewed scalar-array identities."""
    if row.get('semantics') == dynamic_numeric_storage.SEMANTICS or not config.get('enable_concrete_template_conversions'):
        return []
    return [source for source in selected_recipes(config)
            if source['template'] == row['template'] and source['element'] != row['element']
            and all(source[key] == row[key] for key in ('header', 'header_sha256', 'field', 'extent'))]


def roots(raw: str) -> list[dict]:
    decoder, result = json.JSONDecoder(), []
    while raw.strip():
        raw = raw.lstrip()
        node, end = decoder.raw_decode(raw)
        result.append(node)
        raw = raw[end:]
    return result


def descendants(node):
    yield node
    for child in node.get('inner', []):
        yield from descendants(child)


def primary_member(pattern: str, primary: dict, nodes: list[dict]) -> dict | None:
    """Resolve an out-of-class definition back to its exact class declaration.

    Clang points TemplateInstantiationPattern at the latest redeclaration, often
    the .lxx definition. Only a real previousDecl chain ending inside this exact
    primary class is accepted; names or signatures cannot establish that link.
    """
    originals = {item['id']: item for item in descendants(primary) if item.get('id')}
    declarations = {item['id']: item for root in nodes for item in descendants(root) if item.get('id')}
    current, seen = pattern, set()
    while current not in originals:
        if current in seen:
            raise ValueError('Cyclic template member redeclaration chain')
        seen.add(current)
        node = declarations.get(current)
        if (not node or node.get('parentDeclContextId') != primary['id'] or not node.get('previousDecl')):
            return None
        previous = declarations.get(node['previousDecl'])
        if (not previous or previous.get('kind') != node.get('kind') or previous.get('name') != node.get('name')):
            return None
        current = node['previousDecl']
    return originals[current]


def extract_member(nodes, reader, primary: dict, target: str, row: dict, header: Header) -> dict:
    """A member class of one instance, linked by declaration IDs to the primary's own member class."""
    from . import alias_instances
    found, member = [], row['type'].rpartition('::')[2]

    def walk(node):
        access = 'public' if node.get('tagUsed') == 'struct' else 'private'
        for child in node.get('inner', []):
            if child.get('kind') == 'AccessSpecDecl':
                access = child['access']
            if child.get('kind') == 'CXXRecordDecl' and child.get('id') == target and child.get('name') == member:
                found.append((child, access))
            if child.get('kind') in ('ClassTemplateSpecializationDecl', 'ClassTemplateDecl'):
                walk(child)
    for node in nodes:
        if node.get('kind') in ('ClassTemplateSpecializationDecl', 'ClassTemplateDecl'):
            walk(node)
    if len(found) != 1 or found[0][1] != 'public' or not found[0][0].get('completeDefinition'):
        raise ValueError('Exactly one public member class is required: ' + row['type'])
    node = found[0][0]
    origins = {item['id']: item for item in descendants(primary) if item.get('id')}
    pattern = origins.get(node.get('TemplateInstantiationPattern'))
    if not pattern or pattern.get('kind') != 'CXXRecordDecl' or pattern.get('name') != member:
        raise ValueError('Member class primary declaration is not proven: ' + row['type'])
    scope = tuple(alias_instances.split_scopes(row['type'])[:-1])
    record = reader.read_record(node, scope, reader.source_file(node, None), False, False, header, row['type'])
    methods = {method.signature: method for method in record.methods}
    for child in node.get('inner', []):
        source = child.get('TemplateInstantiationPattern')
        if not source or child.get('isImplicit') or child.get('kind') not in ('CXXMethodDecl', 'CXXConstructorDecl', 'CXXConversionDecl'):
            continue
        origin = origins.get(source) or primary_member(source, primary, nodes)
        if (not origin or origin.get('kind') != child['kind']
                or child['kind'] == 'CXXMethodDecl' and origin.get('name') != child['name']):
            raise ValueError('Member class declaration origin is not proven: ' + row['type'])
        method = methods[reader.method(child, 'public', row['type']).signature]
        original = [item for item in origin.get('inner', []) if item.get('kind') == 'ParmVarDecl']
        if len(original) != len(method.parameters):
            raise ValueError('Member class parameter expansion requires a separate contract: ' + method.signature)
        for written, parameter in zip(original, method.parameters):
            if 'init' in written:
                parameter.default = '<native-default>'
    if any(child.get('kind') == 'FriendDecl' and any(item.get('kind') == 'FunctionDecl' for item in child.get('inner', []))
           for child in node.get('inner', [])):
        raise ValueError('Member class hidden friends require a separate contract: ' + row['type'])
    return {'header': asdict(header), 'records': [record.json()], 'enums': list(reader.enums.values()),
            'aliases': list(reader.aliases.values()), 'scopes': []}


def extract(raw: str, row: dict, header: Header, conversions=()) -> dict:
    """Require an explicit instance tied to its actual primary declaration."""
    from .clang_index import AstReader
    from . import alias_instances
    alias_instance = row.get('semantics') == alias_instances.SEMANTICS
    if not alias_instance:
        (dynamic_numeric_storage.inspect_ast if row.get('semantics') == dynamic_numeric_storage.SEMANTICS else inspect_ast)(raw, row)
    nodes = roots(raw)
    reader = AstReader({str(Path(header.path).resolve()): header})
    reader.prepare_locations({'inner': nodes})
    primary = [child for root in nodes if root.get('kind') == 'ClassTemplateDecl'
               and root.get('name') == row['template'].split('::')[-1]
               for child in root.get('inner', []) if child.get('kind') == 'CXXRecordDecl' and child.get('completeDefinition')
               and reader.source_file(child, None) == str(Path(header.path).resolve())]
    if alias_instance:
        # An instance of a partial specialization (BVH_BaseBox<T, 3, BVH_Box>) is linked to
        # that specialization's own complete declaration in its own header.
        special = alias_instances.partial_specialization(nodes, row)
        if special:
            primary = [special] if reader.source_file(special, None) == str(Path(header.path).resolve()) else []
    if len(primary) != 1:
        raise ValueError('Concrete instance primary declaration is absent or ambiguous: ' + row['type'])
    # D179 alias instances are selected by the probe alias's RecordType link to one
    # declaration ID; reviewed recipes by their single explicit type argument.
    target = alias_instances.instance_id(nodes, row) if alias_instance else None
    if row.get('member_of'):
        return extract_member(nodes, reader, primary[0], target, row, header)
    def specializations(candidates):
        return [node for node in candidates if node.get('kind') == 'ClassTemplateSpecializationDecl'
                and node.get('completeDefinition') and node.get('name') == primary[0]['name']
                and node.get('TemplateInstantiationPattern') == primary[0]['id']
                and (node.get('id') == target if alias_instance else
                     [item.get('type', {}).get('qualType') for item in node.get('inner', [])
                      if item.get('kind') == 'TemplateArgument'] == [row['element']])]
    instances = specializations(nodes)
    if not instances and alias_instance and row.get('implicit_instance'):
        # D187: an implicitly instantiated class (its explicit instantiation fails in a member body)
        # is dumped inside its class template declaration, linked by the same probe-alias ID.
        instances = specializations([child for root in nodes if root.get('kind') == 'ClassTemplateDecl'
                                     for child in root.get('inner', [])])
    if len(instances) != 1:
        raise ValueError('Exactly one explicit concrete specialization is required: ' + row['type'])
    node = instances[0]
    scope = tuple(alias_instances.split_scopes(row['template'])[:-1])
    record = reader.read_record(node, scope, reader.source_file(node, None), False, False, header, row['type'])
    # Clang deliberately omits an uninstantiated default argument expression
    # from the specialization. Its exact TemplateInstantiationPattern links to
    # the primary declaration; matching names or textual parameter types would
    # confuse overloads. Keep the default form and let its generated native
    # call instantiate the real expression during bridge compilation.
    origins = {item['id']: item for item in descendants(primary[0]) if item.get('id')}
    methods = {method.signature: method for method in record.methods}
    for child in node.get('inner', []):
        pattern = child.get('TemplateInstantiationPattern')
        if not pattern or child.get('isImplicit') or child.get('kind') not in ('CXXMethodDecl', 'CXXConstructorDecl', 'CXXConversionDecl'):
            continue
        origin = origins.get(pattern) or primary_member(pattern, primary[0], nodes)
        # Constructor and conversion names themselves contain substituted
        # template arguments. Their exact pattern ID and declaration kind, not
        # equality with the unspecialized spelling, establish their origin.
        if (not origin or origin.get('kind') != child['kind']
                or child['kind'] == 'CXXMethodDecl' and origin.get('name') != child['name']):
            raise ValueError('Concrete member primary declaration is not proven: ' + row['type'])
        method = methods[reader.method(child, 'public', row['type']).signature]
        original_parameters = [item for item in origin.get('inner', []) if item.get('kind') == 'ParmVarDecl']
        if len(original_parameters) != len(method.parameters):
            raise ValueError('Concrete member parameter expansion requires a separate contract: ' + method.signature)
        for original, parameter in zip(original_parameters, method.parameters):
            if 'init' in original:
                parameter.default = '<native-default>'
    # Ordinary readers deliberately keep member templates unresolved. Only
    # compiler-instantiated conversion constructors with the exact original
    # pattern and reviewed source identities enter this explicit instance.
    expected = {source['element']: source for source in conversions}
    if len(expected) != len(conversions):
        raise ValueError('Repeated concrete conversion source')
    for source in conversions:
        validate_recipe(source)
        if (source['element'] == row['element']
                or any(source[key] != row[key] for key in ('template', 'header', 'header_sha256', 'field', 'extent'))):
            raise ValueError('Concrete conversion requires the same reviewed scalar-array family')
    instantiated = {}
    access = 'private'
    for child in node.get('inner', []):
        if child.get('kind') == 'AccessSpecDecl':
            access = child['access']
        if child.get('kind') != 'FunctionTemplateDecl':
            continue
        for specialization in child.get('inner', []):
            arguments = [item.get('type', {}).get('qualType') for item in specialization.get('inner', [])
                         if item.get('kind') == 'TemplateArgument']
            if not arguments:
                continue
            if not conversions:
                continue  # No implicit use-site permission when disabled.
            if (len(arguments) != 1 or arguments[0] not in expected or arguments[0] in instantiated
                    or specialization.get('kind') != 'CXXConstructorDecl' or access != 'public'
                    or specialization.get('explicitlyDeleted') or specialization.get('isDeleted')):
                raise ValueError('Unreviewed concrete conversion specialization: ' + row['type'])
            original = origins.get(specialization.get('TemplateInstantiationPattern'))
            parent = next((candidate for candidate in descendants(primary[0])
                           if candidate.get('kind') == 'FunctionTemplateDecl'
                           and original is not None and original in candidate.get('inner', [])), None)
            type_parameters = [item for item in (parent or {}).get('inner', []) if item.get('kind') == 'TemplateTypeParmDecl']
            source = expected[arguments[0]]
            method = reader.method(specialization, access, row['type'])
            generic_type = row['template'] + '<' + (type_parameters[0].get('name', '') if len(type_parameters) == 1 else '') + '>'
            original_parameters = [item for item in (original or {}).get('inner', []) if item.get('kind') == 'ParmVarDecl']
            generic = [item for item in child.get('inner', []) if item.get('kind') == 'CXXConstructorDecl'
                       and not any(argument.get('kind') == 'TemplateArgument' for argument in item.get('inner', []))]
            if (not original or original.get('kind') != 'CXXConstructorDecl' or len(type_parameters) != 1
                    or len(generic) != 1
                    or len(original_parameters) != 1
                    or original_parameters[0].get('type', {}).get('qualType') != 'const ' + generic_type + ' &'
                    or len(method.parameters) != 1 or method.parameters[0].type != 'const ' + source['type'] + ' &'
                    or not method.native_symbol or not method.definition_available):
                raise ValueError('Concrete conversion constructor origin/body is not proven: ' + row['type'])
            method.template_specialization = {
                'original_signature': reader.method(generic[0], access, row['type']).signature,
                'arguments': arguments, 'source_type': source['type'], 'source_element': source['element'],
                'target_element': row['element'], 'extent': row['extent']}
            record.methods.append(method)
            instantiated[arguments[0]] = method
    if instantiated.keys() != expected.keys():
        raise ValueError('Concrete conversion constructor specializations are incomplete: ' + row['type'])
    used = {}
    if alias_instance and row.get('member_types'):
        # D179 batch 5: a member alias (iterator, allocator_type, TypeId) names the class the compiler gave it.
        aliases = alias_instances.instance_aliases(node)

        def substitute(spelling):
            result = alias_instances.substitute_aliases(spelling, aliases)
            if result != spelling:
                used[re.sub(r'\bconst\b|[&*\s]', '', spelling)] = True
            return result
        for method in record.methods:
            method.result = substitute(method.result)
            for parameter in method.parameters:
                parameter.type = substitute(parameter.type)
        used = {name: aliases[name] for name in sorted(used)}
    # Only after every lookup by Clang's own printed signature above.
    alias_instances.injected_class_name(record)
    # Hidden friend declarations are real free functions. Keep them in the
    # ordinary scope ledger; explicit class instantiation does not instantiate
    # their bodies, and linkage policy must not claim otherwise.
    friends = [asdict(reader.method(item, 'public', '::'.join(scope))) | {'friend_owner': row['type']}
               for child in node.get('inner', []) if child.get('kind') == 'FriendDecl'
               for item in child.get('inner', []) if item.get('kind') == 'FunctionDecl']
    return {**({'member_aliases': used} if used else {}), 'header': asdict(header), 'records': [record.json()],
            'enums': list(reader.enums.values()), 'aliases': list(reader.aliases.values()),
            'scopes': [{'name': '::'.join(scope), 'module': header.module, 'headers': [header.include], 'methods': friends}] if friends else []}


def probe(config: dict, discovery: dict, install: Path, clang: str, flags_by_toolkit: dict, output: Path) -> list[dict]:
    fragments = []
    for position, row in enumerate(selected_recipes(config)):
        headers = [Header(**header) for header in discovery['headers'] if header['include'] == row['header']]
        if len(headers) != 1:
            raise ValueError('Concrete template header is absent or ambiguous: ' + row['header'])
        header = headers[0]
        if (header.sha256 != row['header_sha256'] or sha256(Path(header.path)) != header.sha256
                or sha256(install / 'include/opencascade' / header.include) != header.sha256):
            raise ValueError('Concrete template header changed: ' + row['header'])
        if row.get('semantics') == dynamic_numeric_storage.SEMANTICS:
            dynamic_numeric_storage.verify_source(row, header.path)
            dynamic_numeric_storage.verify_source(row, install/'include/opencascade'/header.include)
        directory = output / 'concrete-templates' / str(position)
        directory.mkdir(parents=True, exist_ok=False)
        source, ast, diagnostics = directory/'instantiate.cxx', directory/'ast.jsons', directory/'diagnostics.log'
        conversions = conversion_sources(row, config)
        member_mode = row['type'] in template_members.selected_types(config)
        prefix = f'#include <{header.include}>\n'+('extern ' if member_mode else '')+f'template class {row["type"]};\n'
        conversion_calls = [f'void OCCTConcreteConversion_{position}(const ::{source["type"]}& value) '
                            f'{{ ::{row["type"]} converted(value); }}' for position, source in enumerate(conversions)]
        source.write_text(prefix + ('\n'.join(conversion_calls) if not member_mode else '') + '\n', encoding='utf-8')
        command = [clang, *flags_by_toolkit[header.toolkit], '-fsyntax-only', '-fno-color-diagnostics',
                   '-Xclang', '-ast-dump=json', '-Xclang', '-ast-dump-filter=' + row['template'], str(source)]
        with ast.open('wb') as stdout, diagnostics.open('wb') as stderr:
            process = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
        receipt = directory/'command.json'
        write_json(receipt, {'command': command, 'exit_code': process.returncode, 'cwd': str(Path.cwd()),
                             'ast_sha256': sha256(ast), 'source_sha256': sha256(source), 'diagnostics_sha256': sha256(diagnostics)})
        if process.returncode or re.search(r'\bwarning:', diagnostics.read_text(encoding='utf-8', errors='replace')):
            raise RuntimeError('Concrete template instantiation failed or warned: ' + str(diagnostics))
        # Installed and original headers are identical; the compiler emits the
        # installed path for the primary declaration, while ownership stays at
        # the source declaration site recorded by discovery.
        installed = Header(str(install/'include/opencascade'/header.include), header.include, header.toolkit, header.package, header.module, header.sha256)
        member_definitions, member_manifest = [], None
        if member_mode:
            declarations = extract(ast.read_text(encoding='utf-8'), row, installed)
            member_definitions, member_manifest = template_members.probe(
                declarations['records'][0], header.include, clang, flags_by_toolkit[header.toolkit],
                directory/'member-bodies', ast, receipt)
            source, ast, diagnostics = directory/'instantiate-members.cxx', directory/'members-ast.jsons', directory/'members-diagnostics.log'
            source.write_text(prefix+'\n'.join([*member_definitions, *conversion_calls])+'\n', encoding='utf-8')
            command = [*command[:-1], str(source)]
            with ast.open('wb') as stdout, diagnostics.open('wb') as stderr:
                process = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
            receipt = directory/'members-command.json'
            write_json(receipt, {'command': command, 'exit_code': process.returncode, 'cwd': str(Path.cwd()),
                                 'ast_sha256': sha256(ast), 'source_sha256': sha256(source), 'diagnostics_sha256': sha256(diagnostics)})
            if process.returncode or re.search(r'\bwarning:', diagnostics.read_text(encoding='utf-8', errors='replace')):
                raise RuntimeError('Concrete selected-member instantiation failed or warned: '+str(diagnostics))
        fragment = extract(ast.read_text(encoding='utf-8'), row, installed, conversions)
        # Class instantiation leaves hidden friend bodies uninstantiated. For
        # reviewed binary value operators, force the actual ADL expression to
        # instantiate before using its definition as linkage evidence.
        friend_calls = []
        for scope in fragment['scopes']:
            for method in scope['methods']:
                if (row.get('semantics') == dynamic_numeric_storage.SEMANTICS
                        and method['name'] in ('operator*', 'operator<<')):
                    parameters = ', '.join(p['type']+' argument'+str(i) for i, p in enumerate(method['parameters']))
                    arguments = ', '.join('argument'+str(i) for i in range(len(method['parameters'])))
                    friend_calls.append(f'void OCCTConcreteFriendProbe_{len(friend_calls)}({parameters}) '
                                        f'{{ (void){method["name"]}({arguments}); }}')
                elif (method['name'] in ('operator+', 'operator-', 'operator*', 'operator/')
                        and method['result'] == row['type']
                        and [parameter['type'] for parameter in method['parameters']] == ['const ' + row['type'] + ' &'] * 2):
                    friend_calls.append(f'void OCCTConcreteFriendProbe_{len(friend_calls)}(const ::{row["type"]}& a, const ::{row["type"]}& b) '
                                        f'{{ (void){method["name"]}(a,b); }}')
        if friend_calls:
            source, ast, diagnostics = directory/'instantiate-friends.cxx', directory/'friends-ast.jsons', directory/'friends-diagnostics.log'
            source.write_text(prefix + '\n'.join([*member_definitions, *conversion_calls, *friend_calls]) + '\n', encoding='utf-8')
            command = [*command[:-1], str(source)]
            with ast.open('wb') as stdout, diagnostics.open('wb') as stderr:
                process = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
            receipt = directory/'friends-command.json'
            write_json(receipt, {'command': command, 'exit_code': process.returncode, 'cwd': str(Path.cwd()),
                                 'ast_sha256': sha256(ast), 'source_sha256': sha256(source), 'diagnostics_sha256': sha256(diagnostics)})
            if process.returncode or re.search(r'\bwarning:', diagnostics.read_text(encoding='utf-8', errors='replace')):
                raise RuntimeError('Concrete hidden friend instantiation failed or warned: ' + str(diagnostics))
            fragment = extract(ast.read_text(encoding='utf-8'), row, installed, conversions)
        fragment['header'] = asdict(header)
        fragment['records'][0]['concrete_template'] = {
            'template': row['template'], 'element': row['element'], 'header_sha256': header.sha256,
            'ast_path': str(ast.resolve()), 'ast_sha256': sha256(ast),
            'command_path': str(receipt.resolve()), 'command_sha256': sha256(receipt),
            'primary_header_path': installed.path}
        if row.get('semantics') == dynamic_numeric_storage.SEMANTICS:
            fragment['records'][0]['concrete_template']['storage_semantics'] = row['semantics']
        if member_mode:
            fragment['records'][0]['concrete_template'].update(
                instantiation_mode='members', member_body_manifest=str(member_manifest.resolve()),
                member_body_manifest_sha256=sha256(member_manifest))
        fragments.append(fragment)
    write_json(output/'concrete-templates.json', {'status': 'explicit_instances_indexed_not_swig_generated', 'fragments': fragments})
    return fragments


def method_identity(method: dict) -> dict:
    method_fields = ('name', 'kind', 'result', 'parameters', 'signature', 'access', 'static', 'const',
                     'abstract', 'deleted', 'variadic', 'explicit', 'template', 'friend_owner', 'native_symbol', 'definition_available', 'ref_qualifier', 'template_specialization')
    return {key: method.get(key) for key in method_fields}


def declaration_identity(record: dict) -> dict:
    """Immutable declarations, excluding later trait/linkage measurements."""
    return {key: record.get(key) for key in ('name', 'qualified_name', 'header', 'module', 'bases', 'template', 'nested', 'storage_bases')} | {
        'methods': [method_identity(method) for method in record['methods']],
        'storage_fields': [{key: field.get(key) for key in ('name', 'type')} for field in record['storage_fields']]}


def qualify(index: dict, discovery: dict, config: dict) -> list[dict]:
    from . import alias_instances
    recipes_by_name = {row['type']: row for row in selected_recipes(config)}
    automatic = [row for row in index['records']
                 if (row.get('concrete_template') or {}).get('storage_semantics') == alias_instances.SEMANTICS]
    if automatic and not config.get('auto_alias_template_instances'):
        raise ValueError('Alias template instances were indexed without auto_alias_template_instances')
    for record in automatic:
        alias_instances.qualify(record, discovery)
    automatic_ids = {id(row) for row in automatic}
    observed = {row['qualified_name']: row for row in index['records'] if row.get('concrete_template') and id(row) not in automatic_ids}
    if observed.keys() != recipes_by_name.keys() or len(observed) + len(automatic) != sum(bool(row.get('concrete_template')) for row in index['records']):
        raise ValueError('Concrete template API index differs from its explicit configuration')
    for name, record in observed.items():
        row, proof = recipes_by_name[name], record['concrete_template']
        headers = [Header(**header) for header in discovery['headers'] if header['include'] == row['header']]
        if len(headers) != 1 or not valid_subject(record):
            raise ValueError('Invalid concrete template identity: ' + name)
        header = headers[0]
        ast, command = Path(proof['ast_path']), Path(proof['command_path'])
        installed = Path(proof['primary_header_path'])
        if row.get('semantics') == dynamic_numeric_storage.SEMANTICS:
            if proof.get('storage_semantics') != row['semantics']:
                raise ValueError('Dynamic numeric storage proof category changed')
            dynamic_numeric_storage.verify_source(row, header.path)
            dynamic_numeric_storage.verify_source(row, installed)
        if (sha256(ast) != proof['ast_sha256'] or sha256(command) != proof['command_sha256']
                or read_json(command)['exit_code'] != 0 or read_json(command)['ast_sha256'] != sha256(ast)
                or header.sha256 != row['header_sha256'] or proof['header_sha256'] != header.sha256
                or sha256(Path(header.path)) != header.sha256 or sha256(installed) != header.sha256):
            raise ValueError('Concrete template API evidence changed: ' + name)
        fragment = extract(ast.read_text(encoding='utf-8'), row,
                           Header(str(installed), header.include, header.toolkit, header.package, header.module, header.sha256),
                           conversion_sources(row, config))
        actual = fragment['records'][0]
        member_mode = name in template_members.selected_types(config)
        if (proof.get('instantiation_mode', 'whole') == 'members') != member_mode:
            raise ValueError('Concrete member-body instantiation mode changed: '+name)
        if member_mode:
            template_members.qualify(actual,
                Header(str(installed), header.include, header.toolkit, header.package, header.module, header.sha256),
                proof, lambda raw: extract(raw, row,
                    Header(str(installed), header.include, header.toolkit, header.package, header.module, header.sha256)))
        if declaration_identity(actual) != declaration_identity(record) or not record.get('traits_measured'):
            raise ValueError('Concrete template declarations or traits are not qualified: ' + name)
        actual_friends = [method_identity(method) for scope in fragment['scopes'] for method in scope['methods']]
        indexed_friends = [method_identity(method) for scope in index.get('scopes', []) for method in scope['methods'] if method.get('friend_owner') == name]
        if sorted(actual_friends, key=lambda method: method['signature']) != sorted(indexed_friends, key=lambda method: method['signature']):
            raise ValueError('Concrete template hidden friend declarations were changed or omitted: ' + name)
    return [*[observed[name]['concrete_template'] | {'type': name} for name in sorted(observed)],
            *[row['concrete_template'] | {'type': row['qualified_name']} for row in sorted(automatic, key=lambda row: row['qualified_name'])]]

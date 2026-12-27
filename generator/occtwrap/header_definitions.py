"""Keep exact Clang declaration/redeclaration/template links to visible bodies.

Header visibility is generation eligibility, not an instantiated/linked wrapper
body. A definition in an OCCT .cxx file never becomes header-visible here.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import hashlib
import re

from .model import sha256
from .clang_index import canonical

KINDS = {'CXXMethodDecl', 'CXXConstructorDecl', 'CXXDestructorDecl', 'CXXConversionDecl', 'FunctionDecl'}
BODY_KINDS = {'CompoundStmt', 'CXXTryStmt'}


def resolve(nodes: dict, symbol: str) -> dict | None:
    """Prefer the actual declaration family before following an instantiation.

    Redeclarations are bidirectional; template-instantiation edges are directed
    toward the primary. Never visit another specialization through its primary.
    """
    roots = sorted(key for key, row in nodes.items() if row['node'].get('mangledName') == symbol)
    reverse = {}
    for key, row in nodes.items():
        if previous := row['node'].get('previousDecl'):
            reverse.setdefault(previous, []).append(key)

    seen = set()
    queue = [(key, []) for key in roots]
    while queue:
        component, paths = [], {}
        pending = list(queue)
        queue = []
        for key, path in pending:
            if key in seen or key not in nodes:
                continue
            seen.add(key)
            row = nodes[key]
            component.append(key)
            paths[key] = path
            linked = [('previousDecl', row['node'].get('previousDecl'))]
            linked += [('nextDecl', value) for value in reverse.get(key, [])]
            for relation, target in linked:
                if target and target in nodes and target not in seen:
                    other = nodes[target]['node']
                    if other['kind'] != row['node']['kind'] or other.get('name') != row['node'].get('name'):
                        raise ValueError('Header body redeclaration changed declaration kind/name')
                    left, right = row['node'].get('mangledName'), other.get('mangledName')
                    if left and right and left != right:
                        raise ValueError('Header body redeclaration changed actual mangled identity')
                    pending.append((target, [*path, {'relation': relation, 'from': key, 'to': target}]))
        visible = [key for key in component if nodes[key].get('visible_body')]
        if visible:
            selected = sorted(visible, key=lambda key: (len(paths[key]), key))[0]
            return {'root_symbol': symbol, 'body_node_id': selected, 'path': paths[selected],
                    'body': deepcopy(nodes[selected])}
        if any(nodes[key].get('has_body') for key in component):
            return None  # An actual non-header definition suppresses a primary fallback.
        for key in component:
            target = nodes[key]['node'].get('TemplateInstantiationPattern')
            if target and target in nodes and target not in seen:
                if nodes[target]['node']['kind'] != nodes[key]['node']['kind']:
                    raise ValueError('Header body instantiation changed declaration kind')
                queue.append((target, [*paths[key], {'relation': 'TemplateInstantiationPattern', 'from': key, 'to': target}]))
    return None


def observe(tree: dict, reader, wanted: set[str], headers: dict) -> dict:
    nodes, stack, source_bytes = {}, [tree], {}
    while stack:
        node = stack.pop()
        if node.get('kind') in KINDS and node.get('id'):
            body = any(child.get('kind') in BODY_KINDS for child in node.get('inner', []))
            path = reader.source_file(node, None)
            begin = reader.spelling_location(node.get('range', {}).get('begin', {}))
            end = reader.spelling_location(node.get('range', {}).get('end', {}))
            visible = False
            source = None
            if body and path and begin and end and begin['file'] == end['file']:
                physical = Path(begin['file'])
                header = headers.get(physical.name)
                if header and physical.suffix in ('.hxx', '.lxx', '.pxx', '.h'):
                    if str(physical) not in source_bytes:
                        source_bytes[str(physical)] = physical.read_bytes()
                        if header['sha256'] != hashlib.sha256(source_bytes[str(physical)]).hexdigest().upper():
                            raise ValueError('Header method body is outside the frozen declaration inputs')
                    data = source_bytes[str(physical)]
                    start, stop = begin['offset'], end['offset'] + end.get('tokLen', 0)
                    if not 0 <= start < stop <= len(data):
                        raise ValueError('Header body range is outside its actual source')
                    source = {'path': str(physical), 'sha256': header['sha256'], 'begin': start, 'end': stop,
                              'body_sha256': hashlib.sha256(data[start:stop]).hexdigest().upper()}
                    visible = True
            nodes[node['id']] = {'node': node, 'has_body': body, 'visible_body': visible, 'source': source}
        stack.extend(node.get('inner', []))
    result, required = {}, set()
    for symbol in sorted(wanted):
        proof = resolve(nodes, symbol)
        if proof:
            result[symbol] = proof
            required.add(proof['body_node_id'])
            for edge in proof['path']:
                required.update((edge['from'], edge['to']))
            required.update(key for key, row in nodes.items() if row['node'].get('mangledName') == symbol)
    return {'definitions': result, 'nodes': {key: nodes[key] for key in sorted(required)}}


def literal_origin(proof: dict, method: dict) -> dict | None:
    """The same single ASCII literal contract, applied to a linked primary body."""
    if ''.join(method['result'].split()) not in ('constchar*', 'charconst*'):
        return None
    row = proof['body']
    node = row['node']
    bodies = [child for child in node.get('inner', []) if child.get('kind') == 'CompoundStmt']
    if len(bodies) != 1 or not bodies[0].get('inner'):
        return None
    statements = bodies[0]['inner']
    for statement in statements[:-1]:
        if statement.get('kind') == 'NullStmt' and not statement.get('inner'):
            continue
        declarations = statement.get('inner', [])
        if statement.get('kind') != 'DeclStmt' or not declarations or any(value.get('kind') != 'StaticAssertDecl' for value in declarations):
            return None
    statement = statements[-1]
    if statement.get('kind') != 'ReturnStmt' or len(statement.get('inner', [])) != 1:
        return None
    expression = statement['inner'][0]
    while expression.get('kind') in ('ImplicitCastExpr', 'ParenExpr', 'ConstantExpr'):
        if len(expression.get('inner', [])) != 1:
            return None
        expression = expression['inner'][0]
    value = expression.get('value', '')
    if (expression.get('kind') != 'StringLiteral'
            or not re.fullmatch(r'(?:const\s+)?char\s*\[\d+\]', expression.get('type', {}).get('qualType', ''))
            or not re.fullmatch(r'"[\x20-\x21\x23-\x5B\x5D-\x7E]*"', value)):
        return None
    source = row['source']
    result = {'header': source['path'], 'header_sha256': source['sha256'], 'begin': source['begin'], 'end': source['end'],
              'body_sha256': source['body_sha256'], 'literal_ascii': value[1:-1],
              'proof': 'single_unconditional_ASCII_StringLiteral_return',
              'function_type': canonical(node['type']['qualType'])}
    if method['kind'] == 'CXXMethodDecl' and not method.get('static'):
        keys = ('signature', 'native_symbol', 'kind', 'static', 'const', 'virtual_method', 'parameters', 'ref_qualifier', 'access')
        result.update(instance_literal=True, declaration={key: method.get(key) for key in keys})
    return result


def apply(bundle: dict, projection: dict, discovery: dict) -> dict:
    headers = {row['include']: row for row in discovery['headers']}
    verified, updates, identities, source_bytes = set(), [], {}, {}
    for batch in bundle['batches']:
        raw = Path(batch['original_AST']['path'])
        if sha256(raw) != batch['original_AST']['sha256']:
            raise ValueError('Original header-definition AST changed')
        for symbol, proof in batch['definitions'].items():
            rebuilt = resolve(batch['nodes'], symbol)
            if rebuilt != proof:
                raise ValueError('Header-definition declaration/pattern path changed')
            source = proof['body']['source']
            path = Path(source['path'])
            identity = (source['sha256'], source['begin'], source['end'], source['body_sha256'])
            if symbol in identities and identities[symbol] != identity:
                raise ValueError('Header definition differs between original compiler contexts')
            identities[symbol] = identity
            if (path.suffix not in ('.hxx', '.lxx', '.pxx', '.h') or not proof['body'].get('has_body')
                    or not any(child.get('kind') in BODY_KINDS for child in proof['body']['node'].get('inner', []))):
                raise ValueError('Header definition has no actual visible compiler body')
            if str(path) not in verified:
                if headers[path.name]['sha256'] != source['sha256'] or sha256(path) != source['sha256']:
                    raise ValueError('Header-definition source changed')
                verified.add(str(path))
                source_bytes[str(path)] = path.read_bytes()
            data = source_bytes[str(path)]
            if (not 0 <= source['begin'] < source['end'] <= len(data)
                    or hashlib.sha256(data[source['begin']:source['end']]).hexdigest().upper() != source['body_sha256']):
                raise ValueError('Actual header-definition byte range changed')
            for receiver, record in projection.items():
                for method in record['methods']:
                    if method.get('native_symbol') != symbol:
                        continue
                    if not method.get('definition_available'):
                        updates.append({'receiver': receiver, 'signature': method['signature'], 'native_symbol': symbol,
                                        'source': source, 'path': proof['path']})
                    method['definition_available'] = True
                    if origin := literal_origin(proof, method):
                        method['immutable_cstring_origin'] = origin
    return {'scope': 'header_definition_eligibility_not_instantiated_or_linked', 'updates': updates}

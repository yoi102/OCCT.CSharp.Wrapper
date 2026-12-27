"""Qualify C-string snapshots from actual owning string fields and AST returns.

Raw pointer fields, temporary strings, offset pointers and unproven forwarding
calls remain pending. The adapter executes the original call exactly once.
"""
from pathlib import Path
from dataclasses import asdict
import hashlib

from .model import read_json, sha256
from .policy import bare
from .collection_iterators import declaration

OWNED = {'TCollection_AsciiString', 'opencascade::handle<TCollection_HAsciiString>'}


def candidates(index):
    result = {}
    for row in index['records']:
        if row.get('template') or row.get('concrete_template') or row.get('persistent_template'):
            continue
        fields = {field['name']: field.get('canonical_type') for field in row['storage_fields']}
        if not any(value in OWNED for value in fields.values()) and row['qualified_name'] != 'TCollection_AsciiString':
            continue
        methods = {method['native_symbol']: method for method in row['methods']
                   if method.get('native_symbol') and method.get('access') == 'public'
                   and not method.get('template') and not method.get('deleted')
                   and not method.get('immutable_cstring_origin') and not method.get('static')
                   and method.get('linkage') in ('visible_definition', 'installed_native_export', 'virtual_dispatch')
                   and ''.join(method['result'].split()) in ('constchar*', 'charconst*')}
        if methods:
            result[row['qualified_name']] = {'record': row, 'fields': fields, 'methods': methods}
    return result


def unwrap(node):
    while node.get('kind') in ('ParenExpr', 'ImplicitCastExpr', 'ExprWithCleanups', 'ConstantExpr'):
        if node.get('castKind') == 'NullToPointer':
            break
        if len(node.get('inner', [])) != 1:
            break
        node = node['inner'][0]
    return node


def storage_field(node, record):
    node = unwrap(node)
    if node.get('kind') == 'CXXOperatorCallExpr':
        children = node.get('inner', [])
        callee = unwrap(children[0]) if children else {}
        if len(children) != 2 or callee.get('referencedDecl', {}).get('name') != 'operator->':
            raise ValueError('Return receiver is not an owning Handle dereference')
        node = unwrap(children[1])
    children = node.get('inner', [])
    if (node.get('kind') != 'MemberExpr' or len(children) != 1 or children[0].get('kind') != 'CXXThisExpr'
            or bare(children[0].get('type', {}).get('qualType', '').replace('*', '').strip()) != record['qualified_name']):
        raise ValueError('Return storage is not a direct field of the original receiver')
    fields = {field['name']: field.get('canonical_type') for field in record['storage_fields']}
    name = node.get('name')
    actual = bare(node.get('type', {}).get('desugaredQualType', node.get('type', {}).get('qualType', '')))
    if fields.get(name) != actual or actual not in OWNED:
        raise ValueError('Return field has no actual owning AsciiString/Handle identity')
    return name


def returns(node, record):
    node = unwrap(node)
    kind, children = node.get('kind'), node.get('inner', [])
    if kind == 'ConditionalOperator' and len(children) == 3:
        # Preserve the original condition and both branches; no evaluation here.
        return [*returns(children[1], record), *returns(children[2], record)]
    if kind in ('CXXNullPtrLiteralExpr', 'GNUNullExpr'):
        return [{'kind': 'null'}]
    if kind == 'ImplicitCastExpr' and node.get('castKind') == 'NullToPointer' and len(children) == 1:
        value = unwrap(children[0])
        if value.get('kind') in ('CXXNullPtrLiteralExpr', 'GNUNullExpr') or value.get('kind') == 'IntegerLiteral' and value.get('value') == '0':
            return [{'kind': 'null'}]
    if kind == 'StringLiteral' and 'char[' in ''.join(node.get('type', {}).get('qualType', '').split()):
        return [{'kind': 'language_terminated_literal'}]
    if kind == 'CXXMemberCallExpr' and len(children) == 1:
        callee = children[0]
        target = callee.get('inner', [])
        if callee.get('kind') == 'MemberExpr' and callee.get('name') == 'ToCString' and len(target) == 1:
            return [{'kind': 'owned_string_field', 'field': storage_field(target[0], record)}]
    # The root's exact owned-storage contract separately proves its char buffer.
    if (record['qualified_name'] == 'TCollection_AsciiString' and kind == 'MemberExpr'
            and node.get('name') == 'myString' and len(children) == 1 and children[0].get('kind') == 'CXXThisExpr'
            and {field['name']: field.get('canonical_type') for field in record['storage_fields']}.get('myString') == 'char *'):
        return [{'kind': 'qualified_owned_ascii_storage_root'}]
    raise ValueError('Return expression has no owned terminated-string source proof')


def classify(node, record):
    bodies = [child for child in node.get('inner', []) if child.get('kind') == 'CompoundStmt']
    if len(bodies) != 1:
        raise ValueError('No actual method body in the observed AST')
    pending, sources = [bodies[0]], []
    while pending:
        current = pending.pop()
        if current.get('kind') in ('LambdaExpr', 'CXXRecordDecl', 'ClassTemplateDecl'):
            continue  # Their return statements do not return from this method.
        if current.get('kind') == 'ReturnStmt':
            if len(current.get('inner', [])) != 1:
                raise ValueError('Unknown C-string return statement')
            sources += returns(current['inner'][0], record)
        else:
            pending.extend(current.get('inner', []))
    if not sources:
        raise ValueError('No observed C-string return statements')
    return {'sources': sources, 'nullable': any(row['kind'] == 'null' for row in sources),
            'fields': sorted({row['field'] for row in sources if 'field' in row}),
            'return_policy': 'original_call_once_then_independent_nullable_UTF8_snapshot'}


def observation(node, reader, record, method, discovery, *, classifier=None):
    actual = asdict(reader.method(node, method.get('access', 'public'), record['qualified_name']))
    if any(actual.get(key) != method.get(key) for key in ('signature', 'native_symbol', 'kind', 'static', 'const', 'ref_qualifier')):
        raise ValueError('Observed C-string definition changed its original native declaration')
    begin, end = (reader.spelling_location(node['range'][key]) for key in ('begin', 'end'))
    if not begin or not end or begin['file'] != end['file']:
        raise ValueError('Observed C-string body has no single physical source range')
    path = Path(begin['file'])
    if path.name not in (Path(record['header']).with_suffix(suffix).name for suffix in ('.hxx', '.lxx', '.cxx')):
        raise ValueError('C-string body belongs to an unreviewed source unit')
    data = path.read_bytes()
    start, stop = begin['offset'], end['offset'] + end.get('tokLen', 0)
    if not 0 <= start < stop <= len(data):
        raise ValueError('C-string body range lies outside actual source')
    return {'owner': record['qualified_name'], 'declaration': declaration(method), 'node': node,
            **({'static_redeclarations':reader.static_redeclarations(node)} if actual['static'] and node.get('storageClass')!='static' else {}),
            'source': {'path': str(path), 'sha256': sha256(path), 'begin': start, 'end': stop,
                       'body_sha256': hashlib.sha256(data[start:stop]).hexdigest().upper()},
            'classification': (classifier or classify)(node, record)}


def qualify(index, discovery, config, *, candidate_factory=None, classifier=None,
            bundle_key='owned_cstring_returns', require_storage=True):
    if not config.get(bundle_key):
        return {}
    wanted = (candidate_factory or candidates)(index)
    if not wanted:
        return {}
    bundle = index.get(bundle_key)
    if not bundle or bundle.get('status') != 'source_AST_return_category_observed_not_compiled_or_runtime_tested':
        raise ValueError('Owning C-string return category requires actual source AST observations')
    if bundle['toolchain_fingerprint'] != config['production_toolchain']['fingerprint']:
        raise ValueError('Owning C-string AST toolchain changed')
    actual_inventory = {name: {symbol: declaration(method) for symbol, method in row['methods'].items()} for name, row in wanted.items()}
    if actual_inventory != bundle['candidate_declarations']:
        raise ValueError('Complete owning C-string candidate declaration inventory changed')
    from .owned_storage import qualify as qualify_storage
    storage = {row['type']: row for row in qualify_storage(index, discovery, config)} if require_storage else {}
    if require_storage and 'TCollection_AsciiString' not in storage:
        raise ValueError('C-string snapshots require the qualified independent AsciiString storage contract')
    result, verified_compilers = {}, set()
    for batch in bundle['batches']:
        for key in ('command', 'ast', 'diagnostics'):
            proof = batch[key]
            if sha256(Path(proof['path'])) != proof['sha256']:
                raise ValueError('Original C-string source observation changed: ' + key)
        receipt = read_json(Path(batch['command']['path']))
        if receipt.get('exit_code') != 0:
            raise ValueError('C-string source AST has failed or unreviewed diagnostics')
        if receipt.get('diagnostic_bytes',0) or Path(batch['diagnostics']['path']).stat().st_size:
            from .semantic_diagnostics import review, verify_replay
            reviewed=review(Path(__file__).resolve().parents[2],config,batch.get('subject'),receipt['command'],Path(batch['diagnostics']['path']))
            verify_replay(reviewed,batch.get('reviewed_diagnostics',[]))
        command = receipt['command']
        compiler = Path(command[0])
        if str(compiler) not in verified_compilers:
            if sha256(compiler) != config['production_toolchain']['identity']['tools']['clang']['sha256']:
                raise ValueError('C-string AST compiler differs from the actual frozen toolchain')
            verified_compilers.add(str(compiler))
        if batch.get('subject'):
            subject = wanted[batch['subject']]
            header = next(row for row in discovery['headers'] if row['include'] == subject['record']['header'])
            source = Path(header['path']).with_suffix('.cxx')
            expected = [command[0], *index['toolkit_flags'][header['toolkit']], '-fsyntax-only', '-fno-color-diagnostics',
                        '-Xclang', '-ast-dump=json', '-Xclang', '-ast-dump-filter=' + batch['subject'], str(source)]
            if command != expected or receipt['source_sha256'] != sha256(source):
                raise ValueError('C-string definition compiler profile/source changed')
        else:
            original = receipt.get('original_command', {})
            if not original or sha256(Path(original['path'])) != original['sha256']:
                raise ValueError('Original successful C-string header command changed')
            old = read_json(Path(original['path']))
            if any(receipt.get(key) != value for key, value in old.items() if key != 'execution'):
                raise ValueError('Replayed C-string header context differs from its original receipt')
            profiles = {row['toolkit'] for row in discovery['headers'] if row['include'] in {value['include'] for value in old['headers']}}
            if not any(command == [command[0], *index['toolkit_flags'][toolkit], '-fsyntax-only', '-fno-color-diagnostics',
                                   '-Xclang', '-ast-dump=json', command[-1]] for toolkit in profiles):
                raise ValueError('Original C-string header compiler profile differs from the actual index')
        for proof in batch['observations']:
            owner, expected = proof['owner'], proof['declaration']
            subject = wanted[owner]
            method = subject['methods'][expected['native_symbol']]
            if declaration(method) != expected or (classifier or classify)(proof['node'], subject['record']) != proof['classification']:
                raise ValueError('Owning C-string source declaration/return proof changed')
            if proof['node'].get('mangledName') != method['native_symbol']:
                raise ValueError('Owning C-string body has a different actual native symbol')
            from .clang_index import AstReader
            reader=AstReader({})
            context=proof.get('static_redeclarations',[])
            if context:
                if context[0].get('id')!=proof['node'].get('id'):
                    raise ValueError('C-string static redeclaration chain has a different definition')
                reader.declarations_by_id={row['id']:row for row in context}
                if reader.static_redeclarations(proof['node'])!=context:
                    raise ValueError('C-string static redeclaration chain changed')
            actual = asdict(reader.method(proof['node'], method.get('access', 'public'), owner))
            if any(actual.get(key) != method.get(key) for key in ('signature', 'native_symbol', 'kind', 'static', 'const', 'ref_qualifier')):
                raise ValueError('Stored C-string AST node changed its native method declaration')
            source = proof['source']
            source_path = Path(source['path'])
            header = next(row for row in discovery['headers'] if row['include'] == subject['record']['header'])
            pristine = Path(header['path']).with_name(source_path.name)
            from .source import cmake_list
            if (source_path.name not in (Path(subject['record']['header']).with_suffix(suffix).name for suffix in ('.hxx', '.lxx', '.cxx'))
                    or source_path.name not in cmake_list(pristine.parent/'FILES.cmake', 'OCCT_'+header['package']+'_FILES')
                    or sha256(Path(header['path'])) != header['sha256'] or sha256(pristine) != source['sha256']):
                raise ValueError('Owning C-string definition is outside its frozen original package')
            data = source_path.read_bytes()
            if (hashlib.sha256(data).hexdigest().upper() != source['sha256']
                    or not 0 <= source['begin'] < source['end'] <= len(data)
                    or hashlib.sha256(data[source['begin']:source['end']]).hexdigest().upper() != source['body_sha256']):
                raise ValueError('Owning C-string actual definition bytes changed')
            contract = {'native_symbol': method['native_symbol'], 'source': source, **proof['classification']}
            if method['signature'] in result and result[method['signature']] != contract:
                raise ValueError('C-string source contexts disagree')
            result[method['signature']] = contract
    return result

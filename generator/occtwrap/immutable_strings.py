"""Copy AST-proven static ASCII C-string literals using the existing UTF-8 ABI."""
from pathlib import Path
import hashlib
from .model import sha256


def qualify(index, discovery, config):
    if not config.get('immutable_cstring_returns'):
        return {}
    headers = {row['include']: row for row in discovery['headers']}
    methods = [m for r in index['records'] for m in r['methods']]
    methods += [m for scope in index.get('scopes', []) for m in scope['methods']]
    result, source_bytes = {}, {}
    for method in methods:
        origin = method.get('immutable_cstring_origin')
        if not origin or method.get('template'):
            continue
        instance = method.get('kind') == 'CXXMethodDecl' and not method.get('static')
        if instance:
            if not config.get('instance_literal_cstring_returns'):
                raise ValueError('Instance C-string literal needs its separate enabled contract')
            if (origin.get('instance_literal') is not True or set(origin.get('declaration', {})) != {
                    'signature', 'native_symbol', 'kind', 'static', 'const', 'virtual_method', 'parameters', 'ref_qualifier', 'access'}
                    or any(method.get(key) != value for key, value in origin['declaration'].items())):
                raise ValueError('Instance C-string literal native identity changed')
        path = Path(origin['header'])
        source = headers.get(path.name)
        if source is None:
            # The literal is spelled in a third-party macro (e.g. VTK's vtkTypeMacro
            # in vtkSetGet.h), not in a frozen OCCT header: no contract, the method
            # stays unsupported/pending rather than failing the whole generation.
            continue
        if (source['sha256'] != origin.get('header_sha256')
                or sha256(Path(source['path'])) != origin.get('header_sha256')):
            raise ValueError('Immutable C-string source is not a frozen discovered header')
        if str(path) not in source_bytes:
            source_bytes[str(path)] = path.read_bytes()
        data = source_bytes[str(path)]
        start, stop = origin.get('begin'), origin.get('end')
        literal = origin.get('literal_ascii')
        if (method.get('kind') not in ('CXXMethodDecl', 'FunctionDecl') or method.get('template')
                or not method.get('definition_available') or not method.get('native_symbol')
                or method.get('virtual_method') and not instance or method.get('deleted')
                or ''.join(method['result'].split()) not in ('constchar*', 'charconst*')
                or origin.get('proof') != 'single_unconditional_ASCII_StringLiteral_return'
                or type(start) is not int or type(stop) is not int or not 0 <= start < stop <= len(data)
                or hashlib.sha256(data).hexdigest().upper() != origin['header_sha256']
                or hashlib.sha256(data[start:stop]).hexdigest().upper() != origin.get('body_sha256')
                or not isinstance(literal, str) or any(ord(c) < 32 or ord(c) > 126 or c in '\\"' for c in literal)):
            raise ValueError('Immutable C-string literal declaration/body changed: ' + method['signature'])
        result[method['signature']] = {**origin, 'native_symbol': method['native_symbol'],
                                        'return_policy': 'independent_UTF8_string_copy_of_original_call'}
    return result

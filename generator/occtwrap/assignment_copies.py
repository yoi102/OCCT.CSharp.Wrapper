"""Copy reviewed OCCT result values by default construction plus copy assignment.

IntRes2d_Intersection declares a copy constructor that resets its result state
(``done = reverse = false``) while its copy assignment is defaulted and keeps
it. Every derived algorithm inherits that pair implicitly. A borrowed result
such as ``Geom2dAPI_InterCurveCurve::Intersector()`` copied through the copy
constructor is therefore never IsDone(), even though the native original is.
For the reviewed family only, a returned value is published as an independent
heap object built by ``new T()`` and ``*copy = original``; the managed copy
constructor keeps the original native copy-constructor semantics.
"""
from pathlib import Path

from .model import read_json, sha256
from .source import cmake_list

POLICY = 'default_construct_then_original_copy_assignment'
TRAITS = ('traits_measured', 'default_constructible', 'copy_assignable', 'copyable',
          'public_destructor', 'heap_deletable', 'nothrow_destructible')


def manifest_path():
    return Path(__file__).resolve().parents[1] / 'config/assignment-copy-returns.json'


def _copy_operations(record):
    """Own user-declared copy/move constructors and assignments of a record."""
    name, qualified = record['name'], record['qualified_name']
    own = set()
    for method in record['methods']:
        parameters = [parameter['type'] for parameter in method['parameters']]
        same = len(parameters) == 1 and parameters[0].replace('const ', '').rstrip(' &') in (name, qualified)
        if method['kind'] == 'CXXConstructorDecl' and same:
            own.add(method['signature'])
        elif method['name'] == 'operator=':
            own.add(method['signature'])
    return own


def qualify(index, discovery, config, manifest=None):
    if not config.get('assignment_copy_returns'):
        return {}
    manifest = manifest or read_json(manifest_path())
    records = {row['qualified_name']: row for row in index['records']}
    headers = {row['include']: row for row in discovery['headers']}
    result = {}
    for family in manifest['families']:
        base = records.get(family['base'])
        if base is None:
            if config.get('production_toolchain'):
                raise ValueError('Reviewed assignment-copy base is missing: ' + family['base'])
            continue
        if base['module'] != family['module'] or base['header'] != family['header'] or base['bases']:
            raise ValueError('Assignment-copy base identity changed: ' + family['base'])
        fields = {row['name']: row['type'] for row in base['storage_fields']}
        if fields != family['storage_fields'] or not base.get('storage_complete', True):
            raise ValueError('Assignment-copy base storage changed: ' + family['base'])
        operations = {method['signature']: method for method in base['methods']}
        for key in ('copy_constructor', 'copy_assignment'):
            method = operations.get(family[key])
            if method is None or method['deleted'] or method['access'] != family['access']:
                raise ValueError('Assignment-copy base ' + key + ' changed: ' + family['base'])
        if _copy_operations(base) != {family['copy_constructor'], family['copy_assignment']}:
            raise ValueError('Assignment-copy base copy operations changed: ' + family['base'])
        for source in family['sources']:
            header = headers.get(source['header'])
            if not header or Path(source['file']).name != source['file']:
                raise ValueError('Assignment-copy source identity missing: ' + source['file'])
            path = Path(header['path']).with_name(source['file'])
            if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                    or sha256(path) != source['sha256']):
                raise ValueError('Assignment-copy original source changed: ' + source['file'])
        derived = {}
        for name, record in records.items():
            chain, current = [], record
            while current['bases'] and current['qualified_name'] != family['base']:
                if len(current['bases']) != 1 or current['bases'][0] not in records:
                    chain = None
                    break
                chain.append(current)
                current = records[current['bases'][0]]
            if chain and current['qualified_name'] == family['base']:
                derived[name] = chain
            elif chain is None and family['base'] in str(record['bases']):
                raise ValueError('Assignment-copy family member has an unreviewed base layout: ' + name)
        if set(derived) != set(family['derived']):
            raise ValueError('Complete reviewed assignment-copy family required: ' + family['base'] + ' '
                             + str(sorted(set(derived) ^ set(family['derived']))))
        for name, chain in sorted(derived.items()):
            record = records[name]
            if record['abstract'] or record['template'] or not all(record.get(key) is True for key in TRAITS):
                raise ValueError('Assignment-copy result requires measured default construction and copy assignment: ' + name)
            for member in chain:
                if _copy_operations(member):
                    raise ValueError('Assignment-copy family member declares its own copy operation: ' + member['qualified_name'])
            result[name] = {'type': name, 'module': record['module'], 'family': family['base'],
                            'policy': POLICY, 'sources': family['sources'], 'reason': family['reason']}
    return result


def native_result(type_name):
    return 'OCCTBinding::AssignedCopy<' + type_name + '>'


def return_statement(type_name, call):
    return 'return ' + native_result(type_name) + '::From(' + call + ');'


def typemaps(type_name, policy, tracked):
    # Mirrors the value out typemap of the same record: retained-owner values
    # are tracked with the module owner policy, others are view roots only.
    if tracked:
        return f'OCCT_TRACKED_ASSIGNED_COPY_RETURN({type_name}, {policy})'
    return f'OCCT_ASSIGNED_COPY_RETURN({type_name})'

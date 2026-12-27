"""Source-qualified noncopyable owning shape/mesh iterator families.

The complete native layout, callable inventory and dependency sources are bound.
Only receivers from the reviewed family are admitted; borrowed iterator classes
and independently copied base values are not inferred from similar fields.
"""
from pathlib import Path
from .model import read_json,sha256
from .collection_iterators import declaration
from .source import cmake_list

OWNERS = {'RWMesh_ShapeIterator': ['myStyles', 'myDefStyle', 'myStyle'],
          'RWMesh_FaceIterator': ['myPolyTriang'], 'RWMesh_EdgeIterator': ['myPolygon3D'],
          'RWMesh_VertexIterator': []}
CHECKS = {'RWMesh_ShapeIterator': {'NodeTransformed': 'node'},
          'RWMesh_FaceIterator': {'NbTriangles': 'current', 'ElemUpper': 'current', 'NodeUpper': 'current',
              'TriangleOriented': 'triangle', 'triangle': 'triangle', 'node': 'node',
              'NodeTexCoord': 'texcoord', 'normal': 'normal', 'NormalTransformed': 'normal'},
          'RWMesh_EdgeIterator': {'ElemUpper': 'current', 'NodeUpper': 'current', 'node': 'node'},
          'RWMesh_VertexIterator': {}}


def qualify(index,discovery,config):
    if not config.get('mesh_iterator_values'):return []
    manifest=config.get('mesh_iterator_manifest')
    if manifest is None:manifest=read_json(Path(__file__).resolve().parents[1]/'config/mesh-iterators.json')
    records={r['qualified_name']:r for r in index['records']};headers={h['include']:h for h in discovery['headers']}
    recipes=manifest[config['rid']]
    if len({r['type'] for r in recipes})!=len(recipes) or any(r['type'] not in OWNERS for r in recipes):
        raise ValueError('Mesh iterator source category inventory is invalid')
    if not any(r['type'] in records for r in recipes):return []
    if any(r['type'] not in records for r in recipes):raise ValueError('Mesh iterator family inventory is incomplete')
    for source in manifest['dependencies']:
        header=headers.get(source['header'])
        if not header:raise ValueError('Mesh iterator dependency header absent')
        path=Path(header['path']).with_name(source['file'])
        if (Path(source['file']).name!=source['file'] or source['file'] not in cmake_list(path.parent/'FILES.cmake','OCCT_'+header['package']+'_FILES')
                or path.is_symlink() or sha256(path)!=source['sha256']):
            raise ValueError('Mesh iterator dependency source changed: '+source['file'])
    result=[]
    for recipe in recipes:
        native=recipe['type'];record=records[native];header=headers.get(recipe['header'])
        if (not header or record['header']!=recipe['header'] or record['module']!=recipe['module']
                or header['sha256']!=recipe['header_sha256'] or sha256(Path(header['path']))!=recipe['header_sha256']):
            raise ValueError('Mesh iterator declaration owner/header changed: '+native)
        for source in recipe['sources']:
            path=Path(header['path']).with_name(source['file'])
            if (Path(source['file']).name!=source['file'] or source['file'] not in cmake_list(path.parent/'FILES.cmake','OCCT_'+header['package']+'_FILES')
                    or path.is_symlink() or sha256(path)!=source['sha256']):
                raise ValueError('Mesh iterator original source changed: '+source['file'])
        fields=record.get('storage_fields',[])
        if (not record.get('storage_complete') or record.get('bases')!=recipe['bases']
                or record.get('storage_bases')!=recipe['bases'] or record.get('transient') or record.get('template')
                or record.get('nested') or record.get('abstract')!=recipe['abstract']
                or {k:record.get(k) for k in recipe['traits']}!=recipe['traits']
                or len(fields)!=len(recipe['fields'])
                or {f['name']:f.get('canonical_type') for f in fields}!=recipe['fields']
                or any(f.get('static') or f.get('bitfield') or '*' in (f.get('canonical_type') or '')
                       or '&' in (f.get('canonical_type') or '') for f in fields)):
            raise ValueError('Mesh iterator complete owning storage/traits changed: '+native)
        if sorted((declaration(m) for m in record['methods']),key=lambda m:m['signature'])!=recipe['declarations']:
            raise ValueError('Mesh iterator complete original callable inventory changed: '+native)
        methods={m['signature']:m for m in record['methods']}
        expected={m['signature']:CHECKS[native][m['name']] for m in record['methods'] if m['name'] in CHECKS[native]}
        if (len(expected)!=len(CHECKS[native]) or len(recipe['guards'])!=len(expected)
                or {g['signature']:g['check'] for g in recipe['guards']}!=expected
                or recipe['owner_fields']!=OWNERS[native]):
            raise ValueError('Mesh iterator state/owner rule inventory is incomplete')
        for guard in recipe['guards']:
            method=methods.get(guard['signature'])
            if (not method or method.get('native_symbol')!=guard['native_symbol'] or method.get('access')!='public'
                    or method.get('static') or method.get('deleted') or method.get('template')
                    or guard['role']!='owning_mesh_checks' or guard['check'] not in ('current','node','triangle','texcoord','normal')):
                raise ValueError('Mesh iterator guarded original member changed')
            if guard['check']!='current' and (len(method['parameters'])!=1 or method['parameters'][0]['type']!='const int' and method['parameters'][0]['type']!='int'):
                raise ValueError('Mesh iterator indexed guard requires the actual integer parameter')
        if any(f not in recipe['fields'] for f in recipe['owner_fields']):raise ValueError('Mesh iterator owner field is absent')
        result.append({**recipe,'category':'owning_mesh_iterator','verification':'source_storage_and_callables_only_not_compiled_or_runtime_tested'})
    return result


def guards(binding,record,parameters,receiver='$self'):
    from .owned_iterators import accessor
    check=binding.iterator_guard['check'];value='(*'+receiver+')'
    result=[f'if (!{receiver}->More()) throw OCCTBinding::GuardNoSuchObject("No current mesh item");']
    if check=='current':return ' '.join(result)
    argument=parameters[0].name
    if check=='triangle':
        result.append(f'if ({argument} < {receiver}->ElemLower() || {argument} > {receiver}->ElemUpper()) throw OCCTBinding::GuardOutOfRange("Mesh triangle index");')
    else:
        range_check=f'if ({argument} < {receiver}->NodeLower() || {argument} > {receiver}->NodeUpper()) throw OCCTBinding::GuardOutOfRange("Mesh node index");'
        if check=='texcoord':result.append(f'if ({receiver}->HasTexCoords()) {{ {range_check} }}')
        elif check=='normal':
            triang=accessor(record.qualified_name,'myPolyTriang',value)
            adaptor=accessor(record.qualified_name,'myFaceAdaptor',value)
            result.append(f'if ({triang}->HasNormals() || ({receiver}->HasNormals() && {triang}->HasUVNodes())) {{ {range_check} '
                f'if (!{triang}->HasNormals() && {adaptor}.Face().IsNull()) throw OCCTBinding::GuardNoSuchObject("Normal surface was not initialized"); }}')
        else:result.append(range_check)
    return ' '.join(result)

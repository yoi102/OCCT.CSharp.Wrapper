"""Source-qualified read-only snapshots of native feature-form protected state."""
from pathlib import Path

from .collection_iterators import declaration
from .model import read_json, sha256, platform_config
from .source import cmake_list


FAMILY = ('BRepFeat_Form', 'BRepFeat_MakePrism', 'BRepFeat_MakeDPrism', 'BRepFeat_MakeRevol', 'BRepFeat_MakePipe')
FIELDS = {'myFShape': 'TopoDS_Shape', 'myLShape': 'TopoDS_Shape',
          'myMap': 'NCollection_DataMap<TopoDS_Shape, NCollection_List<TopoDS_Shape>, TopTools_ShapeMapHasher>',
          'myNewEdges': 'NCollection_List<TopoDS_Shape>', 'myTgtEdges': 'NCollection_List<TopoDS_Shape>'}


def snapshot(record):
    return {'bases': record['bases'], 'storage_bases': record['storage_bases'],
            'storage_complete': record['storage_complete'], 'abstract': record['abstract'],
            'fields': {row['name']: row['canonical_type'] for row in record['storage_fields']},
            'methods': sorted(({**declaration(row), 'virtual_method': row['virtual_method']} for row in record['methods']),
                              key=lambda row: row['signature'])}


def qualify(index, discovery, config):
    if not config.get('feature_form_state_snapshots'):
        return None
    records = {row['qualified_name']: row for row in index['records']}
    if not any(name in records for name in FAMILY):
        return None
    manifest = read_json(platform_config('feature-form-state.json', config.get('rid', 'win-x64')))
    headers = {row['include']: row for row in discovery['headers']}
    if set(manifest['records']) != set(FAMILY):
        raise ValueError('Feature form state family is incomplete')
    for name in FAMILY:
        record = records.get(name)
        if (not record or record['module'] != 'Modeling' or record['transient']
                or record['header'] != name + '.hxx' or snapshot(record) != manifest['records'][name]):
            raise ValueError('Feature form native inheritance/storage/declarations changed: ' + name)
        if name != 'BRepFeat_Form' and (record['abstract'] or 'BRepFeat_Form' not in record['bases']):
            raise ValueError('Feature builder is not the original concrete Form subclass')
    actual = snapshot(records['BRepFeat_Form'])['fields']
    if any(actual.get(name) != spelling for name, spelling in FIELDS.items()):
        raise ValueError('Feature protected state types changed')
    for source in manifest['sources']:
        header = headers.get(source['header'])
        if not header or Path(source['file']).name != source['file']:
            raise ValueError('Feature form state source identity absent')
        path = Path(header['path']).with_name(source['file'])
        if (path.is_symlink() or source['file'] not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
                or sha256(path) != source['sha256']):
            raise ValueError('Feature form state original source changed: ' + source['file'])
    return {'managed_type': 'BRepFeatFormState', 'owner': 'Modeling', 'native_base': 'BRepFeat_Form',
            'concrete_builders': list(FAMILY[1:]), 'protected_fields': FIELDS, 'sources': manifest['sources'],
            'access': 'compiler_typed_member_pointer_explicit_instantiation_cpp17',
            'lookup': 'original_const_myMap_Seek_return_empty_when_absent',
            'output': 'independent_TopoDS_values_and_ordered_list_node_copies',
            'constructor_policy': 'existing_original_builder_types_and_constructors',
            'helper_actions': 5, 'OCCT_denominator_addition': 0, 'verification': 'source_inputs_only'}

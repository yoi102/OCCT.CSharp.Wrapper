"""Bind the exception-origin contract to OCCT 8's virtual ExceptionType API."""
from pathlib import Path

from .model import read_json, sha256
from .source import cmake_list


def qualify(index, discovery, config):
    record = next((row for row in index['records'] if row['qualified_name'] == 'Standard_Failure'), None)
    if record is None:
        return None
    manifest = read_json(Path(__file__).resolve().parents[1] / 'config/exception-origin.json')
    method = next((row for row in record['methods'] if row['signature'] == manifest['signature']), None)
    if (not method or not method['virtual_method'] or not method['const'] or method['parameters']
            or method['canonical_result'] != 'const char *' or record['transient']):
        raise ValueError('OCCT native exception type API changed')
    header = next(row for row in discovery['headers'] if row['include'] == 'Standard_Failure.hxx')
    directory = Path(header['path']).parent
    listed = cmake_list(directory / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES')
    for source in manifest['sources']:
        path = directory / source['file']
        if (Path(source['file']).name != source['file'] or path.is_symlink()
                or source['file'] not in listed or sha256(path) != source['sha256']):
            raise ValueError('OCCT exception origin source changed: ' + source['file'])
    return {**manifest, 'type_key': 'OCCT.Native.Type', 'standard_failure_key': 'OCCT.Native.StandardFailure',
            'standard_failure_value': True, 'managed_exception_mapping': 'existing_class_preserved',
            'binding_guard_policy': 'BindingGuardError_cross_cast_excluded',
            'pending_policy': 'annotate_the_same_pending_exception_on_the_current_thread_and_bridge',
            'verification': 'source_inputs_only'}

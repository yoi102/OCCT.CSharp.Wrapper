"""Check the completed TDF cursor category with a small native owner fixture.

This is not a wrapper/native/managed build or a patched full SDK qualification.
The old SDK is usable only for the unchanged source-qualified TDF dependencies.
All calls and diagnostics are recorded; no persistent environment is modified.
"""
from pathlib import Path
import argparse
import os
import re
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256, Record
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.type_names import normalize_index_types
from occtwrap.document_cursors import qualify, guards
from occtwrap.owned_iterators import required_headers, native_traits
from occtwrap.policy import BindingMethod
from occtwrap.provenance import now, run_logged, source_inventory, tool_environment

parser = argparse.ArgumentParser(description=__doc__)
for key in ('inputs', 'descriptor', 'sdk-run', 'output'):
    parser.add_argument('--' + key, type=Path, required=True)
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use an isolated configured cache source/output workspace')
root.mkdir(parents=True, exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'source': str(workspace),
         'source_fingerprint': source_inventory(workspace)['fingerprint'],
         'scope': 'native TDF cursor owner traits and generated state guards only',
         'wrapper_build': 'not_run', 'managed_build': 'not_run', 'managed_runtime': 'not_run',
         'full_patched_SDK': 'not_run', 'package_consumption': 'not_run'}
write_json(root / 'checks.json', state)
try:
    inputs = args.inputs.resolve(strict=True)
    index = normalize_index_types(read_json(inputs / 'index.json'))
    discovery, config, plan = [read_json(inputs / (name + '.json')) for name in ('discovery', 'config', 'binding-plan')]
    rows = qualify(index, discovery, config)
    if len(rows) != 3 or rows != [row for row in plan['owned_iterator_contracts'] if row.get('category') == 'document_cursor']:
        raise ValueError('Fixture must use the actual unchanged complete production cursor contracts')
    receipt = read_json(inputs.parent / 'checks.json')
    if receipt['status'] not in ('passed_document_cursor_inputs_only', 'passed_document_cursor_inputs_and_affected_SWIG_only'):
        raise ValueError('Native fixture requires successful production cursor inputs')
    # Other modules can still be generating independently. This fixture uses
    # the completed cursor owner module only, never their partial outputs.
    ocaf_command = read_json(inputs.parent / 'swig-OCAF.command.json')
    ocaf_log = inputs.parent / 'swig-OCAF.log'
    if (ocaf_command.get('exit_code') != 0 or not (inputs.parent / 'generated/cpp/OCAF/OCAF_wrap.cxx').is_file()
            or re.search(r'\bWarning\s+\d+:', ocaf_log.read_text(encoding='utf-8'))):
        raise ValueError('The cursor owner module SWIG has not completed successfully')
    state['owner_module_SWIG'] = {'command': str(inputs.parent / 'swig-OCAF.command.json'),
                                  'sha256': sha256(inputs.parent / 'swig-OCAF.command.json')}
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace / 'versions/production/win-x64.lock.json')
    for name in ('cxx', 'linker'):
        if sha256(Path(descriptor['tools'][name]['path'])) != lock['identity']['tools'][name]['sha256']:
            raise ValueError('Frozen native compiler/linker changed')
    old = read_json(args.sdk_run / 'production-build.json')
    inventory_path = args.sdk_run / 'occt-install-inventory.json'
    inventory = read_json(inventory_path)
    if old['status'] != 'packed' or inventory['status'] != 'built_installed_and_inventory_captured':
        raise ValueError('Original SDK receipt is not successful')
    sdk = Path(inventory['install_root']).resolve(strict=True)
    original_files = {row['path']: row['sha256'] for row in inventory['inventory']['files']}
    required = {f'{part}/{name}.{extension}' for name in ('TKernel', 'TKLCAF') for part, extension in (('bin', 'dll'), ('lib', 'lib'))}
    originals = [source for row in rows for source in row['sources'] if source['file'].endswith(('.hxx', '.lxx'))]
    manifest = read_json(workspace / 'generator/config/document-cursors.json')
    originals += [source for source in manifest['dependencies'] if source['file'].endswith('.hxx')]
    # Freeze the inline bodies used by the runtime fixture as well as the
    # direct cursor inline sources, without admitting any additional API.
    originals += [{'file': name + '.lxx', 'sha256': sha256(Path(next(
        row['path'] for row in discovery['headers'] if row['include'] == name + '.hxx')).with_suffix('.lxx'))}
        for name in ('TDF_Label', 'TDF_Attribute', 'TDF_Data')]
    for source in originals:
        relative = 'include/opencascade/' + source['file']
        if original_files.get(relative) != source['sha256'] or sha256(sdk / relative) != source['sha256']:
            raise ValueError('Installed TDF header differs from the source-qualified original: ' + relative)
        required.add(relative)
    for relative in required:
        if sha256(sdk / relative) != original_files.get(relative):
            raise ValueError('Original installed input changed: ' + relative)
    state.update(sdk=str(sdk), SDK_scope='unchanged TDF/attribute source family only; no TKXSBase or patched API tested',
                 sdk_receipt={'path': str(inventory_path), 'sha256': sha256(inventory_path)},
                 installed_inputs=[{'path': str(sdk / rel), 'sha256': original_files[rel]} for rel in sorted(required)])
    headers = sorted(required_headers(rows, [row['header'] for row in rows]))
    lines = ['#pragma once', '#include "OcafBindingOwners.hxx"', '#include <stdexcept>',
             *['#include <' + name + '>' for name in headers], *native_traits(rows, headers),
             'namespace OCCTDocumentCursorFixture { inline void CheckNullAndExhaustedGuards() {']
    records = {row['qualified_name']: Record.from_json(row) for row in index['records']}
    count = 0
    for row in rows:
        record = records[row['type']]
        for rule in row['guards']:
            method = next(method for method in record.methods if method.signature == rule['signature'])
            binding = BindingMethod(method, method.result, method.parameters, iterator_guard=rule)
            code = guards(binding, record, method.parameters, 'receiver')
            lines.append('{')
            if rule['check'] == 'nonnull_label':
                lines += ['TDF_Label ' + method.parameters[0].name + ';', 'try { ' + code,
                          'throw std::runtime_error("Null label guard did not reject");', '} catch (const Standard_NullObject&) {}']
            else:
                lines += [row['type'] + ' empty; auto* receiver = &empty;', 'try { ' + code,
                          'throw std::runtime_error("Exhausted child guard did not reject");', '} catch (const Standard_NoMoreObject&) {}']
            lines.append('}')
            count += 1
    lines.append('} }')
    header = root / 'OCCTDocumentCursorFixture.hxx'
    header.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    environment = tool_environment(descriptor)
    environment['PATH'] = str(sdk / 'bin') + os.pathsep + environment['PATH']
    executable = root / 'DocumentCursorCases.exe'
    common = workspace / 'native/common'
    command = [descriptor['tools']['cxx']['path'], '/nologo', '/std:c++17', '/EHsc', '/MD', '/O2', '/W4', '/WX',
               '/DOCCT_WRAPPER_FOUNDATION_EXPORTS', '/I' + str(common), '/I' + str(root), '/I' + str(sdk / 'include/opencascade'),
               str(workspace / 'tests/NativeOwnership/DocumentCursorCases.cxx'), str(common / 'BindingOwners.cxx'),
               '/Fo' + str(root) + os.sep, '/Fe' + str(executable), '/link', '/LIBPATH:' + str(sdk / 'lib'), 'TKernel.lib', 'TKLCAF.lib']
    run_logged(command, root, environment, root, 'native-build')
    if re.search(r'\bwarning\s+[CL]\d+:', (root / 'native-build.log').read_text(encoding='utf-8', errors='replace'), re.I):
        raise ValueError('Native fixture emitted an unreviewed warning')
    run_logged([str(executable)], root, environment, root, 'native-run')
    output = (root / 'native-run.log').read_text(encoding='utf-8')
    cases = re.findall(r'^PASS (.+)$', output, re.M)
    expected = {'child-copy-reinitialize', 'child-id-filter-owners', 'removed-attribute-tail-owners',
                'reinitialize-releases-pins', 'identity-invalidation', 'defaults-and-guards'}
    if len(cases) != len(expected) or set(cases) != expected:
        raise ValueError('Native fixture did not complete the expected six behavior cases')
    loaded = []
    for value in re.findall(r'^LOADED (.+)$', output, re.M):
        path = Path(value.strip()).resolve(strict=True)
        if not path.is_relative_to(sdk):
            raise ValueError('Unexpected loaded OCCT library source: ' + str(path))
        relative = path.relative_to(sdk).as_posix()
        if sha256(path) != original_files.get(relative):
            raise ValueError('Loaded OCCT library differs from its original receipt')
        loaded.append({'path': str(path), 'sha256': sha256(path)})
    if not {'TKernel.dll', 'TKLCAF.dll'} <= {Path(row['path']).name for row in loaded}:
        raise ValueError('Required OCCT loaded module provenance absent')
    state.update(status='passed_native_document_cursor_owner_fixture_only', cases=cases, generated_guards=count,
                 registry_zero_after_each_case=True, loaded_native=loaded, warnings=0,
                 executable={'path': str(executable), 'sha256': sha256(executable)},
                 fixture_header={'path': str(header), 'sha256': sha256(header)})
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print(state['status'])

"""Explicit, hash-bound Python migration/evidence refresh for native inputs only.

Production tool verification still compares the complete current tool identity.
This receipt never authorizes reusing generated SWIG/C# outputs or skipping the
current AST reader, traits, native bridge build or runtime qualification.
"""
from pathlib import Path
import hashlib
import os
import re

from .model import confined, read_json, sha256
from .provenance import fingerprint


ENV_LOCK_HISTORY_DIR = 'OCCTWRAP_LOCK_HISTORY_DIR'


def native_identity(identity: dict) -> dict:
    """Remove precisely the generator's Python identity from a comparison."""
    tools = identity['tools']
    if 'python' not in tools or 'python' not in tools.get('sdk_roots', {}):
        raise ValueError('Python migration requires both executable and complete SDK identities')
    return {**identity, 'tools': {**{key: value for key, value in tools.items() if key not in ('python', 'sdk_roots')},
            'sdk_roots': {key: value for key, value in tools['sdk_roots'].items() if key != 'python'}}}


def verify_native_input_lock(workspace: Path, current_lock: Path, previous_sha256: str) -> dict:
    """Require an identical lock or one explicitly qualified Python transition."""
    current_sha256 = sha256(current_lock)
    if previous_sha256 == current_sha256:
        return {'status': 'identical_tool_lock', 'tool_lock_sha256': current_sha256}
    current = read_json(current_lock)
    for reference in current.get('native_input_migrations', []):
        path = confined(workspace, reference)
        receipt = read_json(path)
        if receipt.get('previous_lock_sha256') != previous_sha256:
            continue
        kind = receipt.get('kind')
        if (receipt.get('schema_version') != 1 or kind not in ('python_runtime_replacement', 'qualification_evidence_refresh', 'dotnet_sdk_repair', 'vs_servicing_update')
                or receipt.get('status') != 'qualified_for_native_input_reuse'
                or receipt.get('current_lock_sha256') != current_sha256):
            raise ValueError('Invalid or changed explicit Python migration receipt')
        original_path = confined(workspace, receipt['previous_lock'])
        if not original_path.is_file():
            history_dir = os.environ.get(ENV_LOCK_HISTORY_DIR)
            if history_dir:
                fallback = confined(Path(history_dir).resolve(), Path(receipt['previous_lock']).name)
                if fallback.is_file():
                    original_path = fallback
        if sha256(original_path) != previous_sha256:
            raise ValueError('Historical Python migration tool lock changed')
        original = read_json(original_path)
        for lock in (original, current):
            if (lock.get('status') != 'frozen' or not lock.get('source_inventory')
                    or fingerprint(lock['identity']) != lock['fingerprint']):
                raise ValueError('Python migration requires two internally valid frozen tool locks')
        if (receipt.get('previous_fingerprint') != original['fingerprint']
                or receipt.get('current_fingerprint') != current['fingerprint']):
            raise ValueError('Python migration fingerprint differs from its receipt')
        if kind == 'dotnet_sdk_repair':
            return verify_dotnet_repair(receipt, path, original, current, previous_sha256, current_sha256)
        if kind == 'vs_servicing_update':
            return verify_servicing_update(receipt, path, original, current, previous_sha256, current_sha256)
        if kind == 'qualification_evidence_refresh':
            if original['identity'] != current['identity'] or original['source_inventory'] != current['source_inventory']:
                raise ValueError('Evidence refresh requires identical full tool identities and OCCT source')
            evidence_keys = {'native_input_migrations', 'freeze_note', 'qualification_refreshed_at'}
            if ({key:value for key,value in original.items() if key not in evidence_keys} !=
                    {key:value for key,value in current.items() if key not in evidence_keys}):
                raise ValueError('Evidence refresh may change only evidence metadata, never other frozen inputs')
        else:
            if original['identity'] == current['identity']:
                raise ValueError('Python migration must describe an actual tool identity change')
            if (native_identity(original['identity']) != native_identity(current['identity'])
                    or original['source_inventory'] != current['source_inventory']):
                raise ValueError('Native compiler, SDK, ABI, environment or OCCT source changed beyond Python')
        proof = receipt['qualification']
        proof_path = Path(proof['path'])
        if sha256(proof_path) != proof['sha256']:
            raise ValueError('Python migration qualification evidence changed')
        qualification = read_json(proof_path)
        if (qualification.get('status') != 'passed' or qualification.get('scope') != 'python_runtime_migration'
                or qualification.get('python_sha256') != current['identity']['tools']['python']['sha256']):
            raise ValueError('Python migration qualification does not match the current interpreter')
        fixture = qualification['fixture']
        fixture_path = Path(fixture['path'])
        if sha256(fixture_path) != fixture['sha256']:
            raise ValueError('Python migration fixture evidence changed')
        checked = read_json(fixture_path)
        commands = checked.get('commands', [])
        stages = {Path(command['log']).stem for command in commands if command.get('exit_code') == 0}
        if (checked.get('status') != 'passed' or any(command.get('exit_code') != 0 for command in commands)
                or not {'generator-tests', 'swig', 'native-build', 'managed-build', 'runtime', 'metadata'} <= stages
                or not checked.get('runtime_counts')
                or any(row.get('complete_members', 0) <= 0 or row.get('complete_variants', 0) <= 0
                       for row in checked['runtime_counts'].values())):
            raise ValueError('Python migration requires real SWIG/native/managed/runtime and generator checks')
        if not qualification.get('logs'):
            raise ValueError('Python migration must bind the qualification logs')
        bound_logs = {str(Path(row['path']).resolve()): row['sha256'] for row in qualification['logs']}
        for command in commands:
            log = Path(command['log'])
            if bound_logs.get(str(log.resolve())) != sha256(log):
                raise ValueError('Python migration command log is missing or changed')
        return {'status': ('explicit_evidence_refresh_verified_for_native_inputs' if kind == 'qualification_evidence_refresh'
                           else 'explicit_python_migration_verified_for_native_inputs'),
                'migration': str(path), 'migration_sha256': sha256(path),
                'previous_tool_lock_sha256': previous_sha256, 'current_tool_lock_sha256': current_sha256,
                'qualification': str(proof_path), 'qualification_sha256': proof['sha256'],
                'wrapper_outputs': 'not_reusable', 'current_reader_and_traits': 'required'}
    raise ValueError('Tool lock differs without an explicit qualified Python migration for native inputs')


def without_dotnet_root(identity: dict) -> dict:
    tools = identity['tools']
    return {**identity, 'tools': {**tools, 'sdk_roots': {key: value for key, value in tools['sdk_roots'].items() if key != 'dotnet'}}}


# Root launchers for `dotnet dnx` tool execution. An SDK installer repair writes
# its own copy; no wrapper generation, build, pack or test step invokes them.
REPAIR_REPLACEABLE_LAUNCHERS = frozenset({'dnx.cmd', 'dnx.ps1'})


def verify_dotnet_repair(receipt: dict, path: Path, original: dict, current: dict, previous_sha256: str, current_sha256: str) -> dict:
    """An in-place repair of the same SDK may only add files back to its root.

    Every other identity (compilers, Windows SDK, Python, the dotnet host and
    version, environment and OCCT source) must be unchanged, and every file the
    previous lock recorded under the dotnet root must still be byte-identical.
    Native inputs never read the dotnet root, so they stay reusable; wrapper
    generation, native/managed builds and runtime checks still rerun.
    """
    if original['identity'] == current['identity']:
        raise ValueError('SDK repair migration must describe an actual dotnet root change')
    if (without_dotnet_root(original['identity']) != without_dotnet_root(current['identity'])
            or original['source_inventory'] != current['source_inventory']):
        raise ValueError('SDK repair changed tools, host, environment or OCCT source beyond the dotnet root')
    before = {row['path']: row for row in original['identity']['tools']['sdk_roots']['dotnet']['files']}
    after = {row['path']: row for row in current['identity']['tools']['sdk_roots']['dotnet']['files']}
    removed = sorted(name for name in before if name not in after)
    if removed:
        raise ValueError('SDK repair removed previously frozen dotnet files: ' + ', '.join(removed[:20]))
    changed = [{'path': name, 'previous_sha256': row['sha256'], 'current_sha256': after[name]['sha256']}
               for name, row in sorted(before.items()) if after[name] != row]
    if (any(row['path'] not in REPAIR_REPLACEABLE_LAUNCHERS for row in changed)
            or receipt.get('changed_files', []) != changed):
        raise ValueError('SDK repair changed previously frozen dotnet files outside the listed dnx launchers')
    added = sorted(set(after) - set(before))
    if not added or receipt.get('added_files') != len(added):
        raise ValueError('SDK repair receipt does not match the files added to the dotnet root')
    proof = receipt['qualification']
    proof_path = Path(proof['path'])
    if sha256(proof_path) != proof['sha256']:
        raise ValueError('SDK repair qualification evidence changed')
    qualification = read_json(proof_path)
    if (qualification.get('status') != 'passed' or qualification.get('scope') != 'dotnet_sdk_repair'
            or qualification.get('sdk_version') != current['identity']['tools']['dotnet']['version_output'].strip()):
        raise ValueError('SDK repair qualification does not match the frozen SDK')
    installer = qualification['installer']
    data = Path(installer['path']).read_bytes()
    if hashlib.sha512(data).hexdigest() != installer['sha512'] or installer['sha512'] != installer['official_sha512']:
        raise ValueError('SDK repair installer differs from the official release hash')
    for row in qualification['logs']:
        if sha256(Path(row['path'])) != row['sha256']:
            raise ValueError('SDK repair log is missing or changed')
    if qualification['probe'].get('exit_code') != 0 or qualification['probe'].get('targeting_pack_root') != 'frozen_sdk_packs':
        raise ValueError('SDK repair requires a passing build against the repaired SDK packs')
    return {'status': 'explicit_dotnet_sdk_repair_verified_for_native_inputs', 'migration': str(path),
            'migration_sha256': sha256(path), 'previous_tool_lock_sha256': previous_sha256,
            'current_tool_lock_sha256': current_sha256, 'added_dotnet_files': len(added),
            'replaced_dnx_launchers': [row['path'] for row in changed],
            'qualification': str(proof_path), 'qualification_sha256': proof['sha256'],
            'wrapper_outputs': 'not_reusable', 'current_reader_and_traits': 'required'}


# Roots a Visual Studio update services in place. All others must stay identical.
SERVICED_ROOTS = ('dotnet', 'vc_auxiliary', 'windows_sdk')
# Files of vc_auxiliary and windows_sdk an update may replace: no header, no
# library on the recorded LIB path and no compiler, linker, rc.exe or mt.exe.
SERVICED_FILES = (
    r'lib/(onecore/)?(x64|x86|arm64)/VSCustomNativeHeapEtwProvider\.lib',
    r'redist/GraphicsDbgRedist/.+',
    r'bin/[0-9.]+/(x64|x86|arm64)/(Microsoft\.Diagnostics\.Tracing\.EventSource|ServicingCommon)\.dll',
)


def root_files(identity: dict, name: str) -> dict:
    return {row['path']: row for row in identity['tools']['sdk_roots'][name]['files']}


def shadowing_library(identity: dict, root: str, path: str) -> str | None:
    """The same-named library in a directory the recorded LIB searches before this one."""
    directory, _, name = path.rpartition('/')
    own = f'<sdk:{root}>/{directory}'
    for entry in identity['environment']['LIB']:
        if entry.casefold() == own.casefold():
            return None
        match = re.fullmatch(r'<sdk:([^>]+)>/(.+)', entry)
        for other in root_files(identity, match[1]):
            if other.casefold() == f'{match[2]}/{name}'.casefold():
                return f'<sdk:{match[1]}>/{other}'
    return None


def serviced_differences(original: dict, current: dict) -> dict:
    """Changed, added and removed files of the two native roots, and what makes each one irrelevant."""
    rows = {}
    for root in SERVICED_ROOTS[1:]:
        before, after = root_files(original['identity'], root), root_files(current['identity'], root)
        rows[root] = {
            'changed': [{'path': name, 'previous_sha256': row['sha256'], 'current_sha256': after[name]['sha256']}
                        for name, row in sorted(before.items()) if name in after and after[name] != row],
            'added': [{'path': name, 'sha256': row['sha256'], 'shadowed_by': shadowing_library(current['identity'], root, name)}
                      for name, row in sorted(after.items()) if name not in before],
            'removed': sorted(set(before) - set(after))}
    return rows


def verify_servicing_update(receipt: dict, path: Path, original: dict, current: dict, previous_sha256: str, current_sha256: str) -> dict:
    """Visual Studio replaced its side-by-side .NET versions and a few helper files.

    The frozen SDK and its bundled runtime and packs must be byte-identical, and
    every other identity (compilers, linker, rc, mt, MSVC, headers, environment,
    Python, OCCT source) unchanged except the dotnet host. The proof relinked a
    reused OCCT toolkit with the current tools and got the same image.
    """
    if original['identity'] == current['identity']:
        raise ValueError('Servicing migration must describe an actual tool identity change')

    def unserviced(lock: dict) -> dict:
        tools = lock['identity']['tools']
        host = {key: value for key, value in tools['dotnet'].items() if key != 'sha256'}
        return {**lock['identity'], 'tools': {**tools, 'dotnet': host, 'sdk_roots': {
            key: None if key in SERVICED_ROOTS else value for key, value in tools['sdk_roots'].items()}}}
    if unserviced(original) != unserviced(current) or original['source_inventory'] != current['source_inventory']:
        raise ValueError('Servicing changed compilers, headers, environment or OCCT source beyond the serviced roots')
    sdk, runtime = current['identity']['tools']['dotnet']['version_output'].strip(), receipt['bundled_runtime']
    before, after = root_files(original['identity'], 'dotnet'), root_files(current['identity'], 'dotnet')
    missing = [prefix for prefix in (f'sdk/{sdk}/', f'shared/Microsoft.NETCore.App/{runtime}/', f'packs/Microsoft.NETCore.App.Ref/{runtime}/',
                                     f'packs/Microsoft.NETCore.App.Host.win-x64/{runtime}/') if not any(name.startswith(prefix) for name in after)]
    if missing:
        raise ValueError('Servicing removed the frozen SDK or its bundled runtime: ' + ', '.join(missing))
    frozen = {name: row for name, row in before.items() if {sdk, runtime} & set(name.split('/'))}
    altered = sorted(name for name, row in frozen.items() if after.get(name) != row)
    if not frozen or altered:
        raise ValueError('Servicing changed files of the frozen SDK: ' + ', '.join(altered[:20]))
    files = serviced_differences(original, current)
    if receipt.get('serviced_files') != files:
        raise ValueError('Servicing receipt does not list exactly the changed native root files')
    for root, rows in files.items():
        refused = [*rows['removed'], *(row['path'] for row in rows['added'] if not row['shadowed_by']),
                   *(row['path'] for row in rows['changed'] if not any(re.fullmatch(rule, row['path']) for rule in SERVICED_FILES))]
        if refused:
            raise ValueError(f'Servicing changed {root} files a build may read: ' + ', '.join(refused[:20]))
    proof = receipt['qualification']
    proof_path = Path(proof['path'])
    if sha256(proof_path) != proof['sha256']:
        raise ValueError('Servicing qualification evidence changed')
    checked = read_json(proof_path)
    dotnet = checked.get('dotnet', {})
    if (checked.get('status') != 'passed' or checked.get('scope') != 'vs_servicing_update'
            or not checked.get('resources') or not all(row['identical'] for row in checked['resources'])
            or not checked.get('links') or not all(row['identical_except_time_stamps'] for row in checked['links'])
            or (dotnet.get('sdk'), dotnet.get('reference_pack'), dotnet.get('build_exit_code'), dotnet.get('run_exit_code')) != (sdk, runtime, 0, 0)):
        raise ValueError('Servicing requires identical relinked OCCT output and a passing build with the frozen SDK')
    if not checked.get('logs') or any(sha256(Path(row['path'])) != row['sha256'] for row in checked['logs']):
        raise ValueError('Servicing qualification log is missing or changed')
    return {'status': 'explicit_vs_servicing_update_verified_for_native_inputs', 'migration': str(path),
            'migration_sha256': sha256(path), 'previous_tool_lock_sha256': previous_sha256,
            'current_tool_lock_sha256': current_sha256, 'frozen_dotnet_files': len(frozen),
            'qualification': str(proof_path), 'qualification_sha256': proof['sha256'],
            'wrapper_outputs': 'not_reusable', 'current_reader_and_traits': 'required'}

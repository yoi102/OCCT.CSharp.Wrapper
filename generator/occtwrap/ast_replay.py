"""Replay lossless Clang output only when compiler inputs and evidence still match."""
from pathlib import Path
import re
import shutil

from .model import confined, read_json, sha256, write_json
from .provenance import install_inventory, source_inventory, inventory
from .toolchain_migration import verify_native_input_lock


def verified_header_extension(previous: list[dict], current: list[dict]) -> list[str]:
    """Permit additive indexing only; every previous header retains its identity."""
    def identities(rows):
        result = {}
        for row in rows:
            if row["include"] in result:
                raise ValueError("AST replay has duplicate header identities: " + row["include"])
            result[row["include"]] = {k: v for k, v in row.items() if k != "path"}
        return result
    old, new = identities(previous), identities(current)
    changed = [name for name, row in old.items() if new.get(name) != row]
    if changed:
        raise ValueError("AST replay previous header hashes, owners or input set differ: " + ", ".join(sorted(changed)))
    return sorted(set(new) - set(old))


def normalized_command(command: list[str], workspace: Path, config: dict) -> list[str]:
    roots = [(workspace / config['install_root'], '<install>'),
             ((workspace / config['compile_commands']).parent, '<occt-build>'), (workspace, '<workspace>')]
    result = []
    for argument in command:
        value = argument.replace('\\', '/')
        for root, replacement in roots:
            value = value.replace(root.as_posix(), replacement)
        result.append(value)
    return result


ORIGIN_FIELDS = ('allocation_origin', 'immutable_cstring_origin')
# Clang spells unnamed types with their physical location, e.g.
# 'union (unnamed at <install>/Graphic3d_TransformPers.hxx:565:3)'.
ANONYMOUS_LOCATION = re.compile(r'\((?:unnamed|anonymous)(?: (?:struct|union|class|enum))? at (?P<path>.+?):\d+:\d+\)')


class AstReplay:
    def __init__(self, workspace: Path, config: dict, discovery: dict, headers: dict, output: Path, _ancestors=()):
        self.workspace, self.config = workspace, config
        self.run = Path(config['replay_ast_run']).resolve(strict=True)
        if self.run in _ancestors:
            raise ValueError('Cyclic AST replay provenance.')
        state = read_json(self.run / 'production-build.json')
        if state['status'] not in ('failed', 'generated', 'built', 'packed'):
            raise ValueError('AST replay requires a finished originating run.')
        self.original_config = read_json(self.run / 'production-config.json')
        if (config.get('occt_feature_inputs', {}).get('fingerprint') !=
                self.original_config.get('occt_feature_inputs', {}).get('fingerprint')):
            raise ValueError('AST replay OCCT feature/dependency inputs differ.')
        self.original_workspace = self.run.parents[2]
        manifest = self.run / 'occt-install-inventory.json'
        if not manifest.exists():
            reuse = read_json(self.run / 'occt-reuse.json')
            if reuse['status'] != 'verified_successful_upstream_install_reused':
                raise ValueError('Originating OCCT reuse was not verified.')
            manifest = Path(reuse['source_run']) / 'occt-install-inventory.json'
            if sha256(manifest) != reuse['manifest_sha256']:
                raise ValueError('Originating OCCT reuse manifest changed.')
        upstream = read_json(manifest)
        self.toolchain_qualifications = []
        if upstream['tool_lock_sha256'] != sha256(self.run / 'production-toolchain.lock.json'):
            self.toolchain_qualifications.append(verify_native_input_lock(
                self.original_workspace, self.run / 'production-toolchain.lock.json', upstream['tool_lock_sha256']))
        if source_inventory(self.original_workspace) != read_json(self.run / 'source-inputs.json'):
            raise ValueError('Originating authored source evidence changed before AST replay.')
        if config.get('production_toolchain', {}).get('fingerprint') != self.original_config.get('production_toolchain', {}).get('fingerprint'):
            if not config.get('production_tool_lock'):
                raise ValueError('AST replay compiler/SDK identity differs without a current qualified lock.')
            current_lock = confined(workspace, config['production_tool_lock'])
            locked = read_json(current_lock)
            original_lock = read_json(self.run / 'production-toolchain.lock.json')
            if (locked['identity'] != config.get('production_toolchain', {}).get('identity')
                    or locked['fingerprint'] != config.get('production_toolchain', {}).get('fingerprint')
                    or original_lock['identity'] != self.original_config.get('production_toolchain', {}).get('identity')
                    or original_lock['fingerprint'] != self.original_config.get('production_toolchain', {}).get('fingerprint')):
                raise ValueError('AST replay observed toolchain does not match its frozen lock.')
            self.toolchain_qualifications.append(verify_native_input_lock(
                workspace, current_lock, sha256(self.run / 'production-toolchain.lock.json')))
        if not config.get('production_toolchain', {}).get('fingerprint'):
            raise ValueError('AST replay requires actual production toolchain evidence.')
        self.bindings = self.original_workspace / 'artifacts/production' / state['rid'] / state['run_id'] / 'bindings'
        original_discovery = read_json(self.bindings / 'discovery.json')
        added_headers = verified_header_extension(original_discovery['headers'], discovery['headers'])
        previous_install = self.original_workspace / self.original_config['install_root']
        if install_inventory(previous_install) != upstream['inventory']:
            raise ValueError('Originating OCCT installation changed before AST replay.')
        expected_headers = [row for row in upstream['inventory']['files'] if row['path'].startswith('include/')]
        current_headers = inventory(workspace / config['install_root'] / 'include')['files']
        current_headers = [{**row, 'path': 'include/' + row['path']} for row in current_headers]
        if current_headers != expected_headers:
            raise ValueError('AST replay requires byte-identical complete installed headers.')
        by_include = {h.include: h for h in headers.values()}
        self.headers = dict(headers)
        # Newly selected headers can already occur transitively in old ASTs.
        # The complete source/tool lock and installed header hashes above are
        # unchanged; associate their old physical paths with current ownership.
        current_source = (workspace / config['source_root']).resolve()
        original_source = (self.original_workspace / self.original_config['source_root']).resolve()
        for row in discovery['headers']:
            header = by_include[row['include']]
            relative = Path(row['path']).resolve().relative_to(current_source)
            self.headers[str((original_source / relative).resolve())] = header
            self.headers[str((previous_install / 'include/opencascade' / header.include).resolve())] = header
        self.origins = {self.original_workspace: self.original_config}
        if self.original_config.get('replay_ast_run'):
            parent = AstReplay(workspace, {**config, 'replay_ast_run': self.original_config['replay_ast_run']},
                               discovery, headers, output / 'ancestors', (*_ancestors, self.run))
            self.origins.update(parent.origins)
            self.headers.update(parent.headers)
        write_json(output / 'ast-replay-inputs.json', {'status': 'inputs_verified', 'source_run': str(self.run),
                   'discovery_sha256': sha256(self.bindings / 'discovery.json'),
                   'source_input_sha256': sha256(self.run / 'source-inputs.json'),
                   'install_manifest': str(manifest), 'install_manifest_sha256': sha256(manifest),
                   'added_headers': added_headers, 'added_headers_count': len(added_headers),
                   'toolchain_qualifications': self.toolchain_qualifications,
                   'reader': 'current_generator; old declaration JSON is never reused'})

    def relocate_origins(self, records: list[dict]) -> int:
        """Point replayed source origins (allocation, immutable C-string) at the current install.

        Replayed ASTs spell header locations in the originating install. The
        installed headers were verified byte-identical above, so the same
        bytes live under the current install; freshly parsed translation units
        record those current paths. Without this, a replay that mixes reused
        and fresh units reports the same declaration twice (lp07).
        """
        current = (self.workspace / self.config['install_root']).resolve()
        previous = sorted({(workspace / origin['install_root']).resolve() for workspace, origin in self.origins.items()},
                          key=lambda path: -len(str(path)))

        def move(path: str) -> str:
            physical = Path(path)
            for root in previous:
                if physical.is_relative_to(root):
                    return str(current / physical.relative_to(root))
            return path
        moved = 0
        # Every AstReader source-origin field that names a physical header.
        origins = [(field, method[field]) for record in records for method in record.get('methods', [])
                   for field in ORIGIN_FIELDS if method.get(field)]
        for field, origin in origins:
            header = move(origin['header'])
            if header == origin['header']:
                continue
            if sha256(Path(header)) != origin['header_sha256']:
                raise ValueError('Relocated ' + field + ' header differs: ' + header)
            origin['header'] = header
            for point in origin.get('points', {}).values():
                if isinstance(point, dict) and 'file' in point:
                    point['file'] = move(point['file'])
            moved += 1
        return moved

    def relocate_anonymous_types(self, values) -> int:
        """Point unnamed-type spellings in replayed declarations at the current install.

        The AST reader keeps Clang's location-bearing spelling of unnamed
        types (for example a union field type). A replayed unit names the
        originating install, a fresh unit the current one, so the same
        declaration would conflict (p66). Each move requires the current
        header to be byte-identical to the original one.
        """
        current = (self.workspace / self.config['install_root']).resolve()
        previous = sorted({(workspace / origin['install_root']).resolve() for workspace, origin in self.origins.items()},
                          key=lambda path: -len(str(path)))
        checked = {}

        def target(path: str):
            physical = Path(path)
            for root in previous:
                if physical.is_relative_to(root):
                    moved = current / physical.relative_to(root)
                    if path not in checked:
                        if not physical.is_file() or not moved.is_file() or sha256(physical) != sha256(moved):
                            raise ValueError('Relocated unnamed-type header differs or is missing: ' + str(moved))
                        checked[path] = str(moved)
                    return checked[path]
            return None
        moved = 0

        def rewrite(text: str) -> str:
            nonlocal moved
            def replace(match):
                nonlocal moved
                path = target(match.group('path'))
                if path is None:
                    return match.group(0)
                moved += 1
                start, end = match.span('path')
                return match.group(0)[:start - match.start()] + path + match.group(0)[end - match.start():]
            return ANONYMOUS_LOCATION.sub(replace, text)

        def walk(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    value[key] = rewrite(item) if isinstance(item, str) else walk(item)
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    value[index] = rewrite(item) if isinstance(item, str) else walk(item)
            return value
        walk(values)
        return moved

    def copy(self, key: str, arguments: list[str], ast: Path, directory: Path, batch: list) -> bool:
        original = self.bindings / 'translation-units' / key
        record_path = original / 'command.json'
        if not record_path.is_file():
            return False
        record = read_json(record_path)
        if record['exit_code'] != 0:
            return False  # Preserve failure; current code retries actual Clang.
        if (original / 'index.cxx').read_bytes() != (directory / 'index.cxx').read_bytes():
            return False  # Explicit prerequisite/include-order repairs require fresh Clang.
        if [h.include for h in batch] != [h['include'] for h in record['headers']]:
            raise ValueError('AST replay batch differs from the original translation unit.')
        command_record = record
        seen = set()
        # Replayed receipts carry the verified current-workspace equivalent
        # command for downstream probes; provenance still walks to the
        # record whose Clang process actually produced the AST bytes.
        while 'originating_record' in command_record:
            origin = Path(command_record['originating_record']).resolve(strict=True)
            if origin in seen or sha256(origin) != command_record['originating_record_sha256']:
                raise ValueError('Originating AST command provenance changed or contains a cycle.')
            seen.add(origin)
            nested = read_json(origin)
            if nested != command_record['originating_command'] or nested['ast_sha256'] != record['ast_sha256']:
                raise ValueError('Originating AST command or hash differs.')
            command_record = nested
        origin_workspace = Path(command_record['cwd']).resolve(strict=True)
        if origin_workspace not in self.origins:
            raise ValueError('AST command originates outside the verified source lineage.')
        if normalized_command(arguments[:-1], self.workspace, self.config) != normalized_command(command_record['command'][:-1], origin_workspace, self.origins[origin_workspace]):
            raise ValueError('AST replay Clang flags differ from the originating command.')
        source = original / record['ast']
        if sha256(source) != record['ast_sha256']:
            raise ValueError('Originating lossless AST hash changed.')
        shutil.copyfile(source, ast)
        if sha256(ast) != record['ast_sha256']:
            raise ValueError('Copied lossless AST hash differs.')
        shutil.copyfile(original / 'diagnostics.log', directory / 'diagnostics.log')
        write_json(directory / 'command.json', {'status': 'replayed_ast', 'execution': 'saved_ast_reparsed',
                   'command': arguments, 'cwd': str(Path.cwd()),
                   'command_semantics': 'current_workspace_equivalent_of_originating_command_verified_by_normalized_flags_not_executed',
                   'exit_code': 0, 'originating_command': record, 'originating_record_sha256': sha256(record_path),
                   'originating_record': str(record_path), 'headers': [h.__dict__ for h in batch],
                   'ast': ast.name, 'ast_sha256': record['ast_sha256']})
        return True

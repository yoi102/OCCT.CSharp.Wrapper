"""Explicit OCCT feature selection and content-verified third-party inputs."""
from pathlib import Path
import re

from .model import confined, read_json, sha256
from .provenance import fingerprint, inventory
from .toolchain_migration import verify_native_input_lock
from .source import toolkit_inventory, topological_order


MODULES = ('FoundationClasses', 'ModelingData', 'ModelingAlgorithms', 'Visualization',
           'ApplicationFramework', 'DataExchange', 'Draw')
FEATURE_DEPENDENCIES = {
    'USE_TK': ('tcl', 'tk'), 'USE_FREETYPE': ('freetype',),
    'USE_FREEIMAGE': ('freeimage',), 'USE_FFMPEG': ('ffmpeg',),
    'USE_OPENVR': ('openvr',), 'USE_RAPIDJSON': ('rapidjson',),
    'USE_DRACO': ('draco',), 'USE_TBB': ('tbb',), 'USE_EIGEN': ('eigen',),
    'USE_XLIB': (), 'USE_D3D': (), 'USE_OPENGL': (), 'USE_GLES2': ('gles2',),
    'USE_VTK': ('vtk',),
}
HEADER_SENTINELS = {
    '3RDPARTY_RAPIDJSON_INCLUDE_DIR': ('rapidjson/rapidjson.h',),
    '3RDPARTY_TCL_INCLUDE_DIR': ('tcl.h',), '3RDPARTY_TK_INCLUDE_DIR': ('tk.h',),
    '3RDPARTY_FREETYPE_INCLUDE_DIR_ft2build': ('ft2build.h',),
    '3RDPARTY_FREETYPE_INCLUDE_DIR_freetype2': ('freetype/freetype.h',),
    '3RDPARTY_VTK_INCLUDE_DIR': ('vtkVersion.h',),
    '3RDPARTY_GLES2_INCLUDE_DIR': ('GLES2/gl2.h', 'GLES3/gl3.h'),
    '3RDPARTY_EGL_INCLUDE_DIR': ('EGL/egl.h',),
}


def _booleans(values: dict, names, label: str) -> None:
    if set(values) != set(names) or any(type(value) is not bool for value in values.values()):
        raise ValueError(label + ' must explicitly specify every supported option as a boolean.')


def verify_dependency_files(dependency: dict) -> Path:
    root = Path(dependency['install_root']).resolve(strict=True)
    if inventory(root) != dependency['inventory']:
        raise ValueError('Third-party installed files changed: ' + dependency['id'])
    return root


def verify_configured_profile(cache: Path, expected: dict) -> None:
    """CMake may silently disable features or discover a different dependency."""
    actual = {}
    for line in cache.read_text(encoding='utf-8-sig').splitlines():
        if not line or line.startswith(('#', '//')) or '=' not in line:
            continue
        key, value = line.split('=', 1)
        actual[key.split(':', 1)[0]] = value
    for option in expected['cmake_options']:
        name, value = option[2:].split('=', 1)
        observed = actual.get(name)
        # OCCT removes inapplicable disabled switches from the cache.
        if value == 'OFF' and observed is None:
            continue
        if value in ('ON', 'OFF'):
            matches = observed is not None and observed.upper() in (
                ('ON', 'TRUE', '1') if value == 'ON' else ('OFF', 'FALSE', '0', ''))
        elif name == 'BUILD_ADDITIONAL_TOOLKITS':
            matches = observed is not None and sorted(filter(None, re.split(r'[;\s]+', observed))) == sorted(value.split())
        else:
            matches = observed is not None and Path(observed).resolve() == Path(value).resolve()
        if not matches:
            raise ValueError('Configured OCCT input differs: ' + name + ' expected ' + value + ', got ' + str(observed))


def resolve_build_profile(workspace: Path, config: dict, descriptor: dict, tool_lock: Path) -> dict:
    """Verify before configure; no searching the host PATH for dependencies."""
    profile = config['occt_build']
    modules, features = profile['modules'], profile['features']
    _booleans(modules, MODULES, 'OCCT modules')
    _booleans(features, FEATURE_DEPENDENCIES, 'OCCT features')
    selected = {name for module in config['modules'] for name in module['toolkits']}
    additional = profile.get('additional_toolkits', [])
    if (not isinstance(additional, list) or any(not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', name) for name in additional)
            or len(additional) != len(set(additional)) or not set(additional) <= selected):
        raise ValueError('Additional OCCT toolkits must be unique selected target names.')
    additional_components = set()
    if additional:
        upstream = toolkit_inventory(workspace / config['source_root'], config)
        additional_components = {row['upstream_module'] for row in upstream['toolkits'] if row['toolkit'] in additional}
        if not additional_components <= set(MODULES):
            raise ValueError('Additional Toolkit has an unknown upstream component.')
    required = {name for feature, names in FEATURE_DEPENDENCIES.items() if features[feature] for name in names}
    if modules['Draw'] or 'Draw' in additional_components:
        required.add('tcl')
    rid = descriptor['rid']
    if features['USE_D3D'] and not (rid.startswith('win-') and features['USE_OPENGL']):
        raise ValueError('D3DHost requires Windows and the OpenGL backend.')
    if features['USE_GLES2'] and features['USE_OPENGL']:
        raise ValueError('OpenGL and OpenGL ES require separate verified backend profiles.')
    toolkit_features = {'TKDEGLTF': 'USE_RAPIDJSON', 'TKOpenGl': 'USE_OPENGL',
                        'TKOpenGles': 'USE_GLES2', 'TKD3DHost': 'USE_D3D', 'TKIVtk': 'USE_VTK'}
    for toolkit, feature in toolkit_features.items():
        if toolkit in selected and not features[feature]:
            raise ValueError(toolkit + ' selected without ' + feature)
    lock_path = confined(workspace, profile['third_party_lock'])
    lock = read_json(lock_path)
    if lock.get('schema_version') != 1 or lock.get('rid') != rid:
        raise ValueError('Third-party lock schema or RID differs.')
    dependencies = lock['dependencies']
    ids = [row['id'] for row in dependencies]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate frozen third-party dependency.')
    dependency_graph = {row['id']: set(row.get('depends_on', [])) for row in dependencies}
    topological_order(dependency_graph)
    pending = list(required)
    while pending:
        name = pending.pop()
        if name not in dependency_graph:
            continue  # Missing roots are reported by the exact-set check below.
        for target in dependency_graph[name] - required:
            required.add(target)
            pending.append(target)
    if set(ids) != required:
        raise ValueError('Frozen third-party set differs from enabled OCCT features: ' + ', '.join(sorted(required)))
    owners = {module['name'] for module in config['modules'] if not module.get('meta_package')}
    cmake = ['-DBUILD_USE_VCPKG=OFF']
    cmake += ['-DBUILD_MODULE_' + name + '=' + ('ON' if modules[name] else 'OFF') for name in MODULES]
    cmake += ['-D' + name + '=' + ('ON' if features[name] else 'OFF') for name in FEATURE_DEPENDENCIES]
    if additional:
        cmake.append('-DBUILD_ADDITIONAL_TOOLKITS=' + ' '.join(sorted(additional)))
    native_names = set()
    native_options = ['-DWRAPPER_OCCT_COMPONENTS=' + ';'.join(name for name in MODULES if modules[name] or name in additional_components),
                      '-DWRAPPER_WITH_VTK=' + ('ON' if features['USE_VTK'] else 'OFF')]
    native_lock_qualifications = {}
    for dependency in dependencies:
        name = dependency['id']
        source = dependency['source']
        if (not re.fullmatch(r'[0-9a-f]{40}', source['commit']) or
                not source['url'].startswith('https://') or
                sha256(Path(source['archive'])) != source['sha256']):
            raise ValueError('Third-party official archive identity differs: ' + name)
        root = verify_dependency_files(dependency)
        if dependency['kind'] not in ('header_only', 'shared'):
            raise ValueError('Unsupported third-party linkage: ' + name)
        if dependency['kind'] == 'shared':
            build = dependency['build']
            if (build['abi'] != descriptor['abi'] or build['status'] != 'built_installed' or not build['commands']):
                raise ValueError('Third-party ABI/build identity differs: ' + name)
            previous_lock = build['tool_lock_sha256']
            if previous_lock not in native_lock_qualifications:
                native_lock_qualifications[previous_lock] = verify_native_input_lock(workspace, tool_lock, previous_lock)
            for command in build['commands']:
                evidence = Path(command['path'])
                if sha256(evidence) != command['sha256'] or read_json(evidence)['exit_code'] != 0:
                    raise ValueError('Third-party successful build evidence changed: ' + name)
            for receipt in build.get('input_records', []):
                if sha256(Path(receipt['path'])) != receipt['sha256']:
                    raise ValueError('Third-party additional build input evidence changed: ' + name)
        elif dependency['native_assets']:
            raise ValueError('Header-only dependency cannot carry native binaries: ' + name)
        for receipt in dependency.get('qualifications', []):
            path = Path(receipt['path'])
            if sha256(path) != receipt['sha256'] or read_json(path)['status'] != 'passed':
                raise ValueError('Third-party runtime qualification changed or did not pass: ' + name)
        if not dependency['licenses'] or not dependency['license_owners']:
            raise ValueError('Third-party licenses and owning packages are required: ' + name)
        for license in dependency['licenses']:
            if not confined(root, license).is_file():
                raise ValueError('Third-party license is missing: ' + name)
        if not set(dependency['license_owners']) <= owners:
            raise ValueError('Unknown third-party license owner: ' + name)
        for asset in dependency['native_assets']:
            path = confined(root, asset['path'])
            if not path.is_file() or asset['owner'] not in owners:
                raise ValueError('Missing third-party native asset or owner: ' + name)
            key = path.name.casefold() if rid.startswith('win-') else path.name
            if key in native_names:
                raise ValueError('Duplicate third-party native asset: ' + path.name)
            if asset['owner'] not in dependency['license_owners']:
                raise ValueError('Third-party native owner must carry its license: ' + name)
            native_names.add(key)
        for variable, relative in sorted(dependency['cmake_paths'].items()):
            # Only dependency search paths are configurable; callers cannot
            # override compilers, CRT, exception flags, or the install location.
            ordinary = re.fullmatch(r'3RDPARTY_' + name.upper() + r'_(DIR|INCLUDE_DIR|INCLUDE_DIR_ft2build|INCLUDE_DIR_freetype2|LIBRARY|LIBRARY_DIR|DLL|DLL_DIR)', variable)
            gles_library = name == 'gles2' and re.fullmatch(r'3RDPARTY_(GLES2|EGL)_(LIBRARY|LIBRARY_DIR|DLL|DLL_DIR)_(libEGL|libGLESv2)', variable)
            egl_headers = name == 'gles2' and variable in ('3RDPARTY_EGL_DIR', '3RDPARTY_EGL_INCLUDE_DIR')
            if not (ordinary or gles_library or egl_headers):
                raise ValueError('Unsupported dependency CMake path: ' + variable)
            path = root if relative == '.' else confined(root, relative)
            if not path.exists() or any(c in path.as_posix() for c in (';', '\n', '\r')):
                raise ValueError('Invalid dependency CMake path: ' + variable)
            if any(not (path / header).is_file() for header in HEADER_SENTINELS.get(variable, ())):
                raise ValueError('Dependency include directory lacks its required header: ' + variable)
            cmake.append('-D' + variable + '=' + path.as_posix())
        for variable, relative in sorted(dependency.get('package_config_dirs', {}).items()):
            if name != 'vtk' or variable != 'VTK_DIR':
                raise ValueError('Unsupported third-party package search variable: ' + variable)
            path = confined(root, relative)
            if not (path / 'vtk-config.cmake').is_file() or ';' in path.as_posix():
                raise ValueError('Missing frozen VTK package configuration')
            cmake.append('-D' + variable + '=' + path.as_posix())
            native_options.append('-D' + variable + '=' + path.as_posix())
        if name == 'vtk' and set(dependency.get('package_config_dirs', {})) != {'VTK_DIR'}:
            raise ValueError('VTK requires its frozen package configuration directory.')
    identity = {'modules': modules, 'features': features, 'third_party_lock_sha256': sha256(lock_path),
                'dependencies': [{'id': row['id'], 'version': row['version'],
                                  'archive_sha256': row['source']['sha256'],
                                  'installed_fingerprint': row['inventory']['fingerprint']}
                                 for row in dependencies]}
    if additional:
        identity['additional_toolkits'] = sorted(additional)
    return {'status': 'inputs_verified_not_build_passed', 'cmake_options': cmake,
            'native_cmake_options': native_options,
            'identity': identity, 'fingerprint': fingerprint(identity), 'dependencies': dependencies,
            'native_input_lock_qualifications': list(native_lock_qualifications.values())}

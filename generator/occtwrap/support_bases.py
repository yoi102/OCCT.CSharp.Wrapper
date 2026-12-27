"""Measured external inheritance support kept outside the OCCT denominator."""
from copy import deepcopy
from pathlib import Path
from .model import Header, REVIEWED_64BIT_RIDS, read_json, sha256
from .system_includes import first_match, search_dirs, sysroot
from .clang_index import AstReader
from .concrete_templates import roots
from .canonical_types import apply_results, apply_fields


PROBE_SOURCE = ('#include <exception>\n#include <Standard_Failure.hxx>\n#include <type_traits>\n'
    'static_assert(std::is_base_of_v<std::exception, Standard_Failure>);\n'
    'static_assert(std::has_virtual_destructor_v<std::exception>);\n')


# The standard library header that declares std::exception, and its family label.
DECLARATION = {'win': ('vcruntime_exception.h', 'MSVC'), 'linux': ('exception.h', 'libstdc++')}


def declaration(rid):
    return DECLARATION[rid.split('-', 1)[0]]


def locked_headers(flags, toolchain, rid='win-x64', clang=None):
    if rid.startswith('linux-'):
        # Sysroot builds: <exception> is the first match on the compiler's
        # own search list; libstdc++ declares the class in bits/exception.h.
        root = sysroot(flags)
        # Link rows carry link_target, not sha256; headers are looked up by resolved path.
        locked = {row['path']: row['sha256'] for row in toolchain['identity']['tools']['sdk_roots']['platform_sdk']['files']
                  if 'sha256' in row}
        entry = first_match(search_dirs(clang, flags), 'exception')
        headers = []
        for path in (entry, entry.parent / 'bits' / 'exception.h'):
            relative = path.resolve(strict=True).relative_to(root).as_posix()
            if locked.get(relative) is None or sha256(path) != locked[relative]:
                raise ValueError('Frozen standard exception header changed: ' + relative)
            headers.append({'path': str(path), 'sha256': locked[relative]})
        return headers
    locked = {row['path']: row['sha256'] for row in toolchain['identity']['tools']['sdk_roots']['msvc']['files']}
    candidates = {Path(flags[i+1]).resolve() for i, flag in enumerate(flags[:-1]) if flag == '-isystem'
                  and (Path(flags[i+1])/'exception').is_file()
                  and (Path(flags[i+1])/'vcruntime_exception.h').is_file()}
    if len(candidates) != 1:
        raise ValueError('A unique actual MSVC standard exception include root is required')
    root = candidates.pop()
    headers = []
    for name in ('exception', 'vcruntime_exception.h'):
        expected = locked.get('include/'+name)
        if expected is None or sha256(root/name) != expected:
            raise ValueError('Frozen standard exception header changed: '+name)
        headers.append({'path': str(root/name), 'sha256': expected})
    return headers


def probe(workspace, config, flags, clang, root, environment=None):
    """Measure support in the same real compiler context as OCCT TKernel."""
    from .model import write_json
    from .provenance import run_logged
    from .clang_index import probe_traits
    from .canonical_types import canonical_results
    lock = config['production_toolchain']
    if config['rid'] not in REVIEWED_64BIT_RIDS or sha256(Path(clang)) != lock['identity']['tools']['clang']['sha256']:
        raise ValueError('The frozen production Clang of a reviewed RID is required for standard exception support')
    headers = locked_headers(flags, lock, config['rid'], clang)
    name, family = declaration(config['rid'])
    root.mkdir(exist_ok=False)
    source = root/'std-exception.cxx'
    source.write_text(PROBE_SOURCE, encoding='utf-8')
    command = [str(clang), *flags, '-fsyntax-only', '-fno-color-diagnostics', '-Xclang', '-ast-dump=json',
               '-Xclang', '-ast-dump-filter=std::exception', str(source)]
    run_logged(command, workspace, environment, root, 'std-ast')
    nodes = roots((root/'std-ast.log').read_text(encoding='utf-8'))
    reader = AstReader({})
    reader.prepare_locations({'inner': nodes})
    selected = [n for n in nodes if n.get('kind') == 'CXXRecordDecl' and n.get('name') == 'exception' and n.get('completeDefinition')]
    if len(selected) != 1: raise ValueError('Actual standard exception declaration is absent/ambiguous')
    physical = reader.source_file(selected[0], None)
    header = next(row for row in headers if Path(row['path']).name == name)
    if physical is None or Path(physical).resolve() != Path(header['path']).resolve():
        raise ValueError('Standard exception declaration is outside the locked standard library header')
    record = reader.read_record(selected[0], ('std',), physical, False, False,
        Header(physical, 'exception', 'toolchain_support', family, 'Foundation', header['sha256'])).json()
    semantic_dir = root/'semantic'
    semantic_dir.mkdir()
    semantic = canonical_results(str(clang), source, flags, {row['path']: row for row in headers}, [record], [], semantic_dir, capture_records=True)
    if semantic.get('records') != {'std::exception': 'std::exception'}:
        raise ValueError('Actual standard exception semantic identity differs')
    probe_traits({'std::exception': record}, str(clang), flags, root/'traits')
    if (record['bases'] or not record['traits_measured'] or not record['public_destructor']
            or not record['heap_deletable'] or not record['nothrow_destructible']):
        raise ValueError('Standard exception inheritance/destruction traits require review')
    record['support_kind'] = 'inheritance_base'
    def reference(path): return {'path': str(path), 'sha256': sha256(path)}
    bundle = {'kind': 'std_exception_inheritance_base', 'record': record, 'toolchain_fingerprint': lock['fingerprint'],
              'headers': headers, 'ast': reference(root/'std-ast.log'), 'command': reference(root/'std-ast.command.json'),
              'semantic': reference(semantic_dir/'canonical-results.json'), 'traits': reference(root/'traits/type-traits.json')}
    write_json(root/'support-base.json', bundle)
    return bundle


def qualify(index, config):
    bundles = index.get('external_support_bases', [])
    if not bundles:
        if config.get('standard_exception_support') and any(r['qualified_name'] == 'Standard_Failure' for r in index['records']):
            raise ValueError('Measured std::exception support base is required for the enabled exception family')
        return []
    if len(bundles) != 1 or bundles[0].get('kind') != 'std_exception_inheritance_base' or config['rid'] not in REVIEWED_64BIT_RIDS:
        raise ValueError('External inheritance support requires its exact reviewed family on a reviewed RID')
    bundle = bundles[0]
    toolchain = config.get('production_toolchain', {})
    if bundle['toolchain_fingerprint'] != toolchain.get('fingerprint'):
        raise ValueError('External support toolchain identity changed')
    clang = read_json(Path(bundle['command']['path']))['command'][0]
    if bundle['headers'] != locked_headers(index['toolkit_flags']['TKernel'], toolchain, config['rid'], clang):
        raise ValueError('External support header or compiler include context changed')
    for name in ('ast', 'command', 'semantic', 'traits'):
        reference = bundle[name]
        if sha256(Path(reference['path'])) != reference['sha256']:
            raise ValueError('External support compiler evidence changed: '+name)
    command = read_json(Path(bundle['command']['path']))
    flags = index['toolkit_flags']['TKernel']
    if (command['exit_code'] != 0 or command['command'][1:1+len(flags)] != flags
            or sha256(Path(command['command'][0])) != toolchain['identity']['tools']['clang']['sha256']):
        raise ValueError('External support compiler context changed')
    source = Path(command['command'][-1])
    if not source.is_file() or source.read_text(encoding='utf-8') != PROBE_SOURCE:
        raise ValueError('External support original TU changed')
    nodes = roots(Path(bundle['ast']['path']).read_text(encoding='utf-8'))
    reader = AstReader({})
    reader.prepare_locations({'inner': nodes})
    selected = [n for n in nodes if n.get('kind') == 'CXXRecordDecl' and n.get('name') == 'exception' and n.get('completeDefinition')]
    if len(selected) != 1: raise ValueError('External exception declaration is absent/ambiguous')
    physical = reader.source_file(selected[0], None)
    name, family = declaration(config['rid'])
    header = next(row for row in bundle['headers'] if Path(row['path']).name == name)
    if Path(physical).resolve() != Path(header['path']).resolve(): raise ValueError('External exception declaration owner changed')
    actual = reader.read_record(selected[0], ('std',), physical, False, False,
        Header(physical, 'exception', 'toolchain_support', family, 'Foundation', header['sha256'])).json()
    semantic = read_json(Path(bundle['semantic']['path']))
    if semantic['status'] != 'canonical_returns_observed' or semantic.get('records') != {'std::exception': 'std::exception'}:
        raise ValueError('External exception semantic identity is unproven')
    methods = [m for m in actual['methods'] if m.get('native_symbol') and m['access'] == 'public'
               and m['kind'] not in ('CXXConstructorDecl', 'CXXDestructorDecl') and not m.get('template')]
    apply_results(methods, semantic['results'])
    apply_fields([actual], semantic['fields'])
    traits = read_json(Path(bundle['traits']['path']))
    if traits['status'] != 'clang_traits_observed_not_swig_generated': raise ValueError('External traits did not pass')
    actual.update(traits['types']['std::exception'], traits_measured=True, support_kind='inheritance_base')
    # D124 added this optional Record field after the immutable std::exception
    # observation. Absence in that older schema means exactly None; no native
    # declaration or measured trait is relaxed by this explicit migration.
    expected = deepcopy(bundle['record'])
    expected.setdefault('persistent_template', None)
    expected.setdefault('type_spellings', None)
    if actual != expected or actual['bases'] or not actual['public_destructor'] or not actual['nothrow_destructible']:
        raise ValueError('External exception declaration or measured traits changed')
    if any(row['qualified_name'] == 'std::exception' for row in index['records']):
        raise ValueError('External support must not be inserted into OCCT source records')
    return [deepcopy(actual)]


def emit(record):
    if record.qualified_name != 'std::exception' or record.support_kind != 'inheritance_base':
        raise ValueError('Unknown external base proxy')
    # The SDK base exists for native inheritance/casts only. No independently
    # owning std object or unrequested standard-library API is fabricated.
    return ['namespace std { class exception { public: }; }',
            '%extend std::exception { ~exception() { (void)$self; } }']

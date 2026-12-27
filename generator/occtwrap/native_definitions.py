"""Qualify pristine upstream definitions absent from the installed DLL exports.

This does not turn an absent implementation into a supported declaration. Each
reviewed unit must exist in the discovered package manifest at its frozen hash,
and every listed method must have the exact indexed identity and missing export.
The ordinary native build still has to compile and link the unit with SWIG.
"""
from pathlib import Path
import hashlib
import re

from .model import read_json, sha256, write_json
from .source import cmake_list

SLICE_MODES = ('private_definition_slices', 'private_nested_destructor_slices')

def qualify(index: dict, discovery: dict, rid: str, recipes: list[dict] | None = None) -> list[dict]:
    if recipes is None:
        recipes = read_json(Path(__file__).resolve().parents[1] / 'config/native-definitions.json').get(rid, [])
    records = {row['qualified_name']: row for row in index['records']}
    selected, seen_sources, seen_methods, seen_exports = [], set(), set(), set()
    for recipe in recipes:
        if recipe['type'] not in records:
            continue  # A focused category index need not contain this native type.
        record = records[recipe['type']]
        if record['module'] != recipe['module']:
            raise ValueError('Native implementation owner changed: ' + recipe['type'])
        headers = [h for h in discovery['headers'] if h['include'] == recipe['header']]
        # A backend toolkit built from the same upstream package (TKOpenGles from
        # TKOpenGl's OpenGl sources) may be listed; hashes and manifests still apply.
        owners = [recipe['toolkit'], *recipe.get('alternate_toolkits', [])]
        if len(headers) != 1 or headers[0]['toolkit'] not in owners:
            raise ValueError('Native implementation requires one exact discovered header: ' + recipe['header'])
        header = headers[0]
        path = Path(header['path'])
        if sha256(path) != header['sha256']:
            raise ValueError('Native implementation header changed: ' + str(path))
        sliced = recipe.get('mode') in SLICE_MODES
        nested = recipe.get('mode') == 'private_nested_destructor_slices'
        if recipe.get('mode') not in (None, *SLICE_MODES):
            raise ValueError('Unknown native implementation mode')
        if sliced and recipe.get('header_sha256') != header['sha256']:
            raise ValueError('Private implementation header differs from the frozen AST recipe')
        source_name = recipe['source']
        if not re.fullmatch(r'[A-Za-z_]\w*\.cxx', source_name):
            raise ValueError('Native implementation source must be a flat package file')
        if source_name not in cmake_list(path.parent / 'FILES.cmake', 'OCCT_' + header['package'] + '_FILES'):
            raise ValueError('Native implementation is absent from the upstream package manifest: ' + source_name)
        source = path.parent / source_name
        if source.is_symlink() or not source.resolve(strict=True).is_relative_to(path.parent.resolve(strict=True)):
            raise ValueError('Native implementation source crosses a link or package boundary')
        if sha256(source) != recipe['sha256']:
            raise ValueError('Native implementation source changed; review the recipe: ' + source_name)
        if source.resolve() in seen_sources:
            raise ValueError('Native implementation unit has multiple bridge owners: ' + source_name)
        seen_sources.add(source.resolve())
        methods = {m['signature']: m for m in record['methods']}
        if nested:
            candidates = [r for r in index.get('implementation_records', [])
                          if r['qualified_name'] == recipe.get('nested_type')]
            if (len(candidates) != 1 or candidates[0].get('enclosing_type') != recipe['type']
                    or candidates[0].get('nested_access') != 'private'
                    or candidates[0].get('scope') != 'inaccessible_nested_implementation_only'
                    or candidates[0].get('module') != recipe['module']
                    or candidates[0].get('header') != recipe['header']
                    or not record.get('traits_measured') or not record.get('copyable')
                    or len(recipe['methods']) != 1):
                raise ValueError('Nested destructor closure requires exact private declaration and measured public copy')
            methods = {m['signature']: m for m in candidates[0]['methods']}
        if not recipe['methods']:
            raise ValueError('Native implementation recipe has no exact declarations')
        for signature, symbol in recipe['methods'].items():
            method = methods.get(signature)
            if (method is None or method.get('native_symbol') != symbol or method.get('definition_available')
                    or method.get('linkage') != 'missing_native_definition'
                    or method.get('access', 'public') != ('private' if sliced and not nested else 'public')
                    or (nested and method.get('kind') != 'CXXDestructorDecl')
                    or method.get('deleted') or signature in seen_methods):
                raise ValueError('Native implementation declaration/export needs review: ' + signature)
            seen_methods.add(signature)
        if sliced:
            roots = recipe.get('public_roots', {})
            if not roots:
                raise ValueError('Private implementation recipe has no public inline roots')
            for signature, symbol in roots.items():
                root = next((m for m in record['methods'] if m['signature'] == signature), None)
                if (root is None or root.get('access', 'public') != 'public' or root.get('native_symbol') != symbol
                        or (not nested and (not root.get('definition_available') or root.get('linkage') != 'visible_definition'))
                        or (nested and (root.get('kind') not in ('CXXConstructorDecl', 'CXXDestructorDecl')
                                        or root.get('linkage') != 'installed_native_export'))
                        or root.get('deleted')):
                    raise ValueError('Private implementation public root changed: ' + signature)
            _slice_bytes(source, recipe)  # Validate every range before accepting any recipe.
        from .linkage import export_candidates
        for export in recipe.get('link_exports', []):
            method = methods.get(export.get('signature'))
            symbol = export.get('link_symbol')
            if (method is None or export.get('signature') not in recipe['methods']
                    or export.get('native_symbol') != method.get('native_symbol')
                    or symbol not in export_candidates(method) or symbol in seen_exports
                    or not re.fullmatch(r'[?A-Za-z_][?A-Za-z_0-9@$]*', symbol or '')):
                raise ValueError('Native bridge export requires one exact qualified implementation symbol')
            seen_exports.add(symbol)
        selected.append({**recipe, 'path': str(source.resolve()), 'package': header['package'],
                         'header_sha256': header['sha256'], 'status': 'source_qualified_not_compiled'})
    # Do not partially widen eligibility when another recipe fails qualification.
    for recipe in selected:
        if recipe.get('mode') in SLICE_MODES:
            continue  # Implementation closure only. Never admit private methods as C# API.
        for method in records[recipe['type']]['methods']:
            if method['signature'] in recipe['methods']:
                method['linkage'] = 'bridge_source_definition'
                method['linkage_reason'] = recipe['reason']
    return selected


def _slice_bytes(source: Path, recipe: dict) -> bytes:
    """Reassemble reviewed Clang-selected ranges; never parse declarations here.

    Whole-file and per-range hashes bind every byte to the frozen source. The
    recipe records exact indexed private signatures/symbols and public roots.
    Constructors, exported methods and RTTI definitions are not copied.
    """
    data = source.read_bytes()
    fragments = recipe.get('fragments', [])
    if not fragments or fragments[0].get('kind') != 'preamble' or fragments[0].get('begin') != 0:
        raise ValueError('Private implementation requires the original license/include preamble')
    definitions, last_end, preambles, anonymous = set(), 0, 0, 0
    output = []
    for fragment in fragments:
        begin, end = fragment.get('begin'), fragment.get('end')
        if (type(begin) is not int or type(end) is not int or not 0 <= begin < end <= len(data)
                or begin < last_end):
            raise ValueError('Invalid or overlapping native implementation source range')
        last_end = end
        selected = data[begin:end]
        if hashlib.sha256(selected).hexdigest().upper() != fragment.get('sha256'):
            raise ValueError('Native implementation source range hash changed')
        kind = fragment.get('kind')
        if kind == 'preamble':
            preambles += 1
            if preambles != 1:
                raise ValueError('Repeated native implementation preamble')
        elif kind == 'anonymous_namespace':
            anonymous += 1
            if anonymous != 1 or not fragment.get('clang_declarations'):
                raise ValueError('Anonymous implementation support needs reviewed Clang declarations')
        elif kind in ('private_method', 'private_nested_destructor'):
            signature = fragment.get('signature')
            nested = recipe.get('mode') == 'private_nested_destructor_slices'
            if (signature not in recipe['methods'] or signature in definitions
                    or fragment.get('native_symbol') != recipe['methods'][signature]
                    or kind != ('private_nested_destructor' if nested else 'private_method')
                    or fragment.get('clang_kind') != ('CXXDestructorDecl' if nested else 'CXXMethodDecl')
                    or (nested and fragment.get('explicitly_defaulted') != 'default')):
                raise ValueError('Native implementation range has an unqualified declaration')
            definitions.add(signature)
        else:
            raise ValueError('Unsupported native implementation source range kind')
        # Preserve the original bytes and locations, including conditional code.
        line = data[:begin].count(b'\n') + 1
        name = source.name
        output += [f'#line {line} "{name}"\n'.encode('utf-8'), selected, b'\n']
    if definitions != set(recipe['methods']):
        raise ValueError('Native implementation ranges do not define the exact reviewed private set')
    return b''.join(output)


def emit_sources(root: Path, rows: list[dict]) -> list[str]:
    root.mkdir(parents=True, exist_ok=True)
    emitted = []
    for row in rows:
        source = Path(row['path'])
        if sha256(source) != row['sha256']:
            raise ValueError('Native implementation changed between qualification and generation: ' + str(source))
        sliced = row.get('mode') in SLICE_MODES
        name = source.stem + '_closure.cxx' if sliced else row['source']
        if not re.fullmatch(r'[A-Za-z_]\w*\.cxx', name) or name in emitted:
            raise ValueError('Unsafe or repeated native implementation output: ' + name)
        target = root / name
        target.write_bytes(_slice_bytes(source, row) if sliced else source.read_bytes())
        if not sliced and sha256(target) != row['sha256']:
            raise ValueError('Native implementation copy differs: ' + name)
        emitted.append(name)
    write_json(root / 'source-inputs.json', {'scope': 'pristine upstream units or reviewed exact Clang-selected private definition ranges for this bridge only', 'files': rows,
                                          'emitted': [{'file': name, 'sha256': sha256(root / name)} for name in emitted]})
    return emitted

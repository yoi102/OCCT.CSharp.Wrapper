"""Classify callable declarations using visible definitions and actual SDK exports."""
from pathlib import Path

from .model import read_json, write_json
from .native_symbols import functions, pe
from .binary import Binary
from .packaging import native_name
from .policy import bare


def export_candidates(method: dict) -> list[str]:
    symbol = method.get('native_symbol')
    candidates = [symbol] if symbol else []
    # Clang's MSVC AST names the vbase destructor (??_D, void return),
    # while an ordinary explicit delete also needs the complete destructor
    # (??1, no return type). Match that ABI variant against real exports.
    if method['kind'] == 'CXXDestructorDecl' and symbol and symbol.startswith('??_D') and symbol.endswith('XXZ'):
        complete = '??1' + symbol[4:-3] + '@XZ'
        candidates.append(complete)
        if method.get('virtual_method'):
            # The vbase helper itself is nonvirtual, even when the complete
            # destructor is virtual. MSVC encodes that distinction in the
            # access/function-class byte (public Q/U, protected I/M, private A/E).
            owner, separator, signature = complete.rpartition('@@')
            virtual_class = {'Q': 'U', 'I': 'M', 'A': 'E'}.get(signature[:1])
            if separator and virtual_class:
                candidates.append(owner + separator + virtual_class + signature[1:])
    return candidates


def classify(method: dict, symbols: dict[str, set[str]]) -> None:
    candidates = export_candidates(method)
    resolved = next((value for value in candidates if value in symbols), None)
    owners = sorted(symbols.get(resolved, set()))
    method['linkage_symbol'] = resolved
    method['linkage_reason'] = None
    method['native_toolkits'] = []
    if method.get('definition_available'):
        method['linkage'] = 'visible_definition'
    elif method.get('virtual_method') and method['kind'] not in ('CXXConstructorDecl', 'CXXDestructorDecl'):
        method['linkage'] = 'virtual_dispatch'
    elif owners:
        method['linkage'] = 'installed_native_export'
        method['native_toolkits'] = owners
    else:
        method['linkage'] = 'missing_native_definition'


def construction_linkage(records: dict) -> list[dict]:
    """Local constructors emit vtables even when calls through existing objects work.

    An out-of-line exported constructor builds its vtable inside OCCT. Implicit
    or inline constructors/copies instead require every concrete final overrider
    to have a visible body or an actual export in the consuming bridge.
    """
    cache = {}

    def slots(name):
        if name in cache:
            return cache[name]
        record = records[name]
        result = {}
        for base in record['bases']:
            if base in records:
                result.update(slots(base))
        for method in record['methods']:
            if method['kind'] in ('CXXConstructorDecl', 'CXXDestructorDecl'):
                continue
            key = (method['name'], tuple(p['type'] for p in method['parameters']), method['const'])
            # An override need not repeat the virtual or override keyword.
            if method.get('virtual_method') or key in result:
                result[key] = method
        cache[name] = result
        return result

    restricted = []
    for name, record in records.items():
        missing = sorted({m['signature'] for m in slots(name).values()
                          if not m.get('abstract') and not m.get('definition_available')
                          and not m.get('linkage_symbol')})
        record['construction_linkage_reason'] = None
        if not missing or record['abstract']:
            continue
        reason = 'local construction requires unavailable vtable definitions: ' + '; '.join(missing)
        record['construction_linkage_reason'] = reason
        constructors = [m for m in record['methods'] if m['kind'] == 'CXXConstructorDecl']
        for method in constructors:
            if not method.get('linkage_symbol'):
                method['linkage'] = 'missing_native_definition'
                method['linkage_reason'] = reason
        default = [m for m in constructors if all(p['default'] is not None for p in m['parameters'])]
        copy = [m for m in constructors if m['parameters'] and
                bare(m['parameters'][0]['type']) in (record['name'], name) and
                all(p['default'] is not None for p in m['parameters'][1:])]
        for field, calls in (('default_constructible', default), ('copyable', copy)):
            if not any(m.get('linkage_symbol') for m in calls):
                record[field] = False
        restricted.append({'type': name, 'reason': reason,
                           'exported_constructors_retained': [m['signature'] for m in constructors if m.get('linkage_symbol')]})
    return restricted


def inline_linkage(method: dict, symbols: dict, rules: list[dict]) -> None:
    for rule in rules:
        if method['signature'] != rule['signature']:
            continue
        # A changed SDK must force review of the exception instead of retaining
        # a historical exclusion after the native implementation becomes usable.
        dependencies = rule.get('unavailable_dependencies') or [rule['unavailable_dependency']]
        if not method.get('definition_available') or any(dependency in symbols for dependency in dependencies):
            raise ValueError('Inline linkage exclusion needs review: ' + rule['signature'])
        method['linkage'] = 'missing_native_definition'
        method['linkage_reason'] = rule['reason']


def verify_linkage(install: Path, rid: str, toolkit_owners: dict, records: dict, scopes: dict, output: Path,
                   implementation_records: dict | None = None) -> dict:
    symbols, field_symbols, dependency_symbols, files, missing = {}, {}, set(), [], []
    rules = read_json(Path(__file__).resolve().parents[1] / 'config/native-linkage.json').get(rid, [])
    for toolkit in sorted(toolkit_owners):
        path = install / ('bin' if rid.startswith('win-') else 'lib') / native_name(toolkit, rid)
        observed = functions(path)
        # Inline bodies may require data exports such as a vftable. These must
        # never be mistaken for callable function bodies in member attribution.
        exported = pe(Binary(path.read_bytes()), include_data=True) if rid.startswith('win-') else observed['functions']
        dependency_symbols.update(exported)
        for symbol in exported:
            field_symbols.setdefault(symbol, set()).add(toolkit)
        files.append({key: value for key, value in observed.items() if key != 'functions'} |
                     {'toolkit': toolkit, 'exported_functions': len(observed['functions'])})
        for symbol in observed['functions']:
            symbols.setdefault(symbol, set()).add(toolkit)
    if not symbols:
        raise ValueError('The installed OCCT libraries have no observed exported functions.')
    for owner in [*records.values(), *scopes.values()]:
        for item in owner.get('field_declarations', []):
            owners = sorted(field_symbols.get(item.get('native_symbol'), set()))
            item['native_toolkits'] = owners
            item['linkage'] = ('visible_definition' if item['definition_available'] else
                               'installed_native_export' if owners else 'missing_native_definition')
        for method in owner['methods']:
            classify(method, symbols)
            inline_linkage(method, dependency_symbols, rules)
            if method['linkage'] == 'missing_native_definition':
                missing.append({'signature': method['signature'], 'symbol': method.get('native_symbol'),
                                'reason': method.get('linkage_reason') or 'no visible definition, virtual dispatch, or exported body in the installed SDK'})
        if 'qualified_name' in owner:
            constructors = [m for m in owner['methods'] if m['kind'] == 'CXXConstructorDecl']
            default_calls = [m for m in constructors if all(p['default'] is not None for p in m['parameters'])]
            copy_calls = [m for m in constructors if m['parameters'] and
                          bare(m['parameters'][0]['type']) in (owner['name'], owner['qualified_name']) and
                          all(p['default'] is not None for p in m['parameters'][1:])]
            # Do not synthesize an "implicit" constructor when the declared
            # default/copy operation itself has no linked implementation.
            for field, calls in (('default_constructible', default_calls), ('copyable', copy_calls)):
                if calls and all(m['linkage'] == 'missing_native_definition' for m in calls):
                    owner[field] = False
    restrictions = construction_linkage(records)
    implementation_missing = []
    for owner in (implementation_records or {}).values():
        for method in owner['methods']:
            classify(method, symbols)
            if method['linkage'] == 'missing_native_definition':
                implementation_missing.append({'signature': method['signature'], 'symbol': method.get('native_symbol')})
    report = {'status': 'installed_native_definitions_observed', 'files': files, 'missing': missing,
              'implementation_missing': implementation_missing,
              'construction_restrictions': restrictions,
              'scope': 'linkage eligibility only; actual generated bridge compile/link remains required'}
    write_json(output / 'native-linkage.json', report)
    return report

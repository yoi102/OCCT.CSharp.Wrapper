"""Resolve Clang-provided typedef spellings before applying binding policies."""
from __future__ import annotations

import re

from .canonical_spellings import apply as apply_spelling
from .clang_index import canonical


TOKEN = re.compile(r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*")
QUALIFIED = re.compile(r"(?P<const>\bconst\s+)(?!const\b|volatile\b)(?P<name>" + TOKEN.pattern + r")|" + TOKEN.pattern)


def constant_pointer(spelling: str) -> str | None:
    """`const Alias` of a pointer alias is a constant pointer, not a pointer to const."""
    if spelling.endswith('*'):
        return spelling + 'const'
    return spelling.replace('(*)', '(*const)', 1) if re.match(r'[^()]*\(\*\)\(', spelling) else None


def assign_type_owners(index: dict, config: dict) -> None:
    """Move explicit product-boundary types, without moving runtime Toolkit files."""
    modules = {m['name'] for m in config['modules'] if not m.get('meta_package')}
    records = {r['qualified_name'] for r in index['records']}
    for name, owner in config.get('type_owner_overrides', {}).items():
        if name not in records or owner not in modules:
            raise ValueError('Invalid explicit type owner: ' + name + ' -> ' + owner)
        for collection, key in (('records', 'qualified_name'), ('enums', 'name'), ('aliases', 'name')):
            for row in index.get(collection, []):
                if row[key] == name or row[key].startswith(name + '::'):
                    row['module'] = owner


class TypeNames:
    def __init__(self, aliases: list[dict], declarations=()):
        self.aliases = {item["name"]: canonical(item["type"]) for item in aliases}
        self.declarations = set(declarations)
        # TOKEN cannot treat a :: following a template argument list as part
        # of one token. Protect already bound concrete nested declarations so
        # their trailing Static/Simple name is not qualified a second time.
        concrete = [name for name in self.declarations - self.aliases.keys() if '<' in name and '::' in name]
        self.concrete = (re.compile(r'(?<![\w:])(?P<global>::)?(?P<type>' +
            '|'.join(re.escape(name) for name in sorted(concrete, key=lambda value: (-len(value), value))) + r')(?!\w)')
            if concrete else None)

    def resolve(self, spelling: str, context: str = "", active: tuple[str, ...] = ()) -> str:
        """Resolve indexed aliases/declarations; never infer types from source text."""
        spelling = canonical(spelling)
        if self.concrete and '<' in spelling and '::' in spelling and spelling in self.declarations and spelling not in self.aliases:
            return spelling
        parts = context.split("::") if context else []

        def replace(match: re.Match) -> str:
            prefix, token = match.group('const') or '', match.group('name') or match.group()
            candidates = ["::".join((*parts[:size], token)) for size in range(len(parts), -1, -1)]
            alias = next((name for name in candidates if name in self.aliases or name in self.declarations), None)
            if alias is None:
                return prefix + token
            if alias not in self.aliases:
                return prefix + alias
            if self.aliases[alias] in (token, alias):
                return prefix + self.aliases[alias]
            if alias in active:
                raise ValueError("Cyclic indexed type aliases: " + " -> ".join((*active, alias)))
            resolved = self.resolve(self.aliases[alias], alias.rpartition("::")[0], (*active, alias))
            return (constant_pointer(resolved) if prefix else None) or prefix + resolved

        protected = []
        if self.concrete:
            def protect(match):
                protected.append(match.group())
                return '\x01' + str(len(protected) - 1) + '\x02'
            spelling = self.concrete.sub(protect, spelling)
        result = QUALIFIED.sub(replace, spelling)
        for position, native in enumerate(protected):
            result = result.replace('\x01' + str(position) + '\x02', native)
        return result


def normalize_index_types(index: dict) -> dict:
    # Work on a copy. Raw Clang declarations remain an immutable audit input.
    import copy
    normalized = copy.deepcopy(index)
    templates = {row['qualified_name'] for row in index['records'] if row.get('template')}
    def dependent(name):
        return any(name == prefix or name.startswith(prefix + '::') for prefix in templates)
    # Aliases inside uninstantiated templates are dependent expressions, not
    # concrete C++ types. Keep their raw audit records and let template policy
    # exclude them; lexical substitution cannot resolve template parameters.
    names = TypeNames([alias for alias in index.get("aliases", []) if not dependent(alias['name'])],
                      [row['qualified_name'] for row in index['records']] + [row['name'] for row in index.get('enums', [])])

    def method_types(method: dict, context: str, spellings=None):
        # A compiler-observed canonical result already resolves using directives
        # at the declaration point. Later declarations must not rebind it.
        method["result"] = (canonical(method['canonical_result']) if method.get('canonical_result') is not None
                            else names.resolve(apply_spelling(method["result"], spellings), context))
        for parameter in method["parameters"]:
            parameter["type"] = names.resolve(apply_spelling(parameter["type"], spellings), context)
            # Top-level const on a pointer passed by value is not part of the
            # function's parameter type. Preserve pointee const and references.
            parameter["type"] = re.sub(r'(\*)\s*const\s*$', r'\1', parameter["type"])

    for record in normalized["records"]:
        context = record["qualified_name"]
        if dependent(context):
            continue
        record["bases"] = [names.resolve(base, context) for base in record.get("bases", [])]
        record['storage_bases'] = [names.resolve(base, context) for base in record.get('storage_bases', [])]
        for item in [*record.get('field_declarations', []), *record.get('storage_fields', [])]:
            item['type'] = (canonical(item['canonical_type']) if item.get('canonical_type') is not None
                            else names.resolve(apply_spelling(item['type'], record.get('type_spellings')), context))
        for method in record["methods"]:
            method_types(method, context, record.get('type_spellings'))
    for scope in normalized.get("scopes", []):
        for method in scope["methods"]:
            method_types(method, scope["name"])
    for alias in normalized.get("aliases", []):
        if not dependent(alias['name']):
            alias["type"] = names.resolve(alias["type"], alias["name"].rpartition("::")[0])
    for enum in normalized.get("enums", []):
        if enum.get("fixed_underlying_type"):
            enum["fixed_underlying_type"] = names.resolve(enum["fixed_underlying_type"], enum["name"].rpartition("::")[0])
    return normalized

"""Give nested records and concrete templates an internal SWIG native alias.

The managed name is still the qualified OCCT identity flattened by emit.identifier.
These internal C++ aliases are implementation details, never declaration-ledger
entries. They avoid treating a class scope as a C++ namespace in the SWIG input.
"""
import hashlib
import re


def alias(name: str) -> str:
    return 'OCCTNested_' + hashlib.sha256(name.encode('utf-8')).hexdigest()[:24]


def concrete_alias(name: str) -> str:
    return 'OCCTConcrete_' + hashlib.sha256(name.encode('utf-8')).hexdigest()[:24]


def native_alias(record) -> str:
    if record.persistent_template and '<' in record.qualified_name:
        return 'OCCTPersistent_' + hashlib.sha256(record.qualified_name.encode('utf-8')).hexdigest()[:24]
    return concrete_alias(record.qualified_name) if record.concrete_template else alias(record.qualified_name)


def lower(lines: list[str], records: dict, headers: list[str]) -> str:
    aliases = {name: native_alias(row) for name, row in records.items()
               if ((row.nested and row.nested_public) or row.concrete_template or row.persistent_template and '<' in name)
               and not row.template and row.header in headers}
    collision = set(aliases.values()) & records.keys()
    if collision or len(set(aliases.values())) != len(aliases):
        raise ValueError('Internal nested-record native alias collision: ' + ', '.join(sorted(collision)))
    text = '\n'.join(lines) + '\n'
    # Longest identity first preserves a deeply nested type's own alias. A
    # following ::member is valid through the alias and must also be lowered.
    if aliases:
        pattern = re.compile(r'(?<![\w:])(?P<global>::)?(?P<type>' + '|'.join(re.escape(name) for name in sorted(aliases, key=lambda value:(-len(value), value))) + r')(?!\w)')
        text = pattern.sub(lambda match: (match.group('global') or '') + aliases[match.group('type')], text)
    # Insert native RHS identities only after lowering; never rewrite an alias
    # declaration to refer to itself. All native headers precede this marker.
    declarations = '\n'.join('using ' + target + ' = ::' + name + ';' for name, target in sorted(aliases.items()))
    return text.replace('// OCCTWRAPPER_NESTED_NATIVE_ALIASES', declarations)

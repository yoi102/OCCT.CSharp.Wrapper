"""D179 batch 6: compiler identities of declaration spellings that need no guess.

A public declaration can name its types with a spelling that only the compiler can
resolve: a dependent member of an instance ("typename BVH::ArrayType<float, 3>::Type"),
a private or inherited member alias ("RawReturn", "ReadStreamList"), an alias inside a
template argument list ("NCollection_Vec3<size_t>") or omitted default arguments
("math_VectorBase<>"). For each such record one probe class derives from it, names the
spelling there, and the frozen production Clang prints the desugared type. A spelling
Clang rejects keeps its original text and reason.

The recorded declarations are not rewritten: the result is kept beside them in
``type_spellings`` and is applied with the other compiler aliases by type_names.
"""
from __future__ import annotations

from pathlib import Path
import re
import subprocess

from .model import sha256, write_json

PARTS = re.compile(r'((?:(?:const|volatile)\s+)*)(.+?)((?:\s*(?:[&*]|\bconst\b|\bvolatile\b))*)')
NAME = re.compile(r'[A-Za-z_]\w*')
# The same conservative type-id grammar as alias targets.
CORE = re.compile(r'(?:typename\s+)?[A-Za-z_][\w:<>, *&]*')
# Clang prints omitted defaults as nothing; a wrong entry cannot compile against the native declaration.
DEFAULTED = {'math_VectorBase<>': 'math_VectorBase<double>'}
BOX = re.compile(r'(?:struct\s+)?OCCTSpellingBox<(.*)>')
RESULT = re.compile(r'[A-Za-z_][\w:<>, *&()-]*')


def split(spelling: str) -> tuple[str, str, str]:
    """cv prefix, type core, pointer/reference suffix."""
    return PARTS.fullmatch(spelling.strip()).groups()


def apply(spelling: str, spellings: dict[str, str] | None) -> str:
    if not spellings or not spelling or not spelling.strip():
        return spelling
    prefix, core, suffix = split(spelling)
    target = spellings.get(core)
    if target is None:
        return spelling
    if '&' in target and suffix.strip():
        return spelling  # A reference alias with further marks needs reference collapsing.
    return prefix + target + suffix


def declared(record: dict):
    """Public declarations whose type names bindings use."""
    for method in record.get('methods', []):
        if method.get('access', 'public') == 'public' and not method.get('template'):
            yield method.get('canonical_result') or method.get('result')
            for parameter in method.get('parameters', []):
                yield parameter['type']
    for field in [*record.get('field_declarations', []), *record.get('storage_fields', [])]:
        if not field.get('canonical_type'):
            yield re.sub(r'\[[^\]]*\]', '', field['type'])


def unresolved(record: dict, names, known: set[str], primitives: set[str]) -> set[str]:
    result = set()
    for spelling in declared(record):
        if not spelling or '(' in spelling:
            continue
        core = split(spelling)[1]
        if core in (record.get('type_spellings') or {}) or not CORE.fullmatch(core) or core == 'PostfixProxy':  # Its policy returns the element.
            continue
        value = names.resolve(core, record['qualified_name'])
        if (value.startswith('typename ') or '<>' in value or '<' in value and re.search(r'[<, ](?:std::)?size_t\b', value)
                or NAME.fullmatch(value) and value not in known and value not in primitives
                or re.search(r'>\s*::', value) and value not in known):
            result.add(core)
    return result


def source(include: str, rows: list[tuple[dict, list[str]]], outer=frozenset()) -> tuple[str, dict[int, tuple], dict[str, tuple]]:
    """Probe text, the lines that belong to one spelling, and the alias of each spelling."""
    # A box instance prints its canonical argument; a plain alias prints the name as written.
    lines, owners, aliases = [f'#include <{include}>', 'template <class T> struct OCCTSpellingBox {};'], {}, {}
    for number, (record, cores) in enumerate(rows):
        lines.append(f'struct OCCTSpellingOwner_{number} : ::{record["qualified_name"]} {{')
        for position, core in enumerate(cores):
            # A member class also sees the names its enclosing class inherits.
            scope = '::' + record['qualified_name'].rpartition('::')[0] + '::' if (record['qualified_name'], core) in outer else ''
            lines.append(f'  using T{position} = {scope}{core};')
            owners[len(lines)] = (record['qualified_name'], core)
        lines.append('};')
        for position, core in enumerate(cores):
            name = f'OCCTSpelling_{number}_{position}'
            lines.append(f'using {name} = OCCTSpellingBox<OCCTSpellingOwner_{number}::T{position}>;')
            owners[len(lines)] = (record['qualified_name'], core)
            aliases[name] = (record['qualified_name'], core)
    return '\n'.join(lines) + '\n', owners, aliases


def probe(records: list[dict], names, known: set[str], primitives: set[str], headers: dict, clang: str,
          flags_by_toolkit: dict, output: Path) -> list[dict]:
    """Attach ``type_spellings`` to the given index records; returns the evidence rows."""
    from .concrete_templates import roots
    by_header: dict[str, list] = {}
    for record in records:
        cores = sorted(unresolved(record, names, known, primitives))
        if cores and record['header'] in headers:
            by_header.setdefault(record['header'], []).append((record, cores))
    evidence = []
    for number, include in enumerate(sorted(by_header)):
        directory = output / str(number)
        directory.mkdir(parents=True, exist_ok=False)
        rows = sorted(by_header[include], key=lambda item: item[0]['qualified_name'])
        rejected: set[tuple] = set()
        outer: set[tuple] = set()
        for attempt in range(4):
            kept = [(record, [core for core in cores if (record['qualified_name'], core) not in rejected]) for record, cores in rows]
            kept = [item for item in kept if item[1]]
            if not kept:
                break
            text, owners, aliases = source(include, kept, outer)
            path, ast, diagnostics = directory / f'spellings-{attempt}.cxx', directory / f'ast-{attempt}.jsons', directory / f'diagnostics-{attempt}.log'
            path.write_text(text, encoding='utf-8')
            command = [clang, *flags_by_toolkit[headers[include].toolkit], '-fsyntax-only', '-fno-color-diagnostics', '-ferror-limit=0',
                       '-fno-access-control', '-Xclang', '-ast-dump=json', '-Xclang', '-ast-dump-filter=OCCTSpelling_', str(path)]
            with ast.open('wb') as stdout, diagnostics.open('wb') as stderr:
                process = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
            messages = diagnostics.read_text(encoding='utf-8', errors='replace')
            write_json(directory / f'command-{attempt}.json', {'command': command, 'exit_code': process.returncode,
                       'source_sha256': sha256(path), 'ast_sha256': sha256(ast), 'diagnostics_sha256': sha256(diagnostics)})
            if not process.returncode:
                values = {}
                for node in roots(ast.read_text(encoding='utf-8')):
                    if node.get('kind') == 'TypeAliasDecl' and node.get('name') in aliases and not node.get('isInvalid'):
                        match = BOX.fullmatch(node['type'].get('desugaredQualType') or '')
                        value = match.group(1).strip() if match else None
                        if value and RESULT.fullmatch(value) and not value.startswith('typename '):
                            values[aliases[node['name']]] = value
                for record, cores in kept:
                    found = {core: DEFAULTED.get(values[record['qualified_name'], core], values[record['qualified_name'], core])
                             for core in cores if (record['qualified_name'], core) in values}
                    found = {core: value for core, value in found.items() if core != value}
                    # None: asked once, no other identity; the spelling keeps its text and reason.
                    record['type_spellings'] = {**(record.get('type_spellings') or {}), **{core: found.get(core) for core in cores}}
                    evidence += [{'record': record['qualified_name'], 'spelling': core, 'type': found.get(core), 'header': include,
                                  'directory': str(directory)} for core in cores]
                break
            lines = {int(value) for value in re.findall(re.escape(path.name) + r':(\d+):\d+: error:', messages)}
            failed = {owners[line] for line in lines if line in owners}
            if not failed:
                failed = {(record['qualified_name'], core) for record, cores in kept for core in cores}
            retry = {item for item in failed if item not in outer and NAME.fullmatch(item[1]) and re.fullmatch(r'\w+(?:::\w+)+', item[0])}
            outer |= retry
            rejected |= failed - retry
        for record, _ in rows:
            failed = [core for name, core in rejected if name == record['qualified_name']]
            if failed:
                record['type_spellings'] = {**{core: None for core in failed}, **(record.get('type_spellings') or {})}
        evidence += [{'record': name, 'spelling': core, 'type': None, 'header': include, 'directory': str(directory)}
                     for name, core in sorted(rejected)]
    return evidence

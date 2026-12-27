"""Explicit member-body qualification for reviewed concrete class identities.

An extern class instantiation supplies the complete declaration ledger without
forcing unrelated bodies. Every original public non-template member is then
explicitly instantiated; failures stay in the manifest and in the class ledger.
Ordinary use-site specializations are never an input to this protocol.
"""
from pathlib import Path
import re
import subprocess

from .model import read_json, write_json, sha256


def selected_types(config: dict) -> set[str]:
    names = config.get('concrete_template_member_types', [])
    if (not isinstance(names, list) or any(not isinstance(name, str) for name in names)
            or len(set(names)) != len(names)
            or not set(names).issubset(config.get('concrete_template_types', []))):
        raise ValueError('Member-body instantiation requires unique explicitly selected concrete types')
    return set(names)


def declarations(record: dict) -> list[dict]:
    result = []
    native = record['qualified_name']
    for method in record['methods']:
        if method.get('template') or method.get('deleted') or method.get('access', 'public') != 'public':
            continue
        if method.get('variadic') or method.get('abstract') or method.get('ref_qualifier'):
            raise ValueError('Member-body explicit instantiation requires a separate declaration rule: '+method['signature'])
        kind = method['kind']
        if kind not in ('CXXMethodDecl', 'CXXConstructorDecl', 'CXXConversionDecl'):
            raise ValueError('Unreviewed explicit member kind: '+kind)
        returned = '' if kind in ('CXXConstructorDecl', 'CXXConversionDecl') else method['result']+' '
        statement = ('template '+returned+native+'::'+method['name']+'('
                     + ','.join(parameter['type'] for parameter in method['parameters'])+')'
                     + (' const' if method.get('const') else '')+';')
        result.append({'signature': method['signature'], 'statement': statement})
    if len({row['signature'] for row in result}) != len(result):
        raise ValueError('Repeated member declaration in explicit body qualification')
    return result


def probe(record: dict, header: str, clang: str, flags: list[str], directory: Path,
          base_ast: Path, base_command: Path) -> tuple[list[str], Path]:
    rows = []
    directory.mkdir(exist_ok=False)
    prefix = '#include <'+header+'>\nextern template class '+record['qualified_name']+';\n'
    for position, declaration in enumerate(declarations(record)):
        source, log, receipt = (directory/(str(position)+suffix) for suffix in ('.cxx', '.log', '.command.json'))
        source.write_text(prefix+declaration['statement']+'\n', encoding='utf-8')
        command = [clang, *flags, '-fsyntax-only', '-fno-color-diagnostics', str(source)]
        with log.open('wb') as output:
            process = subprocess.run(command, stdout=output, stderr=output, check=False)
        warnings = bool(re.search(r'\bwarning:', log.read_text(encoding='utf-8', errors='replace')))
        write_json(receipt, {'command': command, 'exit_code': process.returncode, 'cwd': str(Path.cwd()),
                             'source_sha256': sha256(source), 'diagnostics_sha256': sha256(log)})
        rows.append({**declaration, 'source': str(source.resolve()), 'source_sha256': sha256(source),
                     'log': str(log.resolve()), 'log_sha256': sha256(log),
                     'command_path': str(receipt.resolve()), 'command_sha256': sha256(receipt),
                     'exit_code': process.returncode, 'warnings': warnings,
                     'eligible': process.returncode == 0 and not warnings})
    manifest = directory/'manifest.json'
    write_json(manifest, {'type': record['qualified_name'], 'header': header,
                         'scope': 'Original public non-template member body eligibility, not SWIG/native/managed/runtime acceptance',
                         'base_ast': str(base_ast.resolve()), 'base_ast_sha256': sha256(base_ast),
                         'base_command': str(base_command.resolve()), 'base_command_sha256': sha256(base_command),
                         'members': rows})
    return [row['statement'] for row in rows if row['eligible']], manifest


def qualify(record: dict, header, proof: dict, extract) -> None:
    manifest_path = Path(proof['member_body_manifest'])
    if sha256(manifest_path) != proof['member_body_manifest_sha256']:
        raise ValueError('Concrete member-body manifest changed')
    manifest = read_json(manifest_path)
    base_ast, base_command = Path(manifest['base_ast']), Path(manifest['base_command'])
    if (manifest['type'] != record['qualified_name'] or manifest['header'] != header.include
            or sha256(base_ast) != manifest['base_ast_sha256']
            or sha256(base_command) != manifest['base_command_sha256']
            or read_json(base_command)['exit_code'] != 0
            or read_json(base_command)['ast_sha256'] != sha256(base_ast)):
        raise ValueError('Concrete member-body declaration evidence changed')
    original = extract(base_ast.read_text(encoding='utf-8'))['records'][0]
    expected = declarations(original)
    rows = manifest['members']
    if [{key: row[key] for key in ('signature', 'statement')} for row in rows] != expected:
        raise ValueError('Concrete member-body declaration ledger was changed or reduced')
    actual = {method['signature']: method for method in record['methods']}
    prefix = '#include <'+header.include+'>\nextern template class '+record['qualified_name']+';\n'
    for row in rows:
        source, log, receipt = (Path(row[key]) for key in ('source', 'log', 'command_path'))
        command = read_json(receipt)
        warning = bool(re.search(r'\bwarning:', log.read_text(encoding='utf-8', errors='replace')))
        eligible = command['exit_code'] == 0 and not warning
        if (sha256(source) != row['source_sha256'] or sha256(log) != row['log_sha256']
                or sha256(receipt) != row['command_sha256']
                or command['source_sha256'] != sha256(source) or command['diagnostics_sha256'] != sha256(log)
                or source.read_text(encoding='utf-8') != prefix+row['statement']+'\n'
                or row['exit_code'] != command['exit_code'] or row['warnings'] != warning or row['eligible'] != eligible
                or bool(actual[row['signature']]['definition_available']) != eligible):
            raise ValueError('Concrete member-body eligibility is not proven: '+row['signature'])

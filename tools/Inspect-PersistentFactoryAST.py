"""Index the two original persistent factory registries; never compile a wrapper.

Keep complete JSON ASTs because libclang omits implicit specialization children.
The resulting private records are observations, never public proxy admission.
"""
from pathlib import Path
import argparse
import gzip
import json
import os
import subprocess
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'generator'))
from occtwrap.model import read_json, write_json, sha256
from occtwrap.workspace_config import resolve_cache_root
from occtwrap.provenance import now, tool_environment
from occtwrap.clang_index import AstReader, canonical
from occtwrap.persistent_factories import record_type_names, self_parameter_type

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--inputs', type=Path, required=True)
parser.add_argument('--descriptor', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--replay', type=Path, help='Reuse these successful original AST bytes; no new compiler invocation')
args = parser.parse_args()
allowed = resolve_cache_root(workspace)
root = args.output.resolve()
if not workspace.is_relative_to(allowed) or not root.is_relative_to(allowed) or root == allowed:
    raise ValueError('Use a fresh isolated configured cache workspace')
root.mkdir(exist_ok=False)
state = {'status': 'in_progress', 'started_at': now(), 'scope': 'Original factory semantic ASTs only',
         'new_API_inputs': 0, 'SWIG': 'not_run', 'wrapper_compile_runtime_packages': 'not_run', 'batches': []}
write_json(root / 'checks.json', state)
try:
    index, config, discovery = [read_json(args.inputs / (name + '.json')) for name in ('index', 'config', 'discovery')]
    descriptor = read_json(args.descriptor)
    lock = read_json(workspace / 'versions/production/win-x64.lock.json')
    clang = descriptor['tools']['clang']['path']
    if (sha256(Path(clang)) != lock['identity']['tools']['clang']['sha256']
            or config['production_toolchain']['fingerprint'] != lock['fingerprint']):
        raise ValueError('Frozen factory index compiler changed')
    os.environ.update(tool_environment(descriptor))
    headers = {h['include']: h for h in discovery['headers']}
    selected = {h['include'] for h in discovery['headers']
                if h['package'] in ('StdObjMgt', 'StdLPersistent', 'StdPersistent', 'StdObject')}
    for name in selected:
        if sha256(Path(headers[name]['path'])) != headers[name]['sha256']:
            raise ValueError('Original factory declaration header changed: ' + name)
    for toolkit, name in [('TKStdL', 'StdLPersistent'), ('TKStd', 'StdPersistent')]:
        directory = root / toolkit
        directory.mkdir()
        source = Path(headers[name + '.hxx']['path']).with_suffix('.cxx')
        if not source.is_file():
            raise ValueError('Original factory source is missing: ' + str(source))
        command = [clang, *index['toolkit_flags'][toolkit], '-fsyntax-only', '-fno-color-diagnostics',
                   '-Xclang', '-ast-dump=json', str(source)]
        ast = directory / 'ast.json.gz'
        started = now()
        if args.replay:
            previous = read_json(args.replay / toolkit / 'command.json')
            ast = args.replay / toolkit / previous['ast']
            if (previous['exit_code'] != 0 or previous['command'] != command
                    or sha256(ast) != previous['ast_sha256'] or sha256(source) != previous['source_sha256']):
                raise ValueError('Original factory AST replay inputs changed')
            exit_code = 0
        else:
            with ast.open('xb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, compresslevel=1, mtime=0) as compressed, (directory / 'diagnostics.log').open('xb') as stderr:
                with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=stderr) as process:
                    try:
                        for block in iter(lambda: process.stdout.read(1024 * 1024), b''):
                            compressed.write(block)
                        process.wait()
                    except BaseException:
                        process.kill()
                        process.wait()
                        raise
            exit_code = process.returncode
        command_receipt = {'command': command, 'source': str(source), 'source_sha256': sha256(source),
                           'exit_code': exit_code, 'started_at': started, 'finished_at': now(),
                           'ast': str(ast), 'ast_sha256': sha256(ast), 'working_directory': str(workspace),
                           'new_compiler_invocations': 0 if args.replay else 1}
        write_json(directory / 'command.json', command_receipt)
        if exit_code:
            raise ValueError('Original factory indexing failed: ' + toolkit)
        with gzip.open(ast, 'rt', encoding='utf-8') as stream:
            tree = json.load(stream)
        reader = AstReader({}, instance_literals=True)
        reader.prepare_locations(tree)
        actual_names = record_type_names(tree)
        observations, factories = [], []
        stack = [(tree, (), None, None)]
        while stack:
            node, scope, parent, access = stack.pop()
            kind, node_name = node.get('kind'), node.get('name')
            following = scope
            if kind == 'NamespaceDecl' and node_name:
                following = (*scope, node_name)
            if kind in ('CXXRecordDecl', 'ClassTemplateSpecializationDecl') and node_name and node.get('completeDefinition'):
                arguments = [child.get('type', {}).get('qualType', str(child.get('value', '<unmeasured>')))
                             for child in node.get('inner', []) if child.get('kind') == 'TemplateArgument']
                spelling = node_name + ('<' + ', '.join(canonical(a) for a in arguments) + '>' if arguments else '')
                following = (*scope, spelling)
                if node['id'] in actual_names:
                    following = (actual_names[node['id']],)
                elif kind == 'ClassTemplateSpecializationDecl' and '<unmeasured>' in spelling:
                    actual_self = self_parameter_type(node)
                    if actual_self:
                        following = (*scope, actual_self)
                path = reader.source_file(node, None)
                if path and Path(path).name in selected:
                    body = {**node, 'inner': [child for child in node.get('inner', [])
                                            if child.get('kind') not in ('CXXRecordDecl', 'ClassTemplateDecl', 'ClassTemplateSpecializationDecl')]}
                    observations.append({'identity': '::'.join(following), 'kind': kind, 'source': path,
                                         'source_sha256': sha256(Path(path)), 'lexical_access_in_parent': access,
                                         'parent_id': parent, 'template_arguments': arguments,
                                         'template_instantiation_pattern': node.get('TemplateInstantiationPattern'),
                                         'actual_RecordType_identity': actual_names.get(node['id']),
                                         'actual_self_parameter_type': self_parameter_type(node) if kind == 'ClassTemplateSpecializationDecl' else None,
                                         'bases': node.get('bases', []), 'node': body})
            if kind == 'CXXMethodDecl' and node_name == 'Instantiate':
                arguments = [child.get('type') for child in node.get('inner', []) if child.get('kind') == 'TemplateArgument']
                if arguments:
                    factories.append({'owner': '::'.join(scope), 'template_arguments': arguments, 'node': node})
            member_access = ('public' if node.get('tagUsed') == 'struct' else 'private') if kind in ('CXXRecordDecl', 'ClassTemplateSpecializationDecl') else None
            children = []
            for child in node.get('inner', []):
                if child.get('kind') == 'AccessSpecDecl':
                    member_access = child['access']
                children.append((child, following, node.get('id', parent), member_access))
            stack.extend(reversed(children))
        write_json(directory / 'observations.json', {'records': observations, 'factories': factories})
        state['batches'].append({'toolkit': toolkit, 'records': len(observations), 'factory_specializations': len(factories),
                                 'command': {'path': str(directory / 'command.json'), 'sha256': sha256(directory / 'command.json')},
                                 'observations': {'path': str(directory / 'observations.json'), 'sha256': sha256(directory / 'observations.json')}})
        write_json(root / 'checks.json', state)
        del tree
    state.update(status='passed_original_factory_AST_observations_only', semantic_batches=0 if args.replay else 2,
                 selected_headers=sorted(selected), wrapper_objects_or_binaries=0)
except BaseException as error:
    state.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    raise
finally:
    state['finished_at'] = now()
    write_json(root / 'checks.json', state)
print({'status': state['status'], 'batches': [{k: row[k] for k in ('toolkit', 'records', 'factory_specializations')} for row in state['batches']]})

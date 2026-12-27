from pathlib import Path
from unittest.mock import patch
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.filtered_methods import replay
from occtwrap.model import read_json, write_json, sha256


class FilteredMethods(unittest.TestCase):
    def fixture(self, root):
        header = root/'Owner.hxx'
        header.write_text('static const char* get_type_name() { return "Owner"; }')
        clang = Path(__file__).resolve()
        bindings = root/'bindings'
        commands = bindings/'translation-units/one'
        commands.mkdir(parents=True)
        source = commands/'index.cxx'
        source.write_text('#include "Owner.hxx"')
        command = [str(clang), '-fsyntax-only', '-Xclang', '-ast-dump=json', str(source)]
        original = commands/'command.json'
        write_json(original, {'exit_code': 0, 'command': command,
                              'headers': [{'include': header.name, 'path': str(header), 'sha256': sha256(header)}]})
        node = {'kind': 'CXXMethodDecl', 'name': 'get_type_name', 'mangledName': '?NameOwner',
                'storageClass': 'static', 'type': {'qualType': 'const char *()'},
                'loc': {'file': str(header), 'offset': 19},
                'range': {'begin': {'offset': 0}, 'end': {'offset': len(header.read_bytes())-1, 'tokLen': 1}},
                'inner': [{'kind': 'CompoundStmt', 'inner': [{'kind': 'ReturnStmt', 'inner': [
                    {'kind': 'ImplicitCastExpr', 'inner': [{'kind': 'StringLiteral', 'value': '"Owner"',
                                                         'type': {'qualType': 'const char[6]'}}]}]}]}]}
        reuse = root/'old'; reuse.mkdir()
        ast, diagnostics = reuse/'000.jsons', reuse/'000.log'
        ast.write_text(json.dumps(node)); diagnostics.write_text('')
        write_json(reuse/'000.command.json', {
            'command': [*command[:-1], '-Xclang', '-ast-dump-filter=get_type_name', command[-1]],
            'exit_code': 0, 'working_directory': str(root), 'ast': str(ast), 'ast_sha256': sha256(ast),
            'diagnostics': str(diagnostics), 'diagnostics_sha256': sha256(diagnostics),
            'original_command_sha256': sha256(original)})
        method = {'name': 'get_type_name', 'kind': 'CXXMethodDecl', 'static': True, 'result': 'const char *',
                  'native_symbol': '?NameOwner', 'signature': 'Owner::get_type_name()'}
        index = {'records': [{'header': 'Owner.hxx', 'methods': [method]}]}
        return index, bindings, clang, reuse, ast, header

    def test_exact_filtered_AST_can_be_reparsed_without_rerunning_clang(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            index, bindings, clang, reused, _, _ = self.fixture(root)
            with patch('occtwrap.filtered_methods.subprocess.run') as process:
                result = replay(index, bindings, clang, root, {}, root/'new', 'get_type_name', lambda m: True, reused)
                process.assert_not_called()
            self.assertEqual(1, result['symbols_reparsed'])
            self.assertEqual('Owner', index['records'][0]['methods'][0]['immutable_cstring_origin']['literal_ascii'])
            self.assertEqual('not_run_reparsed_exact_prior_AST', read_json(root/'new/000.command.json')['execution'])

    def test_changed_AST_header_or_command_is_rejected_without_starting_clang(self):
        for mutation in ('ast', 'header', 'command'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                index, bindings, clang, reused, ast, header = self.fixture(root)
                if mutation == 'ast': ast.write_text(ast.read_text()+' ')
                elif mutation == 'header': header.write_text('changed source')
                else:
                    command = read_json(reused/'000.command.json')
                    command['command'].insert(1, '-DCHANGED')
                    write_json(reused/'000.command.json', command)
                with patch('occtwrap.filtered_methods.subprocess.run') as process:
                    with self.assertRaises(ValueError):
                        replay(index, bindings, clang, root, {}, root/'new', 'get_type_name', lambda m: True, reused)
                    process.assert_not_called()


if __name__ == '__main__': unittest.main()

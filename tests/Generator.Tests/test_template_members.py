from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Header, sha256, write_json, read_json
from occtwrap.template_members import declarations, selected_types, qualify


class TemplateMembers(unittest.TestCase):
    def test_explicit_member_selection_is_a_closed_subset(self):
        base = {'concrete_template_types': ['Vec<unsigned int>'],
                'concrete_template_member_types': ['Vec<unsigned int>']}
        self.assertEqual({'Vec<unsigned int>'}, selected_types(base))
        for names in ('Vec<unsigned int>', ['Other<int>'], ['Vec<unsigned int>']*2, [False]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                selected_types({**base, 'concrete_template_member_types': names})

    def test_exact_overloads_constructor_and_conversion_keep_native_syntax(self):
        def member(kind, name, result='', parameters=(), constant=False, **extra):
            return {'kind': kind, 'name': name, 'result': result, 'parameters': [{'type': p} for p in parameters],
                    'signature': name+str(parameters)+str(constant), 'const': constant, **extra}
        record = {'qualified_name': 'Vec<unsigned int>', 'methods': [
            member('CXXConstructorDecl', 'Vec', parameters=('const unsigned int',)),
            member('CXXMethodDecl', 'x', 'unsigned int', constant=True),
            member('CXXMethodDecl', 'x', 'unsigned int &'),
            member('CXXConversionDecl', 'operator const unsigned int *', constant=True),
            member('CXXMethodDecl', 'operator+=', 'Vec<unsigned int> &', ('const Vec<unsigned int> &',)),
            member('CXXConstructorDecl', 'Vec', parameters=('const Vec<T> &',), template=True)]}
        self.assertEqual([
            'template Vec<unsigned int>::Vec(const unsigned int);',
            'template unsigned int Vec<unsigned int>::x() const;',
            'template unsigned int & Vec<unsigned int>::x();',
            'template Vec<unsigned int>::operator const unsigned int *() const;',
            'template Vec<unsigned int> & Vec<unsigned int>::operator+=(const Vec<unsigned int> &);'],
            [row['statement'] for row in declarations(record)])

    def fixture(self, root):
        original = {'qualified_name': 'Vec<unsigned int>', 'methods': [
            {'signature': 'Vec<unsigned int>::x() const', 'kind': 'CXXMethodDecl', 'name': 'x',
             'result': 'unsigned int', 'parameters': [], 'const': True, 'definition_available': False}]}
        header = root/'Vec.hxx'; header.write_text('template<class T> class Vec;\n')
        ast = root/'base.ast'; ast.write_text('actual-declaration-placeholder')
        base_command = root/'base.command.json'; write_json(base_command, {'exit_code': 0, 'ast_sha256': sha256(ast)})
        row = declarations(original)[0]
        source = root/'member.cxx'
        source.write_text('#include <Vec.hxx>\nextern template class Vec<unsigned int>;\n'+row['statement']+'\n')
        log = root/'member.log'; log.write_text('')
        command = root/'member.command.json'
        write_json(command, {'exit_code': 0, 'source_sha256': sha256(source), 'diagnostics_sha256': sha256(log)})
        row.update(source=str(source), source_sha256=sha256(source), log=str(log), log_sha256=sha256(log),
                   command_path=str(command), command_sha256=sha256(command), exit_code=0, warnings=False, eligible=True)
        manifest = root/'manifest.json'
        write_json(manifest, {'type': original['qualified_name'], 'header': 'Vec.hxx', 'base_ast': str(ast),
                             'base_ast_sha256': sha256(ast), 'base_command': str(base_command),
                             'base_command_sha256': sha256(base_command), 'members': [row]})
        actual = deepcopy(original); actual['methods'][0]['definition_available'] = True
        return original, actual, Header(str(header), 'Vec.hxx', 'TKernel', 'Vec', 'Foundation', sha256(header)), manifest

    def test_body_status_is_bound_to_full_declarations_sources_diagnostics_and_receipts(self):
        for change in (None, 'omit', 'body', 'source', 'log', 'ast', 'signature', 'status', 'warning'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                original, actual, header, path = self.fixture(Path(tmp))
                manifest = read_json(path); row = manifest['members'][0]
                if change == 'omit': manifest['members'] = []
                elif change == 'body': actual['methods'][0]['definition_available'] = False
                elif change in ('source', 'log'): Path(row[change]).write_text('changed')
                elif change == 'ast': Path(manifest['base_ast']).write_text('changed')
                elif change == 'signature': row['signature'] = 'other'
                elif change == 'status': row['exit_code'] = 1
                elif change == 'warning': row['warnings'] = True
                write_json(path, manifest)
                proof = {'member_body_manifest': str(path), 'member_body_manifest_sha256': sha256(path)}
                run = lambda: qualify(actual, header, proof, lambda raw: {'records': [original]})
                if change is None: run()
                else:
                    with self.assertRaises(ValueError): run()


if __name__ == '__main__': unittest.main()

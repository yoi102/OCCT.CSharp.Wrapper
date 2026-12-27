from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.clang_index import AstReader
from occtwrap.immutable_strings import qualify
from occtwrap.model import Method, Record, sha256
from occtwrap.policy import Policy
from occtwrap.emit import _forward, _namespace


class ImmutableStrings(unittest.TestCase):
    def test_compile_time_assertions_are_allowed_but_static_initialization_is_not(self):
        with tempfile.TemporaryDirectory() as directory:
            _, node = self.fixture(Path(directory))
            before = {'kind': 'DeclStmt', 'inner': [{'kind': 'StaticAssertDecl', 'inner': [{'kind': 'ConstantExpr'}]}]}
            node['inner'][0]['inner'].insert(0, before)
            node['inner'][0]['inner'].insert(1, {'kind': 'NullStmt'})
            self.assertIsNotNone(self.read(node).immutable_cstring_origin)
            node['inner'][0]['inner'][1]['inner'] = [{'kind': 'CallExpr'}]
            self.assertIsNone(self.read(node).immutable_cstring_origin)
            node['inner'][0]['inner'][1].pop('inner')
            before['inner'][0]['kind'] = 'VarDecl'
            self.assertIsNone(self.read(node).immutable_cstring_origin)

    def fixture(self, directory):
        path = directory/'Owner.hxx'
        path.write_text('static const char* Name() { return "Owner"; }')
        node = {'kind': 'CXXMethodDecl', 'name': 'Name', 'mangledName': '?Name@Owner', 'storageClass': 'static',
                'type': {'qualType': 'const char *()'}, 'loc': {'file': str(path), 'offset': 19},
                'range': {'begin': {'offset': 0}, 'end': {'offset': len(path.read_bytes())-1, 'tokLen': 1}},
                'inner': [{'kind': 'CompoundStmt', 'inner': [{'kind': 'ReturnStmt', 'inner': [
                    {'kind': 'ImplicitCastExpr', 'castKind': 'ArrayToPointerDecay', 'inner': [
                        {'kind': 'StringLiteral', 'value': '"Owner"', 'type': {'qualType': 'const char[6]'}}]}]}]}]}
        return path, node

    def read(self, node):
        reader = AstReader({})
        reader.prepare_locations(node)
        return reader.method(node, 'public', 'Owner')

    def test_only_static_literal_body_gets_independent_UTF8_copy_and_original_call(self):
        with tempfile.TemporaryDirectory() as directory:
            path, node = self.fixture(Path(directory))
            method = self.read(node)
            self.assertEqual('Owner', method.immutable_cstring_origin['literal_ascii'])
            owner = Record('Owner', 'Owner', path.name, 'Foundation', methods=[method])
            config = {'rid': 'win-x64', 'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'},
                      'immutable_cstring_returns': True}
            index = {'records': [owner.json()]}
            discovery = {'headers': [{'include': path.name, 'path': str(path), 'sha256': sha256(path)}]}
            before = deepcopy(index)
            policy = Policy(config, [owner], [])
            self.assertIsNotNone(policy.method(owner, method).reason)
            policy.immutable_cstrings = qualify(index, discovery, config)
            binding = policy.method(owner, method)
            self.assertIsNone(binding.reason)
            self.assertEqual('std::string', binding.result)
            self.assertIn('return std::string(Owner::Name());', _forward(owner, binding, [], 'Name'))
            code = '\n'.join(_namespace({'name': 'Owner', 'module': 'Foundation'}, [binding], []))
            self.assertIn('std::string', code)
            self.assertEqual(before, index)

    def test_dynamic_null_wide_escaped_side_effect_and_instance_bodies_stay_unmapped(self):
        for mutation in ('dynamic', 'null', 'wide', 'escaped', 'side-effect', 'instance', 'missing-symbol'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                _, node = self.fixture(Path(directory))
                body = node['inner'][0]
                literal = body['inner'][0]['inner'][0]['inner'][0]
                if mutation == 'dynamic': literal.update(kind='DeclRefExpr')
                elif mutation == 'null': literal.update(kind='CXXNullPtrLiteralExpr')
                elif mutation == 'wide': literal['type']['qualType'] = 'const wchar_t[6]'
                elif mutation == 'escaped': literal['value'] = '"\\377"'
                elif mutation == 'side-effect': body['inner'].insert(0, {'kind': 'CallExpr'})
                elif mutation == 'instance': node.pop('storageClass')
                elif mutation == 'missing-symbol': node.pop('mangledName')
                self.assertIsNone(self.read(node).immutable_cstring_origin)

    def test_header_body_method_and_literal_drift_are_rejected(self):
        for mutation in ('header', 'body', 'symbol', 'instance', 'result', 'nonASCII'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                path, node = self.fixture(Path(directory))
                method = asdict(self.read(node))
                origin = method['immutable_cstring_origin']
                discovery = {'headers': [{'include': path.name, 'path': str(path), 'sha256': sha256(path)}]}
                if mutation == 'header': path.write_text('changed source')
                elif mutation == 'body': origin['body_sha256'] = '0'*64
                elif mutation == 'symbol': method['native_symbol'] = None
                elif mutation == 'instance': method['static'] = False
                elif mutation == 'result': method['result'] = 'void*'
                elif mutation == 'nonASCII': origin['literal_ascii'] = '汉'
                with self.assertRaises(ValueError):
                    qualify({'records': [{'methods': [method]}]}, discovery, {'immutable_cstring_returns': True})

    def test_literal_spelled_outside_discovered_headers_gets_no_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            path, node = self.fixture(Path(directory))
            method = asdict(self.read(node))
            discovery = {'headers': [{'include': 'Other.hxx', 'path': str(path), 'sha256': sha256(path)}]}
            self.assertEqual({}, qualify({'records': [{'methods': [method]}]}, discovery, {'immutable_cstring_returns': True}))


if __name__ == '__main__': unittest.main()

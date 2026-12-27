from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Header, Method, Record, sha256, read_json, write_json
from occtwrap.policy import Policy
from occtwrap.emit import _forward, binding_member
from occtwrap.unsigned_vector_abs import qualify


class UnsignedVectorAbs(unittest.TestCase):
    def fixture(self, root, element='unsigned int', dimension=2):
        name = f'NCollection_Vec{dimension}<{element}>'
        header = root/f'NCollection_Vec{dimension}.hxx'; header.write_text('locked upstream header fixture')
        log = root/'failure.log'
        promoted = element in ('bool', 'unsigned char')
        line = {2: 200, 3: 294, 4: 308}[dimension]
        log.write_text((''.join(f"{header}:{line}:{29+16*i}: warning: taking the absolute value of unsigned type 'const {element}' has no effect [-Wabsolute-value]\n"
                                for i in range(dimension))) if promoted else "NCollection_Vec2.hxx:200: error: call to 'abs' is ambiguous\n")
        method = {'name': 'cwiseAbs', 'kind': 'CXXMethodDecl', 'signature': name+'::cwiseAbs() const',
                  'result': name, 'parameters': [], 'const': True, 'access': 'public', 'native_symbol': '?original',
                  'definition_available': False, 'linkage': 'missing_native_definition'}
        failure = {'signature': method['signature'], 'eligible': False, 'exit_code': 0 if promoted else 1, 'warnings': promoted,
                   'log': str(log), 'log_sha256': sha256(log)}
        manifest = root/'manifest.json'; write_json(manifest, {'members': [failure]})
        shape = {'type': name, 'template': f'NCollection_Vec{dimension}', 'element': element, 'header': header.name,
                 'header_sha256': sha256(header), 'extent': dimension, 'field': 'v', 'semantics': 'trivial_owned_scalar_array'}
        rule = {key: shape[key] for key in ('type', 'element', 'header', 'header_sha256', 'extent', 'field')}
        rule.update(module='Foundation', signature=method['signature'])
        if promoted: rule['body_line'] = line
        record = {'qualified_name': name, 'module': 'Foundation', 'methods': [method],
                  'traits_measured': True, 'copyable': True, 'public_destructor': True, 'heap_deletable': True, 'nothrow_destructible': True,
                  'concrete_template': {'element': element, 'instantiation_mode': 'members', 'primary_header_path': str(header),
                    'member_body_manifest': str(manifest), 'member_body_manifest_sha256': sha256(manifest)}}
        return {'records': [record]}, {'headers': [Header(str(header), header.name, 'TKernel', 'NCollection', 'Foundation', sha256(header)).__dict__]}, {
            'rid': 'win-x64', 'enable_unsigned_vector_abs': True, 'inline_template_contracts': [shape]}, rule

    def qualified(self, index, discovery, config, rule):
        original_read = read_json
        def read(path):
            return {'win-x64': [rule]} if Path(path).name == 'unsigned-vector-abs.json' else original_read(path)
        with patch('occtwrap.unsigned_vector_abs.read_json', side_effect=read):
            return qualify(index, discovery, config)

    def test_equivalent_mapping_keeps_original_body_failure_and_owning_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            index, discovery, config, rule = self.fixture(Path(tmp)); before = deepcopy(index)
            self.assertEqual([], qualify(index, discovery, {**config, 'enable_unsigned_vector_abs': False}))
            result = self.qualified(index, discovery, config, rule)
            self.assertEqual(before, index)
            self.assertEqual('not_callable_original_instantiation_failed', result[0]['original_native_body'])
            record = Record('NCollection_Vec2', rule['type'], rule['header'], 'Foundation')
            method = Method('cwiseAbs', 'CXXMethodDecl', rule['type'], [], rule['signature'], const=True,
                            linkage='missing_native_definition')
            base = {'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}
            self.assertIsNotNone(Policy(base, [record], []).method(record, method).reason)
            policy = Policy({**base, 'qualified_semantic_adapters': {(rule['type'], rule['signature']): result[0]}}, [record], [])
            binding = policy.method(record, method)
            self.assertIsNone(binding.reason)
            native = _forward(record, binding, [], 'Adapter')
            self.assertIn('(*$self)', native)
            self.assertNotIn('->cwiseAbs(', native)
            row = binding_member('Foundation', rule['type'], 'Proxy', binding, 'native')
            self.assertEqual('semantic_adapter', row['kind'])
            self.assertEqual('not_callable_original_instantiation_failed', row['original_native_body'])

    def test_unproven_or_changed_source_storage_and_native_body_are_rejected(self):
        for kind in ('header', 'signed', 'extent', 'body', 'linkage', 'private', 'static', 'parameter', 'traits', 'heap', 'handle', 'manifest', 'diagnostic', 'success'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                index, discovery, config, rule = self.fixture(Path(tmp))
                record = index['records'][0]; method = record['methods'][0]
                if kind == 'header': Path(discovery['headers'][0]['path']).write_text('changed')
                elif kind == 'signed': record['concrete_template']['element'] = 'int'
                elif kind == 'extent': rule['extent'] = 3
                elif kind == 'body': method['definition_available'] = True
                elif kind == 'linkage': method['linkage'] = 'visible_definition'
                elif kind == 'private': method['access'] = 'private'
                elif kind == 'static': method['static'] = True
                elif kind == 'parameter': method['parameters'] = [{'type': 'int'}]
                elif kind == 'traits': record['nothrow_destructible'] = False
                elif kind == 'heap': record['heap_deletable'] = False
                elif kind == 'handle': record['transient'] = True
                elif kind == 'manifest': record['concrete_template']['member_body_manifest_sha256'] = '0'*64
                elif kind == 'diagnostic': Path(tmp, 'failure.log').write_text('unrelated error')
                elif kind == 'success':
                    path = Path(tmp, 'manifest.json'); manifest = read_json(path); manifest['members'][0]['exit_code'] = 0
                    write_json(path, manifest); record['concrete_template']['member_body_manifest_sha256'] = sha256(path)
                with self.assertRaises(ValueError): self.qualified(index, discovery, config, rule)

    def test_all_unsigned_scalar_dimensions_keep_their_distinct_original_body_status(self):
        for element in ('bool', 'unsigned char', 'unsigned long long'):
            for dimension in (2, 3, 4):
                with self.subTest(element=element, dimension=dimension), tempfile.TemporaryDirectory() as tmp:
                    index, discovery, config, rule = self.fixture(Path(tmp), element, dimension)
                    before = deepcopy(index)
                    result = self.qualified(index, discovery, config, rule)
                    self.assertEqual(before, index)
                    self.assertEqual('callable_original_instantiation_warned_not_admitted' if element != 'unsigned long long'
                                     else 'not_callable_original_instantiation_failed', result[0]['original_native_body'])
                    self.assertEqual(dimension, result[0]['extent'])
                    self.assertEqual('unsigned_component_absolute_value_is_identity', result[0]['mapping'])

    def test_promoted_abs_does_not_accept_unrelated_changed_or_missing_diagnostics(self):
        for kind in ('message', 'line', 'path', 'count', 'extra-warning', 'error', 'exit', 'warning-flag'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                index, discovery, config, rule = self.fixture(root, 'unsigned char', 4)
                log = root/'failure.log'; text = log.read_text()
                if kind == 'message': text = text.replace('has no effect', 'unexpected operation')
                elif kind == 'line': text = text.replace(':308:', ':309:')
                elif kind == 'path': text = text.replace(str(root/'NCollection_Vec4.hxx'), str(root/'Other.hxx'))
                elif kind == 'count': text = '\n'.join(text.splitlines()[:-1])+'\n'
                elif kind == 'extra-warning': text += 'unparsed warning: unrelated compiler warning\n'
                elif kind == 'error': text += 'error: unrelated failure\n'
                log.write_text(text)
                manifest_path = root/'manifest.json'; manifest = read_json(manifest_path)
                manifest['members'][0]['log_sha256'] = sha256(log)
                if kind == 'exit': manifest['members'][0]['exit_code'] = 1
                if kind == 'warning-flag': manifest['members'][0]['warnings'] = False
                write_json(manifest_path, manifest)
                index['records'][0]['concrete_template']['member_body_manifest_sha256'] = sha256(manifest_path)
                with self.assertRaises(ValueError): self.qualified(index, discovery, config, rule)


if __name__ == '__main__': unittest.main()

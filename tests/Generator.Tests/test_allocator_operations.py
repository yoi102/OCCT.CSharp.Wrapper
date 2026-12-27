from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'generator'))
from occtwrap import allocator_storage, allocator_operations as ops
from occtwrap.model import Record, Method, Parameter, Field, read_json
from occtwrap.policy import Policy
from occtwrap.emit import emit
from occtwrap.member_evidence import variants


class AllocatorOperations(unittest.TestCase):
    def fixture(self, root):
        storage = read_json(ROOT/'generator/config/allocator-storage.json')
        operations = {r['type']: r for r in read_json(ROOT/'generator/config/allocator-operations.json')['types']}
        records = [Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation')]
        headers, hashes = [], {}
        for row in storage['types']:
            name = row['type']
            for source in row['sources']:
                path = root/source['file']
                path.write_text(source['file'])
                hashes[str(path)] = source['sha256']
            headers.append({'include': name+'.hxx', 'path': str(root/(name+'.hxx')), 'sha256': row['sources'][0]['sha256'],
                            'toolkit': 'TKernel', 'module': 'Foundation', 'package': 'NCollection'})
            records.append(Record(name, name, name+'.hxx', 'Foundation',
                bases=['Standard_Transient' if name == 'NCollection_BaseAllocator' else 'NCollection_BaseAllocator'],
                storage_fields=[Field(f['name'], f['type'], canonical_type=f['type']) for f in row['fields']],
                methods=[Method(**{**m, 'parameters': [Parameter('arg'+str(i), t) for i, t in enumerate(m['parameters'])],
                                    'linkage': 'virtual_dispatch'}) for m in operations[name]['methods']]))
        config = read_json(ROOT/'generator/config/production.json')
        config.update(concrete_template_types=[], concrete_template_member_types=[], type_owner_overrides={},
                      exact_native_type_queries=False,  # Synthetic root header; see test_native_type_queries.
                      modules=[m for m in config['modules'] if m['name'] == 'Foundation'])
        config.pop('required_surface')
        (root/'FILES.cmake').write_text('set(OCCT_NCollection_FILES '+' '.join(h['include'] for h in headers)+')\n')
        return records, config, {'modules': config['modules'], 'headers': headers}, hashes

    def test_all_original_slots_generate_unique_actions_without_rewriting_declarations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            records, config, discovery, hashes = self.fixture(root)
            index = {'status': 'indexed_not_generated_or_compiled', 'records': [r.json() for r in records],
                     'aliases': [], 'enums': [], 'scopes': []}
            original = deepcopy(index)
            with patch.object(allocator_storage, 'sha256', side_effect=lambda path: hashes[str(path)]):
                plan = emit(ROOT, config, discovery, index, root/'inputs')
            direct = [m for m in plan['members'] if m['kind'] == 'allocator_typed_storage']
            self.assertEqual(18, len(direct))
            self.assertEqual(18, len({m['member_id'] for m in direct}))
            self.assertEqual(18, len(variants({'members': direct})))
            self.assertTrue(all(m['original_virtual_dispatch'] for m in direct))
            self.assertEqual(original, index)
            self.assertEqual('Foundation', plan['support_type_owners']['NativeAllocator'])
            self.assertEqual('Foundation', plan['support_type_owners']['NativeStorage'])
            self.assertEqual(6, len(plan['allocator_operation_contracts']))
            self.assertEqual([], [e for e in plan['excluded'] if e.get('receiver') in {r.qualified_name for r in records}
                                     and any('::'+name+'(' in e.get('identity', '') for name in ('Allocate','AllocateOptimal','Free'))])
            code = (root/'inputs/interfaces/Foundation.i').read_text()
            self.assertIn('DirectAllocatorOperations<NCollection_BaseAllocator>::Allocate(', code)
            self.assertIn('DirectAllocatorOperations<NCollection_IncAllocator>::Free(storage, allocator)', code)
            self.assertNotIn('static void Free(void *', code)

    def test_original_signature_symbol_visibility_virtuality_and_linkage_drift_are_rejected(self):
        for mutation in ('signature', 'symbol', 'parameter', 'access', 'virtual', 'linkage', 'overload'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                records, config, _, _ = self.fixture(Path(directory))
                method = records[1].methods[0]
                if mutation == 'signature': method.signature += ' const'
                elif mutation == 'symbol': method.native_symbol = '?OtherMethod'
                elif mutation == 'parameter': method.parameters[0].type = 'unsigned int'
                elif mutation == 'access': method.access = 'private'
                elif mutation == 'virtual': method.virtual_method = False
                elif mutation == 'linkage': method.linkage = 'missing_native_definition'
                else:
                    overload = deepcopy(method)
                    overload.signature += ' distinct overload'
                    overload.parameters[0].type = 'int'
                    records[1].methods.append(overload)
                policy = Policy(config, records, [])
                policy.allocator_lease_types = {r.qualified_name for r in records[1:]}
                with self.assertRaises(ValueError): ops.qualify(policy, config)

    def test_unqualified_or_disabled_allocator_family_does_not_open_pointer_methods(self):
        with tempfile.TemporaryDirectory() as directory:
            records, config, _, _ = self.fixture(Path(directory))
            policy = Policy(config, records, [])
            self.assertEqual([], ops.qualify(policy, config))
            policy.allocator_lease_types = {r.qualified_name for r in records[1:]}
            config['allocator_pointer_apis'] = False
            self.assertEqual([], ops.qualify(policy, config))
            config['allocator_pointer_apis'] = True
            policy.allocator_lease_types.pop()
            with self.assertRaises(ValueError): ops.qualify(policy, config)


if __name__ == '__main__': unittest.main()

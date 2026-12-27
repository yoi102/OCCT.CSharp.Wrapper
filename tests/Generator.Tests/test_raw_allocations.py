from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap import raw_allocations as raw
from occtwrap.model import Method, Parameter, Record, read_json
from occtwrap.policy import Policy
from occtwrap.emit import emit
from occtwrap.projects import emit_native_plan
from occtwrap.member_evidence import variants


class RawAllocations(unittest.TestCase):
    def test_allocator_pair_keeps_original_slots_and_requires_matching_lease_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            owner, config, discovery = self.fixture(root)
            header = root/'NCollection_DefineAlloc.hxx'
            header.write_text('allocator source')
            discovery['headers'].append({'include': header.name, 'path': str(header), 'sha256': raw.ALLOCATOR_HEADER_SHA256})
            for role, rule in raw.ALLOCATOR_ROLES.items():
                name, types, result, begin, end, body_hash = rule
                origin = {'header': str(header), 'header_sha256': raw.ALLOCATOR_HEADER_SHA256,
                    'points': {key: {'file': str(header), 'offset': offset, 'tokLen': 1}
                        for key, offset in [('name', begin+5), ('begin', begin), ('end', end-1)]},
                    'has_body': True, 'body_sha256': body_hash}
                owner.methods.append(Method(name, 'CXXMethodDecl', result, [Parameter('p'+str(i), t) for i, t in enumerate(types)],
                    'Owner::'+name+'('+','.join(types)+')', static=True, definition_available=True,
                    native_symbol='?'+role, allocation_origin=origin))
            policy = Policy(config, [owner], [])
            policy.allocator_lease_types = {'NCollection_BaseAllocator'}
            with patch.object(raw, 'sha256', side_effect=lambda path: raw.ALLOCATOR_HEADER_SHA256 if Path(path).name == header.name else raw.HEADER_SHA256):
                contracts = raw.qualify(policy, discovery, config)
                self.assertEqual(8, len(contracts[0]['methods']))
                support = []
                code = '\n'.join(raw.emit(contracts[0], support))
                self.assertIn('const OCCTBinding::AllocatorLease& allocator', code)
                self.assertIn('storage.ReleaseWithAllocator("Owner", allocator)', code)
                self.assertEqual(2, sum(row.get('allocator_protocol') is not None for row in support))
                owner.methods[-1].allocation_origin['body_sha256'] = 'custom free implementation'
                with self.assertRaises(ValueError): raw.qualify(policy, discovery, config)
                owner.methods[-1].access = 'private'
                self.assertEqual(6, len(raw.qualify(policy, discovery, config)[0]['methods']))

    def fixture(self, root):
        header = root / 'Standard_DefineAlloc.hxx'
        header.write_bytes(b'test source identity')
        (root/'Owner.hxx').write_text('class Owner;')
        (root/'FILES.cmake').write_text('set(OCCT_Standard_FILES Standard_DefineAlloc.hxx)\nset(OCCT_Owner_FILES Owner.hxx)\n')
        methods = []
        for role, rule in raw.ROLES.items():
            name, types, result, begin, end, body_hash = rule
            origin = {'header': str(header), 'header_sha256': raw.HEADER_SHA256,
                      'points': {key: {'file': str(header), 'offset': offset, 'tokLen': 1}
                                 for key, offset in [('name', begin + 5), ('begin', begin), ('end', end - 1)]},
                      'has_body': True, 'body_sha256': body_hash}
            methods.append(Method(name, 'CXXMethodDecl', result, [Parameter('p'+str(i), t) for i, t in enumerate(types)],
                                  'Owner::' + name + '(' + ','.join(types) + ')', static=True,
                                  definition_available=True, native_symbol='?'+role, allocation_origin=origin))
        owner = Record('Owner', 'Owner', 'Owner.hxx', 'Geometry', methods=methods, abstract=True, transient=True)
        config = read_json(ROOT / 'generator/config/production.json')
        config.update(concrete_template_types=[], concrete_template_member_types=[], type_owner_overrides={},
                      exact_native_type_queries=False,  # No Standard_Transient root in this bounded index; see test_native_type_queries.
                      modules=[m for m in config['modules'] if m['name'] in ('Foundation', 'Geometry')])
        config.pop('required_surface')
        discovery = {'modules': config['modules'], 'headers': [
            {'include': header.name, 'path': str(header), 'sha256': raw.HEADER_SHA256, 'toolkit': 'TKernel', 'module': 'Foundation', 'package': 'Standard'},
            {'include': 'Owner.hxx', 'path': str(root/'Owner.hxx'), 'sha256': 'test', 'toolkit': 'TKG3d', 'module': 'Geometry', 'package': 'Owner'}]}
        return owner, config, discovery

    def test_each_original_slot_has_a_distinct_action_and_one_foundation_storage_owner(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(raw, 'sha256', return_value=raw.HEADER_SHA256):
            root = Path(directory)
            owner, config, discovery = self.fixture(root)
            index = dict(status='indexed_not_generated_or_compiled', records=[owner.json()], enums=[], aliases=[], scopes=[])
            before = deepcopy(index)
            plan = emit(ROOT, config, discovery, index, root/'output')
            self.assertEqual(before, index)
            self.assertEqual(6, plan['coverage']['candidate_public_members'])
            self.assertEqual(6, plan['coverage']['emitted_members'])
            self.assertEqual(6, len(variants(plan)))
            self.assertEqual([], [r for r in plan['excluded'] if r.get('kind') == 'method'])
            self.assertEqual('Foundation', plan['support_type_owners']['NativeStorage'])
            self.assertIn('Foundation', next(m for m in plan['modules'] if m['name'] == 'Geometry')['depends_on'])
            native = root/'output'/'native-plan.cmake'
            emit_native_plan(native, plan, discovery)
            self.assertEqual(1, native.read_text().count('BindingRawStorage.cxx'))
            code = (root/'output/interfaces/Geometry.i').read_text()
            self.assertIn('OCCT_RAW_STORAGE_ALIAS_RESULT(OCCT_RawAllocation_Owner::PlaceRaw, parent)', code)
            # %import of Foundation does not emit its %{ #include %}: the
            # facade's own bridge must see the exported declarations.
            native_block = code[code.index('%{'):code.index('%}')]
            self.assertIn('#include "BindingRawStorage.hxx"', native_block)
            self.assertLess(code.index('#include "BindingRawStorage.hxx"'), code.index('class OCCT_RawAllocation_Owner'))
            self.assertNotIn('new Owner(', code)
            self.assertNotIn('delete storage', code)

    def test_source_range_body_definition_and_static_drift_fail_closed(self):
        for change in ('header', 'body', 'begin', 'end', 'file', 'static', 'definition', 'symbol', 'kind'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory, patch.object(raw, 'sha256', return_value=raw.HEADER_SHA256):
                owner, config, discovery = self.fixture(Path(directory))
                method = owner.methods[0]
                if change in ('header', 'body'): method.allocation_origin[change+'_sha256'] = '0'*64
                elif change in ('begin', 'end'): method.allocation_origin['points'][change]['offset'] += 1
                elif change == 'file': method.allocation_origin['points']['name']['file'] = 'Other.hxx'
                elif change == 'static': method.static = False
                elif change == 'definition': method.definition_available = False
                elif change == 'symbol': method.native_symbol = None
                elif change == 'kind': method.kind = 'FunctionDecl'
                with self.assertRaises(ValueError): raw.qualify(Policy(config, [owner], []), discovery, config)

    def test_inherited_slots_keep_native_declaration_but_use_the_actual_receiver(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(raw, 'sha256', return_value=raw.HEADER_SHA256):
            owner, config, discovery = self.fixture(Path(directory))
            derived = Record('Derived', 'Derived', 'Owner.hxx', 'Geometry', bases=['Owner'])
            rows = raw.qualify(Policy(config, [owner, derived], []), discovery, config)
            self.assertEqual(2, len(rows))
            support = []
            code = '\n'.join(raw.emit(rows[1], support))
            self.assertEqual({'Derived'}, {r['receiver'] for r in support})
            self.assertTrue(all(r['signature'].startswith('Owner::') for r in support))
            self.assertIn('StandardRawAllocation<Derived>', code)
            derived.methods = [deepcopy(owner.methods[0])]
            derived.methods[0].access = 'private'
            # Name hiding also removes inherited placement new. Their deletes
            # cannot qualify without a matching public allocation expression.
            rows = raw.qualify(Policy(config, [owner, derived], []), discovery, config)
            self.assertEqual({'AllocateRawArray', 'ReleaseRawArray'}, set(rows[1]['methods']))

    def test_missing_metadata_and_private_unpaired_operators_are_not_counted(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(raw, 'sha256', return_value=raw.HEADER_SHA256):
            owner, config, discovery = self.fixture(Path(directory))
            owner.methods[0].access = 'private'
            rows = raw.qualify(Policy(config, [owner], []), discovery, config)
            self.assertNotIn('ReleaseRaw', rows[0]['methods'])
            for method in owner.methods: method.allocation_origin = None
            self.assertEqual([], raw.qualify(Policy(config, [owner], []), discovery, config))


if __name__ == '__main__': unittest.main()

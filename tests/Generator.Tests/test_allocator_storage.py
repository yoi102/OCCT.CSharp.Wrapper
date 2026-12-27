from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'generator'))
from occtwrap import allocator_storage as alloc
from occtwrap.model import Record, Field, read_json
from occtwrap.policy import Policy
from occtwrap.emit import _handle


class AllocatorStorage(unittest.TestCase):
    def fixture(self, root):
        recipe = read_json(ROOT/'generator/config/allocator-storage.json')
        records = [Record('Standard_Transient', 'Standard_Transient', 'Standard_Transient.hxx', 'Foundation')]
        headers, hashes = [], {}
        for row in recipe['types']:
            name = row['type']
            for source in row['sources']:
                path = root/source['file']
                path.write_text(source['file'])
                hashes[str(path)] = source['sha256']
            headers.append({'include': name+'.hxx', 'path': str(root/(name+'.hxx')),
                'sha256': row['sources'][0]['sha256'], 'toolkit': 'TKernel', 'module': 'Foundation'})
            records.append(Record(name, name, name+'.hxx', 'Foundation',
                bases=['Standard_Transient' if name == 'NCollection_BaseAllocator' else 'NCollection_BaseAllocator'],
                storage_fields=[Field(f['name'], f['type'], canonical_type=f['type']) for f in row['fields']]))
        config = {'exclude_types': [], 'rid': 'win-x64', 'allocator_raw_storage': True,
                  'type_policy': {'transient_root': 'Standard_Transient'}}
        return records, config, {'headers': headers}, hashes

    def test_original_six_types_require_full_frozen_implementations_and_exact_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            records, config, discovery, hashes = self.fixture(Path(directory))
            policy = Policy(config, records, [])
            with patch.object(alloc, 'sha256', side_effect=lambda path: hashes[str(path)]):
                rows = alloc.qualify(policy, discovery, config)
                self.assertEqual(6, len(rows))
                self.assertEqual({'NCollection_BaseAllocator', 'NCollection_HeapAllocator'},
                                 {r['type'] for r in rows if r['shared_handles_allowed']})
                policy.allocator_lease_types = {row['type'] for row in rows}
                for record in records[1:]:
                    self.assertIn('BeginAllocatorStorage()', '\n'.join(_handle(record, [], policy, [], 'OCCTBinding::DefaultOwnerPolicy')))
                hashes[str(Path(directory)/'NCollection_IncAllocator.cxx')] = 'changed'
                with self.assertRaisesRegex(ValueError, 'implementation requires review'):
                    alloc.qualify(policy, discovery, config)

    def test_missing_family_wrong_owner_base_field_and_rid_fail_closed(self):
        for change in ('missing', 'owner', 'base', 'field', 'rid'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                records, config, discovery, hashes = self.fixture(Path(directory))
                if change == 'missing': records.pop()
                elif change == 'owner': discovery['headers'][0]['module'] = 'Mesh'
                elif change == 'base': records[-1].bases = ['Standard_Transient']
                elif change == 'field': records[-2].storage_fields[0].canonical_type = 'void *'
                else: config['rid'] = 'linux-arm64'
                with patch.object(alloc, 'sha256', side_effect=lambda path: hashes[str(path)]):
                    with self.assertRaises(ValueError): alloc.qualify(Policy(config, records, []), discovery, config)

    def test_partial_fixture_and_disabled_category_do_not_invent_original_types(self):
        config = {'exclude_types': [], 'rid': 'win-x64', 'allocator_raw_storage': True,
                  'type_policy': {'transient_root': 'Standard_Transient'}}
        self.assertEqual([], alloc.qualify(Policy(config, [], []), {'headers': []}, config))
        config['allocator_raw_storage'] = False
        self.assertEqual([], alloc.qualify(Policy(config, [], []), {'headers': []}, config))


if __name__ == '__main__': unittest.main()

from pathlib import Path
from copy import deepcopy
import difflib
import hashlib
import tempfile
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import read_json,write_json,sha256
from occtwrap.source_overrides import identity,prepare,apply_edits,verify_application,require_sdk_identity
from occtwrap.production import reuse_occt


class SourceOverrides(unittest.TestCase):
    def fixture(self, root):
        workspace,source=root/'workspace',root/'official'
        workspace.mkdir();source.mkdir()
        original=source/'src/Unit.cxx';original.parent.mkdir();original.write_bytes(b'int value = 1;\n')
        header=source/'src/Unit.hxx';header.write_bytes(b'extern int value;\n')
        payload=workspace/'payload.json';patch=workspace/'change.patch'
        write_json(payload,{'edits':[{'before':'= 1','after':'= 2'}]})
        expected=b'int value = 2;\n'
        patch.write_bytes(''.join(difflib.unified_diff(original.read_text().splitlines(True),
                         expected.decode().splitlines(True),fromfile='a/src/Unit.cxx',tofile='b/src/Unit.cxx')).encode())
        row={'id':'unit','target':'TKUnit','source':'src/Unit.cxx','source_sha256':sha256(original),
             'result_sha256':hashlib.sha256(expected).hexdigest().upper(),
             'payload':'payload.json','payload_sha256':sha256(payload),'patch':'change.patch','patch_sha256':sha256(patch),
             'headers':[{'path':'src/Unit.hxx','sha256':sha256(header)}]}
        write_json(workspace/'manifest.json',{'schema_version':1,'rid':'win-x64','replacements':[row]})
        config={'rid':'win-x64','occt_source_overrides':'manifest.json','modules':[{'toolkits':['TKUnit']} ]}
        return workspace,source,config,row

    def test_overlay_does_not_modify_official_source_and_exact_reviewed_diff_is_required(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);workspace,source,config,row=self.fixture(root)
            result=prepare(workspace,config,source,root/'overlay')
            self.assertEqual(b'int value = 1;\n',(source/row['source']).read_bytes())
            self.assertEqual(b'int value = 2;\n',Path(result['records'][0]['replacement']).read_bytes())
            self.assertEqual(identity(workspace,config)['fingerprint'],result['fingerprint'])
            with self.assertRaises(FileExistsError):prepare(workspace,config,source,root/'overlay')

    def test_missing_ambiguous_and_noop_edits_are_not_fuzzy_applied(self):
        for before,after in [('absent','new'),('same','same'),('','new')]:
            with self.subTest(before=before),self.assertRaises(ValueError):
                apply_edits(b'same same',{'edits':[{'before':before,'after':after}]})
        with self.assertRaises(ValueError):apply_edits(b'same same',{'edits':[{'before':'same','after':'other'}]})

    def test_source_header_payload_and_diff_drift_are_rejected(self):
        for mutation in ('source','header','payload','diff','result','reviewed_diff'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);workspace,source,config,row=self.fixture(root)
                if mutation=='source':(source/row['source']).write_text('changed')
                elif mutation=='header':(source/'src/Unit.hxx').write_text('changed')
                elif mutation=='payload':(workspace/'payload.json').write_text('{}')
                elif mutation in ('diff','reviewed_diff'):
                    (workspace/'change.patch').write_text('different review')
                    if mutation=='reviewed_diff':row['patch_sha256']=sha256(workspace/'change.patch')
                elif mutation=='result':row['result_sha256']='0'*64
                write_json(workspace/'manifest.json',{'schema_version':1,'rid':'win-x64','replacements':[row]})
                with self.assertRaises(ValueError):prepare(workspace,config,source,root/'overlay')

    def test_source_escape_duplicate_target_source_and_invalid_target_are_rejected(self):
        for mutation in ('escape','absolute','duplicate','target','id','rid','nested_overlay'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);workspace,source,config,row=self.fixture(root)
                rows=[row]
                if mutation=='escape':row['source']='src/../../outside.cxx'
                elif mutation=='absolute':row['source']='/src/Unit.cxx'
                elif mutation=='duplicate':rows.append(deepcopy(row))
                elif mutation=='target':row['target']='TKUnit;message(x)'
                elif mutation=='id':row['id']='unit\nother'
                elif mutation=='rid':config['rid']='linux-x64'
                write_json(workspace/'manifest.json',{'schema_version':1,'rid':'win-x64','replacements':rows})
                with self.assertRaises(ValueError):
                    prepare(workspace,config,source,source/'overlay' if mutation=='nested_overlay' else root/'overlay')

    def test_applied_receipt_rechecks_source_overlay_hook_and_configured_targets(self):
        for mutation in ('missing_target','duplicate_receipt','source','overlay','hook',None):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);workspace,source,config,row=self.fixture(root)
                result=prepare(workspace,config,source,root/'overlay')
                Path(result['receipt']).write_text('unit=1\n')
                if mutation=='missing_target':Path(result['receipt']).write_text('unit=0\n')
                elif mutation=='duplicate_receipt':Path(result['receipt']).write_text('unit=1\nunit=1\n')
                elif mutation=='source':(source/row['source']).write_text('different')
                elif mutation=='overlay':Path(result['records'][0]['replacement']).write_text('different')
                elif mutation=='hook':Path(result['hook']).write_text('different')
                if mutation:
                    with self.assertRaises(ValueError):verify_application(result,config)
                else:self.assertEqual(['unit=1'],verify_application(result,config)['applied'])

    def test_unused_target_and_disabled_policy_do_not_claim_compiled_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);workspace,source,config,row=self.fixture(root)
            result=prepare(workspace,config,source,root/'overlay')
            Path(result['receipt']).write_text('unit=0\n');config['modules']=[]
            self.assertIn('not_runtime_tested',verify_application(result,config)['status'])
            self.assertIsNone(prepare(workspace,{},source,root/'disabled'))
            self.assertFalse((root/'disabled').exists())

    def test_reuse_cannot_mix_unpatched_and_patched_or_different_patch_SDKs(self):
        require_sdk_identity({},None)
        require_sdk_identity({'source_override_fingerprint':'A'},'A')
        for manifest,expected in [({},'A'),({'source_override_fingerprint':'A'},None),
                                  ({'source_override_fingerprint':'A'},'B')]:
            with self.assertRaises(ValueError):require_sdk_identity(manifest,expected)

    def test_production_reuse_entry_rejects_old_SDK_before_any_copy_or_downstream_validation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);previous=root/'old-run';previous.mkdir()
            write_json(previous/'occt-install-inventory.json',{'status':'built_installed_and_inventory_captured'})
            with self.assertRaisesRegex(ValueError,'rebuild the upstream SDK'):
                reuse_occt(previous,root/'unopened-tool-lock.json',[],root/'install',root/'run',
                           source_override_fingerprint='required-patch-identity')
            self.assertFalse((root/'install').exists())


if __name__=='__main__':unittest.main()

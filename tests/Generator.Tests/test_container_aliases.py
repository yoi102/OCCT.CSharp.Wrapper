from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.containers import CanonicalKeys,key,discover_instances
from occtwrap import container_aliases as aliases_module
from occtwrap.container_aliases import qualify
from occtwrap.model import Record,Method,Parameter,sha256,write_json
from occtwrap.policy import Policy

ALIASES={'uint8_t':'unsigned char','std::uint8_t':'unsigned char'}


class ContainerAliases(unittest.TestCase):
    def test_only_measured_aliases_canonicalize_without_changing_unreviewed_cv_or_local_types(self):
        self.assertEqual('NCollection_Array1<uint8_t>',key('NCollection_Array1<uint8_t>'))
        self.assertEqual('NCollection_Array1<unsigned char>',key('NCollection_Array1<std::uint8_t>',aliases=ALIASES))
        self.assertEqual('NCollection_Array1<const uint8_t>',key('NCollection_Array1<const uint8_t>',aliases=ALIASES))
        self.assertEqual('NCollection_Array1<Local::uint8_t>',key('NCollection_Array1<Local::uint8_t>',aliases=ALIASES))

    def test_lookup_accepts_aliases_but_each_native_instance_is_stored_once(self):
        values=CanonicalKeys(aliases=ALIASES)
        original=object()
        values['NCollection_Array1<unsigned char>']=original
        self.assertIs(original,values['NCollection_Array1<uint8_t>'])
        self.assertIn('NCollection_Array1<std::uint8_t>',values)
        self.assertIs(original,values.get('NCollection_Array1<std::uint8_t>'))
        self.assertEqual(1,len(values))
        self.assertEqual([original],list(values.values()))

    def test_actual_three_families_merge_without_rewriting_declared_native_calls(self):
        strings=Record('TCollection_ExtendedString','TCollection_ExtendedString','String.hxx','Foundation')
        record=Record('Value','Value','Value.hxx','Foundation')
        types=['NCollection_Array1<{}>','NCollection_DataMap<TCollection_ExtendedString, {}>',
               'opencascade::handle<NCollection_HArray1<{}>>']
        record.methods=[Method('Use','CXXMethodDecl','void',[Parameter('value',t.format(s))],
            'Value::Use('+t.format(s)+')') for t in types for s in ('uint8_t','unsigned char')]
        config={'rid':'win-x64','exclude_types':[],'type_policy':{'transient_root':'Standard_Transient'},
            'modules':[{'name':'Foundation','depends_on':[]}],
            'default_hash_key_types':['TCollection_ExtendedString']}
        policy=Policy(config,[strings,record],[])
        index={'records':[strings.json(),record.json()],'aliases':[],'scopes':[]}
        before=deepcopy(index)
        with patch('occtwrap.containers.qualify_aliases',return_value=ALIASES):
            instances=discover_instances(policy,index)
        self.assertEqual(before,index)
        for family in types:
            self.assertIs(instances[family.format('uint8_t')],instances[family.format('unsigned char')])
        self.assertEqual(4,len(instances)) # three requested families plus the map's key snapshot sequence
        self.assertTrue(all('uint8_t' not in instance.binding_type for instance in instances.values()))

    def test_unmeasured_production_aliases_cannot_be_enabled_by_a_plain_mapping(self):
        with self.assertRaises(ValueError):qualify({}, {'canonical_container_aliases':True,'production_toolchain':{}})
        with self.assertRaises(ValueError):qualify({}, {'canonical_container_aliases':True,'production_toolchain':{'fingerprint':'actual'}})
        self.assertEqual({},qualify({}, {'rid':'win-x64'}))

    def fixture(self,root):
        for name in ('clang','library'):(root/name).write_text('frozen-'+name)
        source=root/'aliases.cxx'
        source.write_text(aliases_module.SOURCE)
        def ref(path):return {'path':str(path),'sha256':sha256(path)}
        flags=['-std=c++17']
        report={'status':'canonical_returns_observed','fields':{'OCCTContainerAliasProbe::'+n:'unsigned char' for n in aliases_module.FIELDS},
            'flags':flags,'library_sha256':sha256(root/'library'),'source':str(source),'parse_error_code':0,'diagnostics':[]}
        write_json(root/'report.json',report)
        bundle={'kind':'compiler_observed_container_uint8_aliases','rid':'win-x64','toolchain_fingerprint':'measured',
            'compiler':ref(root/'clang'),'library':ref(root/'library'),'source':ref(source),'report':ref(root/'report.json'),
            'flags':flags,'headers':[],'aliases':ALIASES.copy()}
        config={'rid':'win-x64','canonical_container_aliases':True,'production_toolchain':{'fingerprint':'measured',
            'identity':{'tools':{'clang':{'sha256':sha256(root/'clang')}}}}}
        return {'container_type_aliases':bundle,'toolkit_flags':{'TKernel':flags}},config,report

    def test_exact_semantic_observation_qualifies_without_mutating_declarations(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            index,config,_=self.fixture(root)
            original=deepcopy(index)
            with patch.object(aliases_module,'sdk_library',return_value=root/'library'),patch.object(aliases_module,'headers',return_value=[]):
                self.assertEqual(ALIASES,qualify(index,config))
            self.assertEqual(original,index)

    def test_semantic_alias_probe_rejects_source_result_library_header_context_and_target_drift(self):
        for mutation in ('source','result','library','headers','flags','ABI','fingerprint'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                index,config,report=self.fixture(root)
                bundle=index['container_type_aliases']
                if mutation=='source':(root/'aliases.cxx').write_text('different source')
                elif mutation=='result':
                    report['fields']['OCCTContainerAliasProbe::GlobalUInt8']='signed char'
                    write_json(root/'report.json',report)
                    bundle['report']['sha256']=sha256(root/'report.json')
                elif mutation=='library':(root/'library').write_text('changed SDK')
                elif mutation=='headers':bundle['headers']=[{'path':'different','sha256':'different'}]
                elif mutation=='flags':index['toolkit_flags']['TKernel']=['-std=c++20']
                elif mutation=='ABI':config['rid']='linux-x64'
                else:config['production_toolchain']['fingerprint']='changed'
                with patch.object(aliases_module,'sdk_library',return_value=root/'library'),patch.object(aliases_module,'headers',return_value=[]):
                    with self.assertRaises(ValueError):qualify(index,config)


if __name__=='__main__':unittest.main()

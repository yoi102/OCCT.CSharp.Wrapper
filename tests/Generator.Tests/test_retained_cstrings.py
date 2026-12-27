from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from dataclasses import asdict

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record, Method, Parameter, Field, sha256
from occtwrap.collection_iterators import declaration
from occtwrap.retained_cstrings import qualify
from occtwrap.policy import Policy
from occtwrap.emit import _forward, _value, _handle, binding_member
from occtwrap.member_evidence import tag
from occtwrap.projects import emit_native_plan


class RetainedCStringInputs(unittest.TestCase):
    def fixture(self, directory):
        header, source = directory/'Borrower.hxx', directory/'Borrower.cxx'
        header.write_text('reviewed virtual setter stores pointer in name')
        source.write_text('reviewed native constructor initializes null pointer')
        (directory/'FILES.cmake').write_text('set(OCCT_P_FILES Borrower.hxx Borrower.cxx)')
        method = Method('Name','CXXMethodDecl','void',[Parameter('value','const char *')],
                        'Borrower::Name(const char *const)',native_symbol='?Name',virtual_method=True,
                        definition_available=True,linkage='visible_definition')
        root = Record('Borrower','Borrower',header.name,'Draw',methods=[method],transient=True,
                      storage_complete=True,storage_fields=[Field('name','const char *',canonical_type='const char *')])
        derived = Record('Derived','Derived',header.name,'Draw',bases=['Borrower'],transient=True)
        recipe = {'type':'Borrower','module':'Draw','header':header.name,'header_sha256':sha256(header),
                  'field':'name','declaration':declaration(asdict(method)),
                  'sources':[{'file':p.name,'sha256':sha256(p)} for p in (header,source)]}
        config = {'retained_cstring_inputs':True,'retained_cstring_contracts':[recipe],
                  'rid':'win-x64','exclude_types':[],'type_policy':{'transient_root':'Standard_Transient'}}
        discovery = {'headers':[{'include':header.name,'path':str(header),'sha256':sha256(header),'package':'P'}]}
        return root,derived,discovery,config

    def test_whole_inherited_family_uses_explicit_symbol_and_preserves_original_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root,derived,discovery,config = self.fixture(Path(directory))
            policy = Policy(config,[root,derived],[])
            method = root.methods[0]
            original = policy.method(derived,method)
            policy.retained_cstrings = qualify(policy,discovery,config)
            self.assertEqual({'Borrower','Derived'},{name for name,signature in policy.retained_cstrings})
            binding = policy.method(derived,method)
            self.assertIsNone(binding.reason)
            self.assertEqual('const OCCTBinding::Utf8Symbol &',binding.parameters[0].type)
            code = _forward(derived,binding,binding.parameters,'Name',handle=True)
            self.assertEqual(1,code.count('->Name(value.CString())'))
            self.assertNotIn('Utf8Symbol::Intern',code)
            self.assertNotIn('const char * value',code)
            before=binding_member('Draw','Derived','Handle_Derived',original,'native')
            after=binding_member('Draw','Derived','Handle_Derived',binding,'native')
            self.assertEqual(before['member_id'],after['member_id'])
            tag(before,'Derived::Name',original.parameters,'void')
            tag(after,'Derived::Name',binding.parameters,'void')
            self.assertNotEqual(before['variants'][0]['binding_id'],after['variants'][0]['binding_id'])

    def test_source_pointer_field_and_exact_setter_drift_are_rejected(self):
        for mutation in ('header','source','field','symbol','virtual','static','const','default','parameter','declaration'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                root,derived,discovery,config = self.fixture(Path(directory))
                if mutation=='header': Path(discovery['headers'][0]['path']).write_text('different header')
                elif mutation=='source': (Path(directory)/'Borrower.cxx').write_text('different source')
                elif mutation=='field': root.storage_fields[0].canonical_type='char *'
                elif mutation=='symbol': root.methods[0].native_symbol='?Other'
                elif mutation=='virtual': root.methods[0].virtual_method=False
                elif mutation=='static': root.methods[0].static=True
                elif mutation=='const': root.methods[0].const=True
                elif mutation=='default': root.methods[0].parameters[0].default='nullptr'
                elif mutation=='parameter': root.methods[0].parameters[0].type='void *'
                elif mutation=='declaration': config['retained_cstring_contracts'][0]['declaration']['result']='int'
                with self.assertRaises(ValueError):qualify(Policy(config,[root,derived],[]),discovery,config)

    def test_symbol_helper_and_pool_have_one_Foundation_owner_and_no_public_pointer(self):
        workspace=Path(__file__).resolve().parents[2]
        interface=(workspace/'generator/interfaces/common/Utf8Symbols.i').read_text(encoding='utf-8')
        self.assertNotIn('CString()',interface)
        self.assertNotIn('IntPtr',interface)
        self.assertIn('Utf8Symbol Null()',interface)
        self.assertIn('Utf8Symbol Intern(std::string value)',interface)
        self.assertIn('OCCTBinding::NullableUtf8 Get()',interface)
        self.assertIn('MaybeNull',interface)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'modules.cmake'
            plan={'modules':[{'name':'Foundation','toolkits':[],'depends_on':[]},
                             {'name':'Draw','toolkits':[],'depends_on':['Foundation']}],
                  'support_type_owners':{'Utf8Symbol':'Foundation'}}
            emit_native_plan(path,plan,{'headers':[]})
            text=path.read_text(encoding='utf-8')
            self.assertEqual(1,text.count('native/common/Utf8Symbols.cxx'))
            self.assertIn('target_sources(OCCT.Wrapper.Foundation.Native',text)
            self.assertIn('target_link_libraries(OCCT.Wrapper.Draw.Native PRIVATE OCCT.Wrapper.Foundation.Native)',text)

    def test_nonvirtual_value_setter_preserves_other_arguments_and_rejects_null_when_required(self):
        with tempfile.TemporaryDirectory() as directory:
            root,derived,discovery,config=self.fixture(Path(directory))
            root.transient=False
            method=root.methods[0]
            method.virtual_method=False
            method.parameters.insert(0,Parameter('tag','int'))
            recipe=config['retained_cstring_contracts'][0]
            recipe.update(virtual_method=False,allow_null=False,parameter_index=1,declaration=declaration(asdict(method)))
            policy=Policy(config,[root],[])
            policy.retained_cstrings=qualify(policy,discovery,config)
            binding=policy.method(root,method)
            self.assertIsNone(binding.reason)
            self.assertEqual(['int','const OCCTBinding::Utf8Symbol &'],[p.type for p in binding.parameters])
            code=_forward(root,binding,binding.parameters,'Call')
            self.assertIn('$self->Name(tag, value.CString())',code)
            self.assertLess(code.index('value.IsNull()'),code.index('$self->Name('))
            self.assertNotIn('Utf8Symbol::Intern',code)

    def test_constructor_mapping_keeps_default_arities_and_original_allocation_in_all_owner_forms(self):
        with tempfile.TemporaryDirectory() as directory:
            root,derived,discovery,config=self.fixture(Path(directory))
            root.transient=False
            method=root.methods[0]
            method.name='Borrower'
            method.kind='CXXConstructorDecl'
            method.result=''
            method.signature='Borrower::Borrower(const char *,int)'
            method.virtual_method=False
            method.parameters.append(Parameter('number','int','7'))
            recipe=config['retained_cstring_contracts'][0]
            recipe.update(virtual_method=False,allow_null=False,declaration=declaration(asdict(method)))
            policy=Policy(config,[root,derived],[])
            policy.retained_cstrings=qualify(policy,discovery,config)
            self.assertEqual({('Borrower',method.signature)},set(policy.retained_cstrings))
            binding=policy.method(root,method)
            self.assertIsNone(binding.reason)
            for settings in ({},{'retained_value_owners':{'Borrower':'fixture'}}):
                code='\n'.join(_value(root,[binding],settings,[],'OCCTBinding::DefaultOwnerPolicy'))
                self.assertEqual(1,code.count('new Borrower(value.CString())'))
                self.assertEqual(1,code.count('new Borrower(value.CString(), number)'))
                self.assertEqual(2,code.count('value.IsNull()'))
            root.transient=True
            code='\n'.join(_handle(root,[binding],policy,[],'OCCTBinding::DefaultOwnerPolicy'))
            self.assertIn('new Borrower(value.CString())',code)
            self.assertIn('new Borrower(value.CString(), number)',code)
            self.assertEqual(2,code.count('value.IsNull()'))

    def test_contract_cannot_opt_in_static_calls_optional_symbols_or_unreviewed_pointer_fields(self):
        for mutation in ('index','null_flag','field_type','optional','duplicate','static'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                root,derived,discovery,config=self.fixture(Path(directory))
                recipe=config['retained_cstring_contracts'][0]
                if mutation=='index':recipe['parameter_index']=True
                elif mutation=='null_flag':recipe['allow_null']='false'
                elif mutation=='field_type':recipe['field_type']='void *'
                elif mutation=='optional':
                    root.methods[0].parameters[0].default='nullptr'
                    recipe['declaration']=declaration(asdict(root.methods[0]))
                elif mutation=='duplicate':config['retained_cstring_contracts'].append(deepcopy(recipe))
                elif mutation=='static':
                    root.methods[0].static=True
                    recipe['declaration']=declaration(asdict(root.methods[0]))
                with self.assertRaises(ValueError):qualify(Policy(config,[root,derived],[]),discovery,config)

    def counted_fixture(self,directory):
        root,derived,discovery,config=self.fixture(directory)
        method=root.methods[0]
        method.name='Append';method.signature='Borrower::Append(const char *,int,int)'
        method.result='int';method.virtual_method=False
        method.parameters += [Parameter('count','int'),Parameter('tag','int')]
        recipe=config['retained_cstring_contracts'][0]
        recipe.update(virtual_method=False,allow_null=True,length_parameter_index=1,
            source_override_fingerprint='qualified',declaration=declaration(asdict(method)),
            retention_path=[{'type':'Borrower','field':'name','canonical_type':'const char *'}])
        return root,derived,discovery,config

    def test_counted_symbol_preserves_original_result_and_other_arguments_with_pre_call_byte_guard(self):
        with tempfile.TemporaryDirectory() as directory,patch('occtwrap.source_overrides.identity',return_value={'fingerprint':'qualified'}):
            root,derived,discovery,config=self.counted_fixture(Path(directory))
            policy=Policy(config,[root,derived],[]);policy.retained_cstrings=qualify(policy,discovery,config)
            binding=policy.method(root,root.methods[0])
            self.assertIsNone(binding.reason)
            self.assertEqual('int',binding.result)
            self.assertEqual(['const OCCTBinding::Utf8Symbol &','int','int'],[p.type for p in binding.parameters])
            code=_forward(root,binding,binding.parameters,'Append',handle=True)
            self.assertIn('count >= 0 && static_cast<unsigned long long>(count) > value.ByteLength()',code)
            self.assertLess(code.index('value.ByteLength()'),code.index('return (*$self)->Append(value.CString(), count, tag)'))
            self.assertNotIn('value.IsNull()',code)
            self.assertNotIn('Utf8Symbol::Intern',code)

    def test_counted_mapping_requires_exact_patch_length_and_indirect_storage_identity(self):
        for mutation in ('override','missing_override','path','type','default','same_index','unknown_type'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory,patch('occtwrap.source_overrides.identity',return_value={'fingerprint':'qualified'}):
                root,derived,discovery,config=self.counted_fixture(Path(directory))
                recipe=config['retained_cstring_contracts'][0]
                if mutation=='override':recipe['source_override_fingerprint']='different'
                elif mutation=='missing_override':recipe.pop('source_override_fingerprint')
                elif mutation=='path':recipe['retention_path'][0]['field']='unknown'
                elif mutation=='unknown_type':recipe['retention_path'][0]['type']='Unknown'
                elif mutation=='same_index':recipe['length_parameter_index']=0
                else:
                    parameter=root.methods[0].parameters[1]
                    if mutation=='type':parameter.type='double'
                    elif mutation=='default':parameter.default='0'
                    recipe['declaration']=declaration(asdict(root.methods[0]))
                with self.assertRaises(ValueError):qualify(Policy(config,[root,derived],[]),discovery,config)

    def external_fixture(self,directory,static=True):
        """A receiver without any pointer field: the original keeps the address in a process-wide map."""
        root,derived,discovery,config=self.fixture(directory)
        root.storage_fields=[]
        method=root.methods[0]
        method.virtual_method=False;method.static=static
        recipe=config['retained_cstring_contracts'][0]
        recipe.pop('field')
        recipe.update(virtual_method=False,static_method=static,allow_null=False,retained_in='static map of Borrower.cxx',
                      declaration=declaration(asdict(method)))
        return root,derived,discovery,config

    def test_static_and_process_wide_storage_use_the_symbol_for_every_visible_receiver(self):
        for static in (True,False):
            with self.subTest(static=static),tempfile.TemporaryDirectory() as directory:
                root,derived,discovery,config=self.external_fixture(Path(directory),static)
                policy=Policy(config,[root,derived],[])
                policy.retained_cstrings=qualify(policy,discovery,config)
                self.assertEqual({'Borrower','Derived'},{name for name,signature in policy.retained_cstrings})
                contract=policy.retained_cstrings[('Derived',root.methods[0].signature)]
                self.assertIsNone(contract['native_pointer_field'])
                self.assertEqual('static map of Borrower.cxx',contract['retained_in'])
                self.assertEqual('unchanged_native_static_call' if static else 'unchanged_native_member_call',contract['original_dispatch'])
                binding=policy.method(root,root.methods[0])
                self.assertIsNone(binding.reason)
                code=_forward(root,binding,binding.parameters,'Name',handle=True)
                self.assertIn('value.CString()',code)
                self.assertLess(code.index('value.IsNull()'),code.index('value.CString()'))
                self.assertNotIn('const char * value',code)

    def test_storage_outside_the_receiver_must_be_named_and_static_calls_have_no_field(self):
        for mutation in ('unnamed','blank','static_flag','static_with_field','static_type'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                root,derived,discovery,config=self.external_fixture(Path(directory))
                recipe=config['retained_cstring_contracts'][0]
                if mutation=='unnamed':recipe.pop('retained_in')
                elif mutation=='blank':recipe['retained_in']=' '
                elif mutation=='static_flag':recipe['static_method']=False
                elif mutation=='static_type':recipe['static_method']=1
                elif mutation=='static_with_field':
                    root.storage_fields=[Field('name','const char *',canonical_type='const char *')]
                    recipe['field']='name'
                with self.assertRaises(ValueError):qualify(Policy(config,[root,derived],[]),discovery,config)

    def test_a_type_admitted_after_qualification_keeps_its_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root,derived,discovery,config=self.fixture(Path(directory))
            policy=Policy(config,[root,derived],[])
            policy.excluded_types['Borrower']='base type is absent or excluded: std::streambuf'
            self.assertIn(('Borrower',root.methods[0].signature),qualify(policy,discovery,config))

    def test_several_retained_parameters_keep_the_omitted_native_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            root,derived,discovery,config=self.external_fixture(Path(directory))
            method=root.methods[0]
            method.signature='Borrower::Name(int,const char *,const char *)'
            method.parameters=[Parameter('tag','int'),Parameter('space','const char *','<native-default>'),
                               Parameter('name','const char *','<native-default>')]
            recipe=config['retained_cstring_contracts'][0]
            recipe.update(parameter_indexes=[1,2],omitted_default=True,allow_null=True,declaration=declaration(asdict(method)))
            policy=Policy(config,[root,derived],[])
            policy.retained_cstrings=qualify(policy,discovery,config)
            binding=policy.method(root,method)
            self.assertIsNone(binding.reason)
            for count,call in ((1,'(tag)'),(2,'(tag, space.CString())'),(3,'(tag, space.CString(), name.CString())')):
                code=_forward(root,binding,binding.parameters[:count],'Name',handle=True)
                self.assertIn('Borrower::Name'+call,code)
                self.assertNotIn('IsNull()',code)
            for mutation in ('both','empty','repeated','range','null','default'):
                with self.subTest(mutation=mutation):
                    changed=deepcopy(config);row=changed['retained_cstring_contracts'][0]
                    if mutation=='both':row['parameter_index']=1
                    elif mutation=='empty':row['parameter_indexes']=[]
                    elif mutation=='repeated':row['parameter_indexes']=[1,1]
                    elif mutation=='range':row['parameter_indexes']=[1,3]
                    elif mutation=='null':row['allow_null']=False
                    elif mutation=='default':row['omitted_default']=False
                    with self.assertRaises(ValueError):qualify(Policy(changed,[root,derived],[]),discovery,changed)

    def test_borrowed_byte_extent_is_checked_before_the_original_call(self):
        with tempfile.TemporaryDirectory() as directory:
            root,derived,discovery,config=self.fixture(Path(directory))
            root.transient=False
            method=root.methods[0]
            method.signature='Borrower::Name(const char *,const unsigned long long)'
            method.parameters.append(Parameter('size','const unsigned long long'))
            recipe=config['retained_cstring_contracts'][0]
            recipe.update(extent_parameter_index=1,declaration=declaration(asdict(method)))
            policy=Policy(config,[root],[])
            policy.retained_cstrings=qualify(policy,discovery,config)
            binding=policy.method(root,method)
            self.assertIsNone(binding.reason)
            code=_forward(root,binding,binding.parameters,'Name')
            self.assertLess(code.index('static_cast<unsigned long long>(size) > value.ByteLength()'),code.index('$self->Name(value.CString(), size)'))
            for mutation in ('same','flag','signed','default','counted'):
                with self.subTest(mutation=mutation):
                    changed=deepcopy(config);row=changed['retained_cstring_contracts'][0]
                    changed_root=deepcopy(root)
                    if mutation=='same':row['extent_parameter_index']=0
                    elif mutation=='flag':row['extent_parameter_index']=True
                    elif mutation=='counted':row['length_parameter_index']=1
                    else:
                        parameter=changed_root.methods[0].parameters[1]
                        if mutation=='signed':parameter.type='const long long'
                        else:parameter.default='0'
                        row['declaration']=declaration(asdict(changed_root.methods[0]))
                    with self.assertRaises(ValueError):qualify(Policy(changed,[changed_root],[]),discovery,changed)

    def test_both_platforms_review_the_same_original_callables(self):
        import json
        config=json.loads((Path(__file__).resolve().parents[2]/'generator/config/retained-cstrings.json').read_text(encoding='utf-8'))
        def rows(rid):
            return {(r['type'],r['declaration']['signature'].replace('unsigned long long','unsigned long')):
                    {k:v for k,v in r.items() if k not in ('declaration','source_override_fingerprint')} for r in config[rid]}
        self.assertEqual(rows('win-x64'),rows('linux-x64'))
        self.assertEqual(len(config['win-x64']),len(rows('win-x64')))
        self.assertTrue(all(r['declaration']['native_symbol'].startswith('?') for r in config['win-x64']))
        self.assertTrue(all(r['declaration']['native_symbol'].startswith('_Z') for r in config['linux-x64']))

    def test_native_symbol_byte_extent_does_not_add_a_public_pointer_or_length_helper(self):
        workspace=Path(__file__).resolve().parents[2]
        interface=(workspace/'generator/interfaces/common/Utf8Symbols.i').read_text(encoding='utf-8')
        self.assertNotIn('ByteLength',interface)
        self.assertNotIn('CString()',interface)


if __name__=='__main__':unittest.main()

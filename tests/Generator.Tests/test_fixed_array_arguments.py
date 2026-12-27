from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'generator'))
from occtwrap import fixed_array_arguments as arrays
from occtwrap.model import Method,Parameter,Record,sha256
from occtwrap.policy import Policy
from occtwrap.emit import _value,_handle,_namespace,binding_member


class FixedArrayArguments(unittest.TestCase):
    def fixture(self,root):
        header=root/'Value.hxx'
        header.write_text('void Edges(int (&out)[3]);')
        (root/'FILES.cmake').write_text('set(OCCT_Value_FILES Value.hxx)')
        method=Method('Edges','CXXMethodDecl','void',[Parameter('out','int (&)[3]')],
                      'Value::Edges(int (&)[3])',native_symbol='original_edges',definition_available=True)
        record=Record('Value','Value',header.name,'Mesh',methods=[method])
        declaration=record.json()['methods'][0]
        recipe={'types':[{'type':'Value','module':'Mesh','header':header.name,
            'sources':[{'file':header.name,'sha256':sha256(header)}],
            'methods':[{'signature':method.signature,'declaration':deepcopy(declaration)}]}]}
        index={'records':[record.json()]}
        discovery={'headers':[{'path':str(header),'include':header.name,'sha256':sha256(header),'package':'Value'}]}
        config={'rid':'win-x64','fixed_array_arguments':True,'production_toolchain':{'fingerprint':'fixture'}}
        return index,discovery,config,recipe

    def test_only_reviewed_reference_shapes_have_scalar_array_proxies(self):
        for spelling in ('int (&)[3]','const int (&)[3]','bool (&)[3]','double (&)[2]'):
            self.assertIsNotNone(arrays.shape(spelling))
        for spelling in ('int *','int [3]','int (&)[4]','int (&&)[3]','double (&)[3]','char (&)[3]','int (*)(int)'):
            self.assertIsNone(arrays.shape(spelling))
        self.assertEqual('read_only',arrays.shape('const int (&)[3]')['mode'])

    def test_qualification_preserves_original_declarations_and_rejects_source_or_identity_drift(self):
        for mutation in (None,'extent','symbol','access','linkage','static','owner','source','inventory','missing'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                index,discovery,config,recipe=self.fixture(Path(directory))
                original=deepcopy(index)
                method=index['records'][0]['methods'][0]
                if mutation=='extent':method['parameters'][0]['type']='int (&)[4]'
                elif mutation=='symbol':method['native_symbol']='different'
                elif mutation=='access':method['access']='private'
                elif mutation=='linkage':method['linkage']='missing_native_definition'
                elif mutation=='static':method['static']=True
                elif mutation=='owner':index['records'][0]['module']='Other'
                elif mutation=='source':(Path(directory)/'Value.hxx').write_text('changed')
                elif mutation=='inventory':discovery['headers'][0]['sha256']='changed'
                elif mutation=='missing':index['records'][0]['methods']=[]
                with patch.object(arrays,'read_json',return_value=recipe):
                    if mutation:
                        with self.assertRaises(ValueError):arrays.qualify(index,discovery,config)
                    else:
                        contract=arrays.qualify(index,discovery,config)
                        self.assertEqual(original,index)
                        self.assertEqual('mutable',next(iter(contract.values()))['parameters'][0]['mode'])

    def binding(self,constructor=False):
        method=Method('Value' if constructor else 'Edges','CXXConstructorDecl' if constructor else 'CXXMethodDecl',
            '' if constructor else 'void',[Parameter('out','int (&)[3]')],'Value::array_method')
        record=Record('Value','Value','Value.hxx','Mesh',methods=[method])
        policy=Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'}},[record],[])
        self.assertIsNotNone(policy.method(record,method).reason)
        contract={'parameters':[{'index':0,**arrays.shape('int (&)[3]')}],'nonnull_structure':False}
        policy.fixed_array_arguments={(record.qualified_name,method.signature):contract}
        policy.fixed_array_types={'OCCTBinding::Int32Array3'}
        binding=policy.method(record,method)
        self.assertIsNone(binding.reason)
        return record,policy,binding

    def test_value_handle_and_static_calls_use_same_native_storage_without_copy_back(self):
        record,policy,binding=self.binding()
        for emitter in ('value','handle','static'):
            support=[]
            if emitter=='value':code=_value(record,[binding],{},support,'OCCTBinding::DefaultOwnerPolicy')
            elif emitter=='handle':code=_handle(record,[binding],policy,support,'OCCTBinding::DefaultOwnerPolicy')
            else:
                binding.method.static=True
                code=_namespace({'name':'Value','module':'Mesh'},[binding],support,static_owner=record)
            text='\n'.join(code)
            self.assertIn('Edges(out.Elements())',text)
            self.assertNotIn('reinterpret_cast',text)
            self.assertEqual(1,len(support))
            self.assertIn('fixed_array_arguments',support[0])

    def test_ordinary_tracked_and_handle_constructors_adapt_array_references(self):
        record,policy,binding=self.binding(constructor=True)
        for config in ({},{'retained_value_owners':{'Value':'fixture'}}):
            text='\n'.join(_value(record,[binding],config,[],'OCCTBinding::DefaultOwnerPolicy'))
            self.assertIn('new Value(out.Elements())',text)
        text='\n'.join(_handle(record,[binding],policy,[],'OCCTBinding::DefaultOwnerPolicy'))
        self.assertIn('new Value(out.Elements())',text)

    def test_structure_guard_precedes_original_call_and_rejects_nonhandle_receiver(self):
        record,policy,binding=self.binding()
        binding.fixed_array_arguments['nonnull_structure']=True
        text='\n'.join(_handle(record,[binding],policy,[],'OCCTBinding::DefaultOwnerPolicy'))
        self.assertLess(text.index('GetStructure().IsNull()'),text.index('->Edges(out.Elements())'))
        with self.assertRaises(ValueError):_value(record,[binding],{},[],'OCCTBinding::DefaultOwnerPolicy')

    def test_unknown_array_returns_pointers_and_unqualified_arguments_stay_rejected(self):
        record,policy,_=self.binding()
        for spelling in ('int (&)[3]','int *','OCCTBinding::Int32Array3 *'):
            method=Method('Other','CXXMethodDecl','void',[Parameter('out',spelling)],'Value::Other('+spelling+')')
            self.assertIsNotNone(policy.method(record,method).reason)
        self.assertIsNotNone(policy.type_reason('OCCTBinding::Int32Array3 &',parameter=False))


if __name__=='__main__':unittest.main()

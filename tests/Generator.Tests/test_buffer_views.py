from copy import deepcopy
from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record,Method,Parameter,sha256
from occtwrap.buffer_views import qualify,lifetime_traits,factory
from occtwrap.policy import Policy

class BufferViews(unittest.TestCase):
    def test_scalar_widths_require_matching_pointer_identity_and_get_unique_proxies(self):
        for scalar,proxy in (('short','Int16BufferView'),('unsigned int','UInt32BufferView'),
                             ('unsigned char','UInt8BufferView'),('bool','BooleanBufferView')):
            with self.subTest(scalar=scalar),tempfile.TemporaryDirectory() as tmp:
                index,discovery,config=self.fixture(Path(tmp))
                method=index['records'][0]['methods'][0]
                method['result']=scalar+' *'
                config['buffer_view_contracts'][0]['methods'][0]['element']=scalar
                before=deepcopy(index)
                rows=qualify(index,discovery,config)
                self.assertEqual(proxy,rows[0]['proxy'])
                self.assertEqual('OCCTBinding::BufferView<'+scalar+'>',rows[0]['native_type'])
                self.assertEqual(before,index)
                method['result']='unsigned short *'
                with self.assertRaisesRegex(ValueError,'native identity'):qualify(index,discovery,config)

    def fixture(self,root):
        header=root/'Owner.hxx';header.write_text('struct Owner { double* Data(); size_t Size() const; };')
        data={'name':'Data','signature':'Owner::Data()','result':'double *','parameters':[],
              'native_symbol':'?Data','access':'public','definition_available':True,'linkage':'visible_definition'}
        size={'name':'Size','signature':'Owner::Size() const','result':'size_t','parameters':[],
              'native_symbol':'?Size','access':'public','const':True,'linkage':'visible_definition'}
        index={'records':[{'qualified_name':'Owner','module':'Geometry','methods':[data,size]}]}
        discovery={'headers':[{'include':'Owner.hxx','path':str(header),'sha256':sha256(header)}]}
        recipe={'type':'Owner','module':'Geometry','header':'Owner.hxx','header_sha256':sha256(header),
                'methods':[{'signature':'Owner::Data()','native_symbol':'?Data','element':'double','mode':'mutable','length':{'signature':'Owner::Size() const','native_symbol':'?Size'}}]}
        config={'rid':'win-x64','buffer_view_contracts':[recipe],'require_buffer_contracts':True}
        return index,discovery,config

    def test_exact_native_owner_and_length_protocol_is_qualified_without_index_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            index,discovery,config=self.fixture(Path(tmp));before=deepcopy(index)
            rows=qualify(index,discovery,config)
            self.assertEqual(before,index)
            self.assertEqual('DoubleBufferView',rows[0]['proxy'])
            self.assertEqual('Size',rows[0]['length_method'])
            record=Record('Owner','Owner','Owner.hxx','Geometry')
            policy=Policy({'exclude_types':[],'type_policy':{'transient_root':'Standard_Transient'}},[record],[])
            method=Method('Data','CXXMethodDecl','double *',[],'Owner::Data()')
            self.assertIsNotNone(policy.method(record,method).reason)
            policy.buffer_views={('Owner','Owner::Data()'):rows[0]}
            binding=policy.method(record,method)
            self.assertIsNone(binding.reason)
            code=factory(record,binding)
            self.assertIn('::Create($self,',code)
            self.assertIn('CheckedViewLength(',code)
            self.assertIn('->Size()',code)
            self.assertIn('->Data()',code)

    def test_drift_unreviewed_pointer_scalar_and_invalid_length_are_rejected(self):
        for kind in ('header','module','symbol','private','static','parameters','result','scalar','mutable-const','length-symbol','length-private','length-static','length-type','length-arguments','fixed-negative','fixed-bool','fixed-overflow','protocol','duplicate'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                index,discovery,config=self.fixture(Path(tmp));method=index['records'][0]['methods'][0];length=index['records'][0]['methods'][1]
                recipe=config['buffer_view_contracts'][0];rule=recipe['methods'][0]
                if kind=='header':Path(discovery['headers'][0]['path']).write_text('changed')
                elif kind=='module':recipe['module']='Foundation'
                elif kind=='symbol':rule['native_symbol']='?Other'
                elif kind=='private':method['access']='private'
                elif kind=='static':method['static']=True
                elif kind=='parameters':method['parameters']=[{'name':'index','type':'int'}]
                elif kind=='result':method['result']='const double *'
                elif kind=='scalar':rule['element']='void'
                elif kind=='mutable-const':method['const']=True
                elif kind=='length-symbol':length['native_symbol']='?Other'
                elif kind=='length-private':length['access']='private'
                elif kind=='length-static':length['static']=True
                elif kind=='length-type':length['result']='double'
                elif kind=='length-arguments':length['parameters']=[{'name':'index','type':'int'}]
                elif kind=='fixed-negative':rule['length']={'fixed':-1}
                elif kind=='fixed-bool':rule['length']={'fixed':True}
                elif kind=='fixed-overflow':rule['length']={'fixed':1<<32}
                elif kind=='protocol':rule['length']={'guess':'size'}
                elif kind=='duplicate':recipe['methods'].append(deepcopy(rule))
                before=deepcopy(index)
                with self.assertRaises(ValueError):qualify(index,discovery,config)
                self.assertEqual(before,index)

    def test_production_requires_reviewed_declarations_but_category_indexes_can_be_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            index,discovery,config=self.fixture(Path(tmp));index['records'][0]['methods']=[]
            with self.assertRaisesRegex(ValueError,'Required buffer view declaration'):qualify(index,discovery,config)
            config['require_buffer_contracts']=False
            self.assertEqual([],qualify(index,discovery,config))

    def test_each_inheritance_path_keeps_its_actual_offset_and_handle_storage_is_independent(self):
        root=Record('Owner','Owner','Owner.hxx','Foundation')
        left=Record('Left','Left','Owner.hxx','Geometry',bases=['Owner'])
        right=Record('Right','Right','Owner.hxx','Geometry',bases=['Owner'])
        derived=Record('Derived','Derived','Owner.hxx','Geometry',bases=['Left','Right'])
        records={r.qualified_name:r for r in [root,left,right,derived]}
        text='\n'.join(lifetime_traits(records,{'Owner'},[derived]))
        self.assertIn('static_cast<const Owner*>(static_cast<const Left*>(proxy))',text)
        self.assertIn('static_cast<const Owner*>(static_cast<const Right*>(proxy))',text)
        self.assertNotIn('static_cast<const Owner*>(proxy)',text)
        derived.transient=True
        text='\n'.join(lifetime_traits(records,{'Owner'},[derived]))
        self.assertIn('ViewProxyTraits<opencascade::handle<Derived>>',text)
        self.assertNotIn('static_cast<const Owner*>',text)

if __name__=='__main__':unittest.main()

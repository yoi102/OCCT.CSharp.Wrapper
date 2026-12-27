from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record,Field
from occtwrap.persistent_owners import access_plan,nested_access_plan,nested_source


def fixture():
    def node(name,bases=(),fields=(),public=True):
        return {'name_accessible':public,'resolved_storage_bases':list(bases),
            'record':Record(name,name,'Family.hxx','OCAF',bases=list(bases),storage_bases=list(bases),
                storage_complete=True,storage_fields=list(fields)).json()}
    return {'records':{
        'Standard_Transient':node('Standard_Transient',fields=[Field('myRefCount_','std::atomic<int>')]),
        'Private<T>':node('Private<T>',['Standard_Transient'],[Field('myTransient','opencascade::handle<T>')],False),
        'Public':node('Public',['Private<T>'],[Field('myValue','int')])}}


class PersistentOwnerFieldPlanTests(unittest.TestCase):
    def nested_fixture(self):
        node={'identity':'Outer::Private','source':'Private.hxx','source_sha256':'source',
            'node':{'id':'native-private','kind':'CXXRecordDecl','completeDefinition':True,'inner':[
                {'kind':'FieldDecl','name':'next','type':{'qualType':'opencascade::handle<Public>'}},
                {'kind':'FieldDecl','name':'value','type':{'qualType':'int'}}]},'bases':[]}
        initial=[{'receiver':'Public','type_alias':'MeasuredField',
            'observed':{'canonical_type':'opencascade::handle<Outer::Private>'}}]
        return initial,[{'records':[node]}],fixture()

    def test_nested_private_receiver_is_deduced_from_a_measured_handle(self):
        initial,observed,graph=self.nested_fixture()
        result=nested_access_plan(initial,observed,graph)
        self.assertEqual(2,len(result))
        self.assertEqual({'next','value'},{row['field'] for row in result})
        self.assertEqual({'typename MeasuredField::element_type'},{row['receiver_expression'] for row in result})
        text=nested_source(result,Path('G:/original/field-identities.cxx'))
        self.assertNotIn('Outer::Private',text)
        self.assertNotIn('reinterpret_cast',text)
        self.assertNotIn('offsetof',text)

    def test_multiple_paths_to_same_native_storage_reuse_one_layout(self):
        initial,observed,graph=self.nested_fixture()
        second=deepcopy(initial[0]);second['type_alias']='SecondMeasuredField'
        initial.append(second)
        self.assertEqual(2,len(nested_access_plan(initial,observed,graph)))

    def test_conflicting_original_nested_layouts_are_rejected(self):
        initial,observed,graph=self.nested_fixture()
        conflict=deepcopy(observed[0]);conflict['records'][0]['node']['inner'][1]['type']['qualType']='double'
        observed.append(conflict)
        with self.assertRaisesRegex(ValueError,'differs'):
            nested_access_plan(initial,observed,graph)

    def test_private_inherited_field_is_read_through_accessible_receiver_and_keeps_origin(self):
        graph=fixture()
        before=deepcopy(graph)
        plan=access_plan(graph,{'Public':{}})
        self.assertEqual(['myTransient','myValue'],[row['field'] for row in plan])
        inherited=plan[0]
        self.assertEqual('Public',inherited['receiver'])
        self.assertEqual('Private<T>',inherited['declaring_record'])
        self.assertTrue(inherited['private_declaring_record'])
        self.assertEqual('opencascade::handle<T>',inherited['source_type'])
        self.assertIsNone(inherited['source_canonical_type'])  # Must be measured, not fabricated.
        self.assertEqual(before,graph)

    def test_hidden_same_named_field_is_not_guessed_from_the_most_derived_expression(self):
        graph=fixture()
        graph['records']['Public']['record']['storage_fields'][0]['name']='myTransient'
        with self.assertRaisesRegex(ValueError,'Ambiguous'):
            access_plan(graph,{'Public':{}})

    def test_private_receiver_missing_storage_cycle_and_bitfield_are_rejected(self):
        for mutation in ('receiver','storage','cycle','bitfield'):
            with self.subTest(mutation=mutation):
                graph=fixture()
                if mutation=='receiver':graph['records']['Public']['name_accessible']=False
                elif mutation=='storage':graph['records']['Private<T>']['record']['storage_complete']=False
                elif mutation=='cycle':graph['records']['Private<T>']['resolved_storage_bases']=['Public']
                else:graph['records']['Public']['record']['storage_fields'][0]['bitfield']=True
                with self.assertRaises(ValueError):access_plan(graph,{'Public':{}})


if __name__=='__main__':unittest.main()

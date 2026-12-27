from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.persistent_owners import traversal_plan


def leaf(name):return {'canonical_type':name,'declaration_usr':'actual:'+name,'template_arguments':[]}
def handle(name):return {'canonical_type':'opencascade::handle<'+name+'>','template_arguments':[leaf(name)]}
def field(name,info):return {'receiver':'Receiver','declaring_record':'Origin','field':name,'tag':'Tag_'+name,'type_alias':'Alias_'+name,'observed':info}


class PersistentTraversalPlanTests(unittest.TestCase):
    def test_source_neutral_handle_is_only_admitted_with_exact_dynamic_type_rule(self):
        values=[field('string',handle('Text'))]
        with self.assertRaisesRegex(ValueError,'dynamic-type contract'):
            traversal_plan(values,[],{'records':[]},{'records':{}},neutral_contracts=[{'type':'Text'}])
        result=traversal_plan(values,[],{'records':[]},{'records':{}},neutral_contracts=[{'type':'Text','exact_dynamic_type_required':True}])
        self.assertEqual([],result['unmapped_leaf_types'])
        self.assertTrue(result['fields'][0]['operation']['exact_dynamic_type_required'])

    def test_structured_storage_remains_recursive_and_measured_base_usr_must_match(self):
        shape=field('shape',leaf('Shape'))
        shape_fields=[{'receiver':'Shape','declaring_record':'Shape','field':'data','tag':'ShapeTag','type_alias':'ShapeField',
            'observed':handle('PrivatePersistent')}]
        target={'type':'PrivatePersistent','declaration_usr':'actual:PrivatePersistent','value':1}
        result=traversal_plan([shape],[],{'records':[]},{'records':{}},structured_fields=shape_fields,persistent_targets=[target])
        self.assertEqual('structured_storage_value',result['fields'][0]['operation']['role'])
        self.assertEqual('persistent_dynamic_handle',result['fields'][1]['operation']['role'])
        self.assertEqual([],result['unmapped_leaf_types'])
        target['declaration_usr']='wrong-owner'
        with self.assertRaisesRegex(ValueError,'declaration identity changed'):
            traversal_plan([shape],[],{'records':[]},{'records':{}},structured_fields=shape_fields,persistent_targets=[target])

    def test_attribute_identity_uses_real_inheritance_not_a_type_name_prefix(self):
        index={'records':[{'qualified_name':'TrueAttribute','bases':['TDF_Attribute']},
            {'qualified_name':'TDataStd_LooksLikeAttribute','bases':['Standard_Transient']}]}
        result=traversal_plan([field('actual',handle('TrueAttribute')),field('fake',handle('TDataStd_LooksLikeAttribute'))],[],index,{'records':{}})
        self.assertEqual('attribute_dependency',result['fields'][0]['operation']['role'])
        self.assertEqual('unmapped_storage_leaf',result['fields'][1]['operation']['role'])
        self.assertEqual(['TDataStd_LooksLikeAttribute'],result['unmapped_leaf_types'])

    def test_unknown_container_element_remains_a_pending_owner_contract(self):
        element=leaf('BorrowedValue')
        array={'canonical_type':'NCollection_HArray1<BorrowedValue>','declaration_usr':'actual-array','template_arguments':[element]}
        value={'canonical_type':'opencascade::handle<NCollection_HArray1<BorrowedValue>>','template_arguments':[array]}
        result=traversal_plan([field('array',value)],[],{'records':[]},{'records':{}})
        self.assertEqual('owned_array_handle',result['fields'][0]['operation']['role'])
        self.assertEqual(['BorrowedValue'],result['unmapped_leaf_types'])
        self.assertEqual(0,result['new_API_inputs'])

    def test_handle_text_cannot_replace_a_different_or_missing_semantic_argument(self):
        for arguments in ([],[leaf('Wrong')]):
            with self.subTest(arguments=arguments),self.assertRaisesRegex(ValueError,'semantic arguments'):
                traversal_plan([field('value',{'canonical_type':'opencascade::handle<Actual>','template_arguments':arguments})],[],{'records':[]},{'records':{}})

    def test_primitive_and_unmapped_borrowed_storage_are_both_recorded(self):
        result=traversal_plan([field('count',leaf('int')),field('borrowed',leaf('TDF_Label *'))],[],{'records':[]},{'records':{}})
        self.assertEqual(2,result['summary']['measured_fields'])
        self.assertEqual('independent_scalar',result['fields'][0]['operation']['role'])
        self.assertEqual(['TDF_Label *'],result['unmapped_leaf_types'])


if __name__=='__main__':unittest.main()

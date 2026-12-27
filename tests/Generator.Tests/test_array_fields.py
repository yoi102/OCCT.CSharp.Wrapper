from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.array_fields import fixed_array
from occtwrap.emit import emit, _forward, _value
from occtwrap.model import Field, Method, Record, read_json
from occtwrap.policy import Policy


def configuration():
    return {'exclude_types':[], 'type_policy':{'transient_root':'Transient'}}


class ArrayFields(unittest.TestCase):
    def test_nonassignable_copyable_values_use_construction_and_need_safe_temporary_destruction(self):
        value = Record('Value','Value','Value.hxx','Foundation',copyable=True,copy_assignable=False,nothrow_destructible=True)
        self.assertIn('%feature("valuewrapper") Value;', '\n'.join(_value(value,[],{},[],'OCCTBinding::DefaultOwnerPolicy')))
        self.assertIsNone(Policy(configuration(),[value],[]).type_reason('Value'))
        value.copy_assignable = True
        self.assertIn('%feature("valuewrapper") Value;', '\n'.join(_value(value,[],{},[],'OCCTBinding::DefaultOwnerPolicy')))
        value.copy_assignable = False
        value.nothrow_destructible = False
        policy = Policy(configuration(),[value],[])
        self.assertIn('nonthrowing destruction',policy.type_reason('Value'))
        self.assertIsNone(policy.type_reason('const Value &', parameter=True))
        self.assertNotIn('%feature("valuewrapper")', '\n'.join(_value(value,[],{},[],'OCCTBinding::DefaultOwnerPolicy')))

    def test_fixed_canonical_dimensions_are_exact_and_not_pointer_or_unknown_extents(self):
        self.assertEqual(('const Native::Value',[2,3]),fixed_array('const Native::Value[2][3]'))
        self.assertEqual(('double',[3]),fixed_array('double [3]'))
        for spelling in ('int[]','int[N]','int[0]','int *[2]','int (&)[3]','int (*)[3]',
                         'std::array<int, 3>','int[9223372036854775808]'):
            self.assertIsNone(fixed_array(spelling),spelling)

    def test_old_whole_array_traits_cannot_prove_new_element_access(self):
        field = Field('Grid','int[2][3]',canonical_type='int[2][3]',readable=True,writable=True)
        owner = Record('Owner','Owner','Owner.hxx','Foundation',field_declarations=[field])
        bindings = Policy(configuration(),[owner],[]).field_methods(owner)
        self.assertTrue(all('extents have not been measured' in b.reason for b in bindings))
        field.array_extents = [2,3]
        bindings = Policy(configuration(),[owner],[]).field_methods(owner)
        self.assertTrue(all(b.reason is None for b in bindings))
        self.assertEqual(['long long','long long'],[p.type for p in bindings[0].parameters])
        self.assertEqual(['long long','long long','int'],[p.type for p in bindings[1].parameters])

    def test_const_array_does_not_acquire_a_setter(self):
        owner = Record('Owner','Owner','Owner.hxx','Foundation',field_declarations=[
            Field('Values','const int[2]',canonical_type='const int[2]',readable=True,writable=False,array_extents=[2])])
        bindings = Policy(configuration(),[owner],[]).field_methods(owner)
        self.assertEqual(['GetField_Values'],[b.name for b in bindings])
        self.assertEqual('int',bindings[0].result)

    def test_each_dimension_is_checked_before_any_element_is_read_or_written(self):
        owner = Record('Owner','Owner','Owner.hxx','Foundation',field_declarations=[
            Field('Grid','double[2][3]',canonical_type='double[2][3]',readable=True,writable=True,array_extents=[2,3])])
        for binding in Policy(configuration(),[owner],[]).field_methods(owner):
            text = _forward(owner,binding,binding.parameters,binding.name)
            self.assertIn('index0 < 0 || index0 >= 2LL',text)
            self.assertIn('index1 < 0 || index1 >= 3LL',text)
            self.assertLess(text.index('index1 >= 3LL'),text.index('$self->Grid[index0][index1]'))
            self.assertEqual(2,text.count('static_assert(std::extent_v'))
            self.assertIn('throw OCCTBinding::GuardOutOfRange',text)

    def test_extent_helper_does_not_hide_a_native_member(self):
        owner = Record('Owner','Owner','Owner.hxx','Foundation',field_declarations=[
            Field('Data','int[2]',canonical_type='int[2]',readable=True,writable=True,array_extents=[2])],
            methods=[Method('GetField_DataExtent','CXXMethodDecl','int',[],'Owner::GetField_DataExtent()')])
        with self.assertRaisesRegex(ValueError,'extent helper name collides'):
            Policy(configuration(),[owner],[]).field_methods(owner)

    def test_element_slots_are_distinct_from_native_field_and_extent_helpers(self):
        config = read_json(ROOT / 'generator/config/production.json')
        config['concrete_template_types'] = []; config['concrete_template_member_types'] = []  # This diagnostic uses its own bounded declaration index.
        config['exact_native_type_queries'] = False  # No Standard_Transient root in this bounded index; see test_native_type_queries.
        config.pop('required_surface')
        config['type_owner_overrides'] = {}
        config['modules'] = [m for m in config['modules'] if m['name'] == 'Foundation']
        owner = Record('Owner','Owner','Owner.hxx','Foundation',fields=['Data'],field_declarations=[
            Field('Data','int[2]',canonical_type='int[2]',readable=True,writable=True,array_extents=[2])])
        index = {'status':'indexed_not_generated_or_compiled','records':[owner.json()],'enums':[],'aliases':[],'scopes':[]}
        with tempfile.TemporaryDirectory() as temporary:
            plan = emit(ROOT,config,{'modules':config['modules'],'headers':[]},index,Path(temporary))
            self.assertEqual(2,len(plan['members']))
            self.assertTrue(all(m['field_extents'] == [2] for m in plan['members']))
            self.assertEqual(1,plan['coverage']['candidate_public_fields'])
            text = (Path(temporary) / 'interfaces/Foundation.i').read_text(encoding='utf-8')
            self.assertIn('static long long GetField_DataExtent(int dimension)',text)
            self.assertIn('std::extent_v<std::remove_reference_t<decltype(std::declval<Owner&>().Data)>, 0>',text)


if __name__ == '__main__':
    unittest.main()

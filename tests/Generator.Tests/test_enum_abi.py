from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.enum_abi import storage, emit_enum
from occtwrap.policy import Policy


class EnumAbi(unittest.TestCase):
    def test_anonymous_enum_typedef_does_not_invent_a_native_enum_tag(self):
        item = {'name': 'Native::Alias', 'anonymous_typedef': True, 'scoped': False,
                'members': [{'name': 'Low', 'value': -1}, {'name': 'High', 'value': 2}]}
        text = '\n'.join(emit_enum(item))
        self.assertIn('= ::Native::Alias;', text)
        self.assertIn('%rename(Native_Alias)', text)
        self.assertNotIn('enum Alias {', text)
        item.update(nested=True)
        text = '\n'.join(emit_enum(item))
        self.assertIn('using OCCTBindingEnum_', text)
        self.assertIn('= ::Native::Alias;', text)

    def test_fixed_storage_width_and_signedness_preserve_boundary_values(self):
        for native, managed, bits, signed in [('signed char','sbyte',8,True), ('unsigned char','byte',8,False),
            ('short','short',16,True), ('unsigned short','ushort',16,False), ('int','int',32,True),
            ('unsigned int','uint',32,False), ('long long','long',64,True), ('unsigned long long','ulong',64,False)]:
            minimum, maximum = (-(2**(bits-1)), 2**(bits-1)-1) if signed else (0, 2**bits-1)
            enum = {'name':'Storage','fixed_underlying_type':native,'scoped':True,
                    'members':[{'name':'Low','value':minimum},{'name':'High','value':maximum}]}
            with self.subTest(native=native):
                self.assertEqual(managed, storage(enum)['managed'])
                policy = Policy({'exclude_types':[],'type_policy':{'transient_root':'Transient'}},[],[enum])
                self.assertIsNone(policy.type_reason('Storage &', parameter=True))
                if managed != 'int':
                    text='\n'.join(emit_enum(enum))
                    self.assertIn('std::is_signed<std::underlying_type_t<Storage>>',text)
                    self.assertIn('ref '+managed,text)
                    self.assertNotIn('reinterpret_cast',text)
                enum['members'][1]['value']=maximum+1
                self.assertIsNone(storage(enum))

    def test_long_width_is_rid_specific_and_unmeasured_large_default_enum_is_rejected(self):
        item={'name':'NativeLong','fixed_underlying_type':'unsigned long','members':[{'name':'Small','value':1}]}
        self.assertEqual('uint',storage(item,'win-x64')['managed'])
        self.assertEqual('ulong',storage(item,'linux-x64')['managed'])
        self.assertIsNone(storage({'name':'Unknown','members':[{'name':'Large','value':2**40}]}))

    def test_measured_storage_supports_large_default_and_char_bool_without_guessing(self):
        for native, bits, signed, managed in [(None,64,False,'ulong'), ('char',8,True,'sbyte'),
                                             ('char',8,False,'byte'), ('bool',8,False,'byte')]:
            item = {'name': 'Measured', 'fixed_underlying_type': native, 'members': [{'name': 'Value', 'value': 1}],
                    'measured_abi': {'bits': bits, 'signed': signed}}
            self.assertEqual(managed, storage(item)['managed'])
            item.pop('measured_abi')
            if native is not None:
                self.assertIsNone(storage(item))
        item = {'name': 'Large', 'members': [{'name': 'Value', 'value': 2**63}], 'measured_abi': {'bits': 64, 'signed': False}}
        self.assertEqual('ulong', storage(item)['managed'])
        item['measured_abi']['bits'] = 128
        self.assertIsNone(storage(item))
        inconsistent = {'name': 'Mismatch', 'fixed_underlying_type': 'unsigned short', 'members': [],
                        'measured_abi': {'bits': 16, 'signed': True}}
        self.assertIsNone(storage(inconsistent))

    def test_full_uint64_and_signed_min_literals_are_explicit_managed_constants(self):
        unsigned='\n'.join(emit_enum({'name':'Flags','scoped':True,'fixed_underlying_type':'unsigned long long',
                                     'members':[{'name':'All','value':2**64-1}]}))
        self.assertIn('%csconstvalue("18446744073709551615UL") Flags::All;',unsigned)
        signed='\n'.join(emit_enum({'name':'Signed','scoped':True,'fixed_underlying_type':'long long',
                                   'members':[{'name':'Low','value':-(2**63)}]}))
        self.assertIn('(-9223372036854775807L - 1L)',signed)
        self.assertIn('(-9223372036854775807LL - 1LL)',signed)

    def test_nested_enum_keeps_native_identity_without_inventing_an_owner_namespace(self):
        item = {'name': 'Library::Owner::Mode', 'nested': True, 'scoped': True,
                'fixed_underlying_type': 'unsigned long long', 'members': [{'name': 'All', 'value': 2**64-1}]}
        text = '\n'.join(emit_enum(item))
        self.assertIn('= ::Library::Owner::Mode;', text)
        self.assertIn('%rename(Library_Owner_Mode)', text)
        self.assertNotIn('namespace Owner', text)
        self.assertIn('ref Library_Owner_Mode', text)
        self.assertIn('static_cast<Library::Owner::Mode>(*$input)', text)
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [], [item])
        self.assertIsNone(policy.type_reason('Library::Owner::Mode &', parameter=True))
        dependent = {**item, 'template': True}
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Transient'}}, [], [dependent])
        self.assertIn('instantiation', policy.type_reason('Library::Owner::Mode &', parameter=True))


if __name__=='__main__':unittest.main()

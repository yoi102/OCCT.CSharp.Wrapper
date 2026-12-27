from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.owner_neutral import prove
from occtwrap.model import Record,Field


def row(name,fields=(),bases=()):
    return Record(name,name,name+'.hxx','Foundation',storage_complete=True,storage_bases=list(bases),storage_fields=list(fields)).json()


class OwnerNeutralStorageTests(unittest.TestCase):
    def test_nested_inline_arrays_and_measured_enums_are_owner_neutral(self):
        records={'Value':row('Value',[Field('matrix','double[3][3]',canonical_type='double[3][3]'),
            Field('kind','Kind',canonical_type='Kind')])}
        proof=prove('Value',records,{'Kind':{'header':'Kind.hxx','measured_abi':{'width':32}}},{})
        self.assertEqual({'Value','Kind'},proof['declarations'].keys())

    def test_owned_value_requires_an_existing_exact_storage_contract(self):
        records={'Text':row('Text',[Field('buffer','char *',canonical_type='char *')]),
            'Holder':row('Holder',[Field('text','Text',canonical_type='Text')])}
        with self.assertRaisesRegex(ValueError,'requiring traversal'):prove('Holder',records,{}, {})
        proof=prove('Holder',records,{}, {'Text':{'type':'Text','semantics':'already_qualified_owned_storage'}})
        self.assertEqual('qualified_owned_value',proof['declarations']['Text']['kind'])

    def test_shape_like_record_with_a_generic_persistent_handle_is_not_neutral(self):
        records={'Shape':row('Shape',[Field('data','opencascade::handle<Persistent>',canonical_type='opencascade::handle<Persistent>')])}
        with self.assertRaisesRegex(ValueError,'Handle requiring traversal'):prove('Shape',records,{}, {})

    def test_reference_and_missing_semantic_field_cannot_be_stripped_to_scalar(self):
        for value in ('int &',None):
            records={'Value':row('Value',[Field('field','int',canonical_type=value)])}
            with self.assertRaises(ValueError):prove('Value',records,{}, {})

    def test_intrusive_root_must_keep_its_exact_nonborrowed_storage_shape(self):
        records={'Standard_Transient':row('Standard_Transient',[Field('myRefCount_','std::atomic<int>',canonical_type='std::atomic<int>')]),
            'Value':row('Value',bases=['Standard_Transient'])}
        self.assertIn('Standard_Transient',prove('Value',records,{}, {})['declarations'])
        records['Standard_Transient']['storage_fields'].append(Field('owner','void *',canonical_type='void *'))
        with self.assertRaisesRegex(ValueError,'root storage changed'):prove('Value',records,{}, {})


if __name__=='__main__':unittest.main()

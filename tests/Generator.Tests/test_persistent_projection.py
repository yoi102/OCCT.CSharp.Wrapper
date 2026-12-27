from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import sys
import unittest
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'generator'))
from occtwrap.model import Record,Method
from occtwrap.persistent_templates import public_subjects,validate_public_subject,project_public_inheritance
from occtwrap.emit import emit


def method(owner,name,access='public',kind='CXXMethodDecl'):
    return asdict(Method(name,kind,'void',[],owner+'::'+name+'()',access=access))


def fixture():
    def row(name,bases=(),methods=(),public=True):
        native=Record(name,name,'Family.hxx','OCAF',bases=list(bases),storage_bases=list(bases),
            storage_complete=True,methods=[]).json()
        native['methods']=list(methods)
        return {'record':native,'resolved_storage_bases':list(bases),'name_accessible':public,
            'source_kind':'original_concrete_AST','origin':[{'node_id':name}]}
    nodes={
        'Standard_Transient':row('Standard_Transient'),
        'Anchor':row('Anchor',['Standard_Transient']),
        'Private<T>':row('Private<T>',['Anchor'],[
            method('Private<T>','Inherited'),method('Private<T>','Hidden','private'),
            method('Private<T>','Private','public','CXXConstructorDecl')],public=False),
        'Public':row('Public',['Private<T>'],[method('Public','Own')])}
    return {'status':'complete_original_AST_inheritance_replay_not_proxy_or_ownership_qualification','records':nodes,'roots':['Public']}


def measured(graph):
    subjects=public_subjects(graph)
    for row in subjects.values():
        row.update(traits_measured=True,copyable=False,public_destructor=True,default_constructible=False,
            heap_deletable=True,copy_assignable=False,nothrow_destructible=True)
    return subjects


class PersistentProjectionTests(unittest.TestCase):
    def test_prepared_family_cannot_enter_production_before_owner_qualification(self):
        graph=fixture()
        view=project_public_inheritance(graph,measured(graph))
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'not-published'
            with self.assertRaisesRegex(ValueError,'ownership qualification before emit'):
                emit(Path(directory),{}, {}, {'status':'indexed_not_generated_or_compiled','records':list(view.values())},path)
            self.assertFalse(path.exists())

    def test_private_types_never_become_trait_subjects(self):
        graph=fixture()
        subjects=public_subjects(graph)
        self.assertEqual({'Public','Anchor'},subjects.keys())
        self.assertFalse(validate_public_subject(graph['records']['Private<T>']['record'],graph))
        self.assertTrue(all(row['transient'] for row in subjects.values()))

    def test_inherited_public_declaration_origin_survives_without_a_private_proxy(self):
        graph=fixture()
        before=deepcopy(graph)
        view=project_public_inheritance(graph,measured(graph))
        self.assertEqual(['Anchor'],view['Public']['bases'])
        methods={row['name']:row for row in view['Public']['methods']}
        self.assertEqual({'Inherited','Own'},methods.keys())
        self.assertEqual('Private<T>::Inherited()',methods['Inherited']['signature'])
        self.assertNotIn('Private<T>',view)
        self.assertIn('Hidden',view['Public']['hidden_names'])
        self.assertEqual(before,graph)

    def test_actual_derived_name_hiding_wins_over_an_inherited_private_base_method(self):
        graph=fixture()
        graph['records']['Public']['record']['methods'].append(method('Public','Inherited','private'))
        view=project_public_inheritance(graph,measured(graph))
        matches=[row for row in view['Public']['methods'] if row['name']=='Inherited']
        self.assertEqual(1,len(matches))
        self.assertEqual('private',matches[0]['access'])
        self.assertEqual('Public::Inherited()',matches[0]['signature'])

    def test_changed_original_declaration_and_missing_traits_are_rejected(self):
        graph=fixture()
        for mutation in ('declaration','traits','transient'):
            with self.subTest(mutation=mutation):
                subjects=measured(graph)
                if mutation=='declaration':subjects['Public']['methods'].append(method('Public','Invented'))
                elif mutation=='traits':subjects['Public']['traits_measured']=False
                else:subjects['Public']['transient']=False
                with self.assertRaises(ValueError):project_public_inheritance(graph,subjects)

    def test_unsupported_nonpublic_and_repeated_base_paths_are_not_silently_flattened(self):
        for mutation in ('private_edge','repeat'):
            with self.subTest(mutation=mutation):
                graph=fixture()
                if mutation=='private_edge':graph['records']['Private<T>']['record']['bases']=[]
                else:
                    graph['records']['Public']['resolved_storage_bases'].append('Anchor')
                    graph['records']['Public']['record']['bases'].append('Anchor')
                    graph['records']['Public']['record']['storage_bases'].append('Anchor')
                with self.assertRaises(ValueError):project_public_inheritance(graph,measured(graph))


if __name__=='__main__':unittest.main()

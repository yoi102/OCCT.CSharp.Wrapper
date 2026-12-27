"""W6: reviewed result values are copied by default construction plus copy assignment."""
from copy import deepcopy
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'generator'))
from occtwrap.assignment_copies import qualify, typemaps, POLICY  # noqa: E402
from occtwrap.emit import _forward  # noqa: E402
from occtwrap.model import Method, Parameter, Record, sha256  # noqa: E402
from occtwrap.policy import Policy  # noqa: E402

BASE = 'IntRes2d_Intersection'
TRAITS = {'traits_measured': True, 'default_constructible': True, 'copy_assignable': True, 'copyable': True,
          'public_destructor': True, 'heap_deletable': True, 'nothrow_destructible': True}


def method(owner, name, kind, parameters=(), access='public', deleted=False):
    types = ','.join(parameters)
    return {'name': name, 'kind': kind, 'signature': owner + '::' + name + '(' + types + ')', 'access': access,
            'deleted': deleted, 'parameters': [{'name': 'p' + str(i), 'type': t, 'default': None} for i, t in enumerate(parameters)]}


def record(name, bases, methods=(), **traits):
    return {'name': name, 'qualified_name': name, 'module': 'Modeling', 'header': name + '.hxx', 'bases': list(bases),
            'methods': list(methods), 'storage_fields': [], 'storage_complete': True, 'abstract': False, 'template': False,
            **TRAITS, **traits}


class AssignmentCopies(unittest.TestCase):
    def fixture(self, root):
        header, inline = root / (BASE + '.hxx'), root / (BASE + '.lxx')
        header.write_text('class IntRes2d_Intersection { protected: IntRes2d_Intersection& operator=(const IntRes2d_Intersection&) = default; };')
        inline.write_text('inline IntRes2d_Intersection::IntRes2d_Intersection(const IntRes2d_Intersection& Other) { done = reverse = false; }')
        (root / 'FILES.cmake').write_text('set(OCCT_IntRes2d_FILES IntRes2d_Intersection.hxx IntRes2d_Intersection.lxx)')
        base = record(BASE, [], [method(BASE, BASE, 'CXXConstructorDecl', access='protected'),
                                 method(BASE, BASE, 'CXXConstructorDecl', ['const IntRes2d_Intersection &'], access='protected'),
                                 method(BASE, 'operator=', 'CXXMethodDecl', ['const IntRes2d_Intersection &'], access='protected')])
        base['storage_fields'] = [{'name': 'done', 'type': 'bool'}, {'name': 'reverse', 'type': 'bool'}]
        ginter = record('Geom2dInt_GInter', [BASE], [method('Geom2dInt_GInter', 'Geom2dInt_GInter', 'CXXConstructorDecl')])
        hatch = record('Geom2dHatch_Intersector', ['Geom2dInt_GInter'])
        other = record('gp_Pnt2d', [])
        index = {'records': [base, ginter, hatch, other]}
        discovery = {'headers': [{'include': BASE + '.hxx', 'path': str(header), 'sha256': sha256(header), 'package': 'IntRes2d'}]}
        manifest = {'families': [{'base': BASE, 'module': 'Modeling', 'header': BASE + '.hxx',
                                  'storage_fields': {'done': 'bool', 'reverse': 'bool'},
                                  'copy_constructor': BASE + '::' + BASE + '(const IntRes2d_Intersection &)',
                                  'copy_assignment': BASE + '::operator=(const IntRes2d_Intersection &)', 'access': 'protected',
                                  'sources': [{'header': BASE + '.hxx', 'file': BASE + '.hxx', 'sha256': sha256(header)},
                                              {'header': BASE + '.hxx', 'file': BASE + '.lxx', 'sha256': sha256(inline)}],
                                  'derived': ['Geom2dHatch_Intersector', 'Geom2dInt_GInter'], 'reason': 'reviewed'}]}
        return index, discovery, {'assignment_copy_returns': True}, manifest

    def test_reviewed_family_is_qualified_without_changing_the_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            index, discovery, config, manifest = self.fixture(Path(tmp))
            before = deepcopy(index)
            rows = qualify(index, discovery, config, manifest)
            self.assertEqual(before, index)
            self.assertEqual({'Geom2dInt_GInter', 'Geom2dHatch_Intersector'}, set(rows))
            self.assertEqual({POLICY}, {row['policy'] for row in rows.values()})
            self.assertEqual({}, qualify(index, discovery, {}, manifest))

    def test_drift_and_unreviewed_copy_semantics_are_rejected(self):
        for kind in ('source', 'storage', 'base-copy', 'base-access', 'own-copy', 'own-assign', 'trait', 'abstract',
                     'unreviewed', 'missing', 'two-bases', 'not-listed'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                index, discovery, config, manifest = self.fixture(Path(tmp))
                records = {row['qualified_name']: row for row in index['records']}
                family = manifest['families'][0]
                if kind == 'source':
                    family['sources'][1]['sha256'] = '0' * 64
                elif kind == 'storage':
                    records[BASE]['storage_fields'].append({'name': 'extra', 'type': 'int'})
                elif kind == 'base-copy':
                    records[BASE]['methods'].pop(1)
                elif kind == 'base-access':
                    records[BASE]['methods'][2]['access'] = 'public'
                elif kind == 'own-copy':
                    records['Geom2dInt_GInter']['methods'].append(
                        method('Geom2dInt_GInter', 'Geom2dInt_GInter', 'CXXConstructorDecl', ['const Geom2dInt_GInter &']))
                elif kind == 'own-assign':
                    records['Geom2dInt_GInter']['methods'].append(
                        method('Geom2dInt_GInter', 'operator=', 'CXXMethodDecl', ['const Geom2dInt_GInter &']))
                elif kind == 'trait':
                    records['Geom2dHatch_Intersector']['default_constructible'] = False
                elif kind == 'abstract':
                    records['Geom2dHatch_Intersector']['abstract'] = True
                elif kind == 'unreviewed':
                    index['records'].append(record('HLRBRep_CInter', [BASE]))
                elif kind == 'missing':
                    family['derived'].append('IntCurve_IntConicConic')
                elif kind == 'two-bases':
                    records['Geom2dHatch_Intersector']['bases'].append('gp_Pnt2d')
                    family['derived'].remove('Geom2dHatch_Intersector')
                    records['Geom2dInt_GInter']['bases'] = [BASE, 'gp_Pnt2d']
                elif kind == 'not-listed':
                    family['derived'] = ['Geom2dInt_GInter']
                with self.assertRaises(ValueError):
                    qualify(index, discovery, config, manifest)

    def test_copied_return_uses_the_assignment_carrier_and_the_original_call(self):
        result = Record('Geom2dInt_GInter', 'Geom2dInt_GInter', 'Geom2dInt_GInter.hxx', 'Modeling',
                        traits_measured=True, default_constructible=True, copy_assignable=True)
        owner = Record('Geom2dAPI_InterCurveCurve', 'Geom2dAPI_InterCurveCurve', 'Geom2dAPI_InterCurveCurve.hxx', 'Modeling')
        policy = Policy({'exclude_types': [], 'type_policy': {'transient_root': 'Standard_Transient'}}, [result, owner], [])
        intersector = Method('Intersector', 'CXXMethodDecl', 'const Geom2dInt_GInter &', [],
                             'Geom2dAPI_InterCurveCurve::Intersector() const', const=True)
        plain = policy.method(owner, intersector)
        self.assertTrue(plain.copy_return)
        self.assertIsNone(plain.assignment_copy)
        self.assertIn('Geom2dInt_GInter Intersector() const { return $self->Intersector(); }', _forward(owner, plain, [], 'Intersector'))
        policy.assignment_copies = {'Geom2dInt_GInter': {'type': 'Geom2dInt_GInter', 'policy': POLICY}}
        binding = policy.method(owner, intersector)
        self.assertEqual('Geom2dInt_GInter', binding.assignment_copy['type'])
        code = _forward(owner, binding, [], 'Intersector')
        self.assertIn('OCCTBinding::AssignedCopy<Geom2dInt_GInter> Intersector() const', code)
        self.assertIn('return OCCTBinding::AssignedCopy<Geom2dInt_GInter>::From($self->Intersector());', code)
        self.assertNotIn('return $self->Intersector();', code)
        # Only the copied value result is carried; the reviewed type as a parameter is unchanged.
        take = Method('Take', 'CXXMethodDecl', 'void', [Parameter('value', 'const Geom2dInt_GInter &')],
                      'Geom2dAPI_InterCurveCurve::Take(const Geom2dInt_GInter &)')
        self.assertIsNone(policy.method(owner, take).assignment_copy)

    def test_typemaps_mirror_the_value_publication_of_the_record(self):
        self.assertEqual('OCCT_ASSIGNED_COPY_RETURN(Geom2dInt_GInter)', typemaps('Geom2dInt_GInter', 'OCCTBinding::DefaultOwnerPolicy', False))
        self.assertEqual('OCCT_TRACKED_ASSIGNED_COPY_RETURN(Geom2dInt_GInter, OCCTBinding::DefaultOwnerPolicy)',
                         typemaps('Geom2dInt_GInter', 'OCCTBinding::DefaultOwnerPolicy', True))
        interface = (ROOT / 'generator/interfaces/common/AssignedCopies.i').read_text(encoding='utf-8')
        untracked = interface.split('%define OCCT_ASSIGNED_COPY_RETURN(T)')[1].split('%enddef')[0]
        tracked = interface.split('%define OCCT_TRACKED_ASSIGNED_COPY_RETURN(T, POLICY)')[1].split('%enddef')[0]
        for text in (untracked, tracked):
            self.assertIn('$1.Release()', text)
            self.assertIn('RegisterViewProxy', text)
            self.assertNotIn('new T(', text)
        self.assertNotIn('TrackProxy', untracked)
        self.assertIn('TrackProxy< T, POLICY >', tracked)
        native = (ROOT / 'native/common/BindingAssignedCopy.hxx').read_text(encoding='utf-8')
        self.assertIn('aResult.myValue.reset(new T());', native)
        self.assertIn('*aResult.myValue = theOriginal;', native)
        self.assertNotIn('new T(theOriginal)', native)

    def test_production_manifest_pins_the_complete_family(self):
        manifest = json.loads((ROOT / 'generator/config/assignment-copy-returns.json').read_text(encoding='utf-8'))
        family = manifest['families'][0]
        self.assertEqual(BASE, family['base'])
        self.assertEqual(15, len(set(family['derived'])))
        self.assertIn('Geom2dInt_GInter', family['derived'])
        for name in ('production.json', 'production-gles.json'):
            self.assertIs(True, json.loads((ROOT / 'generator/config' / name).read_text(encoding='utf-8'))['assignment_copy_returns'])


if __name__ == '__main__':
    unittest.main()

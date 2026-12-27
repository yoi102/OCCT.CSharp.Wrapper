import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'generator'))
from occtwrap.occt_throws import Source, always_throws, parameters_of, same_types

HEADER = '''
class Rep_Base : public Standard_Transient
{
public:
  Standard_EXPORT virtual const Handle(Curve)& Curve() const;
  Standard_EXPORT virtual void Curve(const Handle(Curve)& theCurve);
  virtual int Order(const int theA, const NCollection_Map<int, int>& theB) const { throw Standard_NoSuchObject("a } b"); }
  int Kind() const { if (myKind < 0) { throw Standard_OutOfRange("Kind"); } return myKind; }
private:
  int myKind;
};
class Rep_Line : public Rep_Base
{
public:
  Standard_EXPORT const Handle(Curve)& Curve() const override;
};
class Rep_Point final : public Rep_Base
{
};
'''
CODE = '''
const Handle(Curve)& Rep_Base::Curve() const
{
  // a comment with a brace {
  throw Standard_DomainError("Rep_Base");
}
void Rep_Base::Curve(const Handle(Curve)& theCurve)
{
  (void)theCurve;
  throw Standard_DomainError("Rep_Base");
}
const Handle(Curve)& Rep_Line::Curve() const
{
  return myCurve;
}
'''


class OcctThrows(unittest.TestCase):
    def setUp(self):
        self.source = Source()
        self.source.read(HEADER, True)
        self.source.read(CODE, False)

    def test_a_class_without_its_own_definition_runs_the_throwing_one_of_its_base(self):
        self.assertEqual(('always', 'Rep_Base', []), self.source.judge('Rep_Point', 'Rep_Base::Curve() const'))

    def test_a_base_whose_derived_class_works_needs_another_receiver(self):
        self.assertEqual(('other_receiver', 'Rep_Base', ['Rep_Line']), self.source.judge('Rep_Base', 'Rep_Base::Curve() const'))
        self.assertIsNone(self.source.judge('Rep_Line', 'Rep_Base::Curve() const'))

    def test_overloads_are_told_apart_by_their_parameters(self):
        self.assertEqual('always', self.source.judge('Rep_Line', 'Rep_Base::Curve(const opencascade::handle<Curve> &)')[0])
        self.assertEqual('always', self.source.judge('Rep_Point', 'Rep_Base::Order(const int,const NCollection_Map<int, int> &) const')[0])

    def test_a_conditional_throw_or_an_unknown_member_is_not_judged(self):
        self.assertIsNone(self.source.judge('Rep_Point', 'Rep_Base::Kind() const'))
        self.assertIsNone(self.source.judge('Rep_Point', 'Rep_Base::Missing() const'))
        self.assertIsNone(self.source.judge('Rep_Point', None))

    def test_overloads_with_as_many_parameters_are_told_apart_by_type(self):
        source = Source()
        source.read('''
void Ext::Perform(const gp_Pln& S1, const gp_Pln& S2) { myDone = true; }
void Ext::Perform(const gp_Pln& S1, const gp_Cone& S2) { myDone = false; if (a) { b(); } throw Standard_NotImplemented(); }
''', False)
        self.assertIsNone(source.judge('Ext', 'Ext::Perform(const gp_Pln &,const gp_Pln &)'))
        self.assertEqual('always', source.judge('Ext', 'Ext::Perform(const gp_Pln &,const gp_Cone &)')[0])

    def test_helpers(self):
        self.assertEqual([0, 0, 1, 2], [len(parameters_of(p)) for p in ('', ' void ', 'const A<int, int>& a', 'int a, B<C<int, int>> b')])
        self.assertTrue(same_types(('const opencascade::handle<Geom_Curve> &',), ('const occ::handle<Geom_Curve>& theCurve',)))
        self.assertFalse(same_types(('const gp_Pln &',), ('const gp_Cone& S',)))
        self.assertTrue(always_throws(' (void)a; ; throw X();'))
        self.assertTrue(always_throws('if (a) { b(); } Standard_DomainError::Raise("x");'))
        for body in ('if (a) throw X();', 'if (a) { throw X(); }', 'if (a) return; throw X();', 'switch (a) { case 1: return b; } throw X();', 'if (a) b(); else throw X();'):
            self.assertFalse(always_throws(body), body)


if __name__ == '__main__':
    unittest.main()

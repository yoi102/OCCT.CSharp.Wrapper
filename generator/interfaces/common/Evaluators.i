#ifndef OCCT_EVALUATORS_I
#define OCCT_EVALUATORS_I
// A C# delegate as one of OCCT's abstract evaluator classes (D184, docs/evaluator-callbacks.md). The public C#
// constructor takes the delegate; the native one, with the key and the two entry points, stays internal.
%define OCCT_MANAGED_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%csmethodmodifiers OCCTBinding::EVALUATOR::EVALUATOR "internal";
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
%typemap(cscode) OCCTBinding::EVALUATOR "
  public EVALUATOR(FUNCTION function) : this(TABLE.Add(function), EvaluatorTable.Dispatch, EvaluatorTable.Release) { }
";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR(unsigned long long key, unsigned long long dispatch, unsigned long long release);
  ~EVALUATOR();
};
}
%enddef
// D187: math function classes that also take their numbers of variables (and of equations).
%define OCCT_MANAGED_VARIABLES_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%csmethodmodifiers OCCTBinding::EVALUATOR::EVALUATOR "internal";
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
%typemap(cscode) OCCTBinding::EVALUATOR "
  public EVALUATOR(int variableCount, FUNCTION function) : this(TABLE.Add(function), EvaluatorTable.Dispatch, EvaluatorTable.Release, variableCount) { }
";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR(unsigned long long key, unsigned long long dispatch, unsigned long long release, int variables);
  ~EVALUATOR();
};
}
%enddef
%define OCCT_MANAGED_EQUATIONS_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%csmethodmodifiers OCCTBinding::EVALUATOR::EVALUATOR "internal";
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
%typemap(cscode) OCCTBinding::EVALUATOR "
  public EVALUATOR(int variableCount, int equationCount, FUNCTION function) : this(TABLE.Add(function), EvaluatorTable.Dispatch, EvaluatorTable.Release, variableCount, equationCount) { }
";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR(unsigned long long key, unsigned long long dispatch, unsigned long long release, int variables, int equations);
  ~EVALUATOR();
};
}
%enddef
// D190: a curve to fit, which also takes its numbers of 3D and 2D points and its interval.
%define OCCT_MANAGED_POINTS_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%csmethodmodifiers OCCTBinding::EVALUATOR::EVALUATOR "internal";
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
%typemap(cscode) OCCTBinding::EVALUATOR "
  public EVALUATOR(int points3d, int points2d, double firstParameter, double lastParameter, FUNCTION function)
      : this(TABLE.Add(function), EvaluatorTable.Dispatch, EvaluatorTable.Release, points3d, points2d, firstParameter, lastParameter) { }
";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR(unsigned long long key, unsigned long long dispatch, unsigned long long release, int points3d, int points2d, double first, double last);
  ~EVALUATOR();
};
}
%enddef
// D190: the helpers of Poly_MakeLoops2D and Poly_MakeLoops3D: the links at each node, and delegates for the directions.
%define OCCT_MANAGED_LOOPS2D_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%exception OCCTBinding::EVALUATOR::AddLink { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::ClearLinks { OCCT_AUTO_EXCEPTION(;) }
%csmethodmodifiers OCCTBinding::EVALUATOR::EVALUATOR "internal";
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
%typemap(cscode) OCCTBinding::EVALUATOR "
  public EVALUATOR(FUNCTION tangent) : this(TABLE.Add(tangent), EvaluatorTable.Dispatch, EvaluatorTable.Release) { }
";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR(unsigned long long key, unsigned long long dispatch, unsigned long long release);
  ~EVALUATOR();
  void AddLink(int node1, int node2);
  void ClearLinks();
};
}
%enddef
%define OCCT_MANAGED_LOOPS3D_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%exception OCCTBinding::EVALUATOR::AddLink { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::ClearLinks { OCCT_AUTO_EXCEPTION(;) }
%csmethodmodifiers OCCTBinding::EVALUATOR::EVALUATOR "internal";
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
%typemap(cscode) OCCTBinding::EVALUATOR "
  public EVALUATOR(FUNCTION tangent, PolyLoopsNormal3d normal) : this(TABLE.Add(tangent, normal), EvaluatorTable.Dispatch, EvaluatorTable.Release) { }
";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR(unsigned long long key, unsigned long long dispatch, unsigned long long release);
  ~EVALUATOR();
  void AddLink(int node1, int node2);
  void ClearLinks();
};
}
%enddef
// D190: BVH_BuildTool, whose managed failures cannot leave OCCT's thread.
%define OCCT_MANAGED_STEP_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%exception OCCTBinding::EVALUATOR::FirstFailure { OCCT_AUTO_EXCEPTION(;) }
%csmethodmodifiers OCCTBinding::EVALUATOR::EVALUATOR "internal";
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
%typemap(cscode) OCCTBinding::EVALUATOR "
  public EVALUATOR(FUNCTION step) : this(TABLE.Add(step), EvaluatorTable.Dispatch, EvaluatorTable.Release) { }
";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR(unsigned long long key, unsigned long long dispatch, unsigned long long release);
  ~EVALUATOR();
  std::string FirstFailure() const;
};
}
%enddef
// D190: RWObj_IShapeReceiver without managed code: it keeps what OCCT hands over.
%define OCCT_MANAGED_SHAPES_EVALUATOR(EVALUATOR, BASE, FUNCTION, TABLE)
%rename(EVALUATOR) OCCTBinding::EVALUATOR;
%exception OCCTBinding::EVALUATOR::EVALUATOR { OCCT_AUTO_CONSTRUCTOR_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::~EVALUATOR() { OCCT_AUTO_DESTRUCTOR_EXCEPTION }
%exception OCCTBinding::EVALUATOR::Size { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::Clear { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::Shape { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::Name { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::HasMaterial { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::Material { OCCT_AUTO_EXCEPTION(;) }
%exception OCCTBinding::EVALUATOR::IsRootShape { OCCT_AUTO_EXCEPTION(;) }
%typemap(csclassmodifiers) OCCTBinding::EVALUATOR "public sealed class";
namespace OCCTBinding {
class EVALUATOR : public BASE {
public:
  EVALUATOR();
  ~EVALUATOR();
  int Size() const;
  void Clear();
  TopoDS_Shape Shape(int index) const;
  TCollection_AsciiString Name(int index) const;
  bool HasMaterial(int index) const;
  RWObj_Material Material(int index) const;
  bool IsRootShape(int index) const;
};
}
%enddef
#endif

#pragma once
#include "EvaluatorCallbacks.hxx"
#include <AdvApp2Var_EvaluatorFunc2Var.hxx>
#include <AdvApprox_EvaluatorFunction.hxx>
#include <AppCont_Function.hxx>
#include <NCollection_Array1.hxx>
#include <gp_Pnt.hxx>
#include <gp_Pnt2d.hxx>
#include <gp_Vec.hxx>
#include <gp_Vec2d.hxx>
#include <vector>

namespace OCCTBinding
{
class AdvApproxEvaluator final : public AdvApprox_EvaluatorFunction
{
public:
  AdvApproxEvaluator(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  void Evaluate(int*    theDimension,
                double  theStartEnd[2],
                double* theParameter,
                int*    theDerivativeRequest,
                double* theResult,
                int*    theErrorCode) override
  {
    EvaluatorCall aCall;
    aCall.StartEnd       = theStartEnd;
    aCall.Parameters     = theParameter;
    aCall.ParameterCount = 1;
    aCall.Result         = theResult;
    aCall.ResultCount    = *theDimension;
    aCall.Order          = *theDerivativeRequest;
    *theErrorCode        = myLink.Evaluate(aCall);
  }

private:
  EvaluatorLink myLink;
};

class AdvApp2VarEvaluator final : public AdvApp2Var_EvaluatorFunc2Var
{
public:
  AdvApp2VarEvaluator(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  void Evaluate(int*    theDimension,
                double* theUStartEnd,
                double* theVStartEnd,
                int*    theFavorIso,
                double* theConstParam,
                int*    theNbParams,
                double* theParameters,
                int*    theUOrder,
                int*    theVOrder,
                double* theResult,
                int*    theErrorCode) const override
  {
    EvaluatorCall aCall;
    aCall.StartEnd       = theUStartEnd;
    aCall.SecondStartEnd = theVStartEnd;
    aCall.Parameters     = theParameters;
    aCall.ParameterCount = *theNbParams;
    aCall.Constant       = *theConstParam;
    aCall.Result         = theResult;
    aCall.ResultCount    = static_cast<std::int64_t>(*theDimension) * *theNbParams;
    aCall.Order          = *theUOrder;
    aCall.SecondOrder    = *theVOrder;
    aCall.Favor          = *theFavorIso;
    *theErrorCode        = myLink.Evaluate(aCall);
  }

private:
  EvaluatorLink myLink;
};

// D190: the curves that Approx_FitAndDivide and AppCont_LeastSquare fit: some 3D and some 2D points (or their
// derivatives) at one parameter. They are copied out of the delegate's buffer, so the arrays' bounds do not matter.
class AppContEvaluator final : public AppCont_Function
{
public:
  AppContEvaluator(unsigned long long theKey,
                   unsigned long long theDispatch,
                   unsigned long long theRelease,
                   int                thePoints3d,
                   int                thePoints2d,
                   double             theFirst,
                   double             theLast)
      : myLink(theKey, theDispatch, theRelease),
        myFirst(theFirst),
        myLast(theLast)
  {
    if (thePoints3d < 0 || thePoints2d < 0 || (thePoints3d == 0 && thePoints2d == 0))
      throw std::invalid_argument("A managed function to fit needs at least one 3D or 2D point");
    if (!(theFirst < theLast))
      throw std::invalid_argument("A managed function to fit needs a first parameter below its last one");
    myNbPnt   = thePoints3d;
    myNbPnt2d = thePoints2d;
  }

  double FirstParameter() const override { return myFirst; }

  double LastParameter() const override { return myLast; }

  bool Value(const double theU, NCollection_Array1<gp_Pnt2d>& thePnt2d, NCollection_Array1<gp_Pnt>& thePnt) const override
  {
    return evaluate(theU, 0, thePnt2d, thePnt);
  }

  bool D1(const double theU, NCollection_Array1<gp_Vec2d>& theVec2d, NCollection_Array1<gp_Vec>& theVec) const override
  {
    return evaluate(theU, 1, theVec2d, theVec);
  }

private:
  template <class Planar, class Spatial>
  bool evaluate(const double theU, const int theOrder, NCollection_Array1<Planar>& thePlanar, NCollection_Array1<Spatial>& theSpatial) const
  {
    // OCCT passes arrays of one element where the function has no points of that kind.
    if ((myNbPnt > 0 && theSpatial.Length() != myNbPnt) || (myNbPnt2d > 0 && thePlanar.Length() != myNbPnt2d))
      throw std::invalid_argument("The array filled by a managed function to fit has the wrong length");
    std::vector<double> aResult(static_cast<size_t>(myNbPnt) * 3 + static_cast<size_t>(myNbPnt2d) * 2);
    EvaluatorCall       aCall;
    aCall.Parameters     = &theU;
    aCall.ParameterCount = 1;
    aCall.Result         = aResult.data();
    aCall.ResultCount    = static_cast<std::int64_t>(aResult.size());
    aCall.Order          = theOrder;
    aCall.SecondOrder    = myNbPnt * 3;
    if (myLink.Evaluate(aCall) != 0)
      return false;
    const double* aValue = aResult.data();
    for (int anIndex = 0; anIndex < myNbPnt; ++anIndex, aValue += 3)
      theSpatial(theSpatial.Lower() + anIndex) = Spatial(aValue[0], aValue[1], aValue[2]);
    for (int anIndex = 0; anIndex < myNbPnt2d; ++anIndex, aValue += 2)
      thePlanar(thePlanar.Lower() + anIndex) = Planar(aValue[0], aValue[1]);
    return true;
  }

  EvaluatorLink myLink;
  const double  myFirst;
  const double  myLast;
};
} // namespace OCCTBinding

#pragma once
#include <BSplCLib_EvaluatorFunction.hxx>
#include <BSplSLib_EvaluatorFunction.hxx>
#include <cstdint>
#include <stdexcept>

namespace OCCTBinding
{
// One evaluation, read and written by generator/templates/EvaluatorCallbacks.Foundation.cs (same field order).
// The arrays belong to OCCT and are valid during the call only.
struct EvaluatorCall
{
  const double* StartEnd       = nullptr; // [2]
  const double* SecondStartEnd = nullptr; // [2], surfaces only
  const double* Parameters     = nullptr; // [ParameterCount]
  double*       Result         = nullptr; // [ResultCount]
  double        Constant       = 0.0;
  std::int64_t  ResultCount    = 0;
  int           ParameterCount = 0;
  int           Order          = 0;
  int           SecondOrder    = 0;
  int           Favor          = 0;
  int           ErrorCode      = 0;
  int           Reserved       = 0;
};

// Zero, or nonzero with the managed exception's type and text as UTF-8 in the message.
using EvaluatorDispatch = int (*)(std::uint64_t theKey, EvaluatorCall* theCall, char* theMessage, int theMessageSize);
using EvaluatorRelease  = void (*)(std::uint64_t theKey);

// The managed delegate behind one native evaluator: a key of a rooted entry of the managed table, never an object
// address. The entry is removed when the native evaluator is destroyed. A managed exception does not cross the
// reverse P/Invoke: it comes back as a message and leaves OCCT as a C++ exception.
class EvaluatorLink
{
public:
  EvaluatorLink(std::uint64_t theKey, std::uint64_t theDispatch, std::uint64_t theRelease)
      : myKey(theKey),
        myDispatch(reinterpret_cast<EvaluatorDispatch>(static_cast<std::uintptr_t>(theDispatch))),
        myRelease(reinterpret_cast<EvaluatorRelease>(static_cast<std::uintptr_t>(theRelease)))
  {
    if (theKey == 0 || theDispatch == 0 || theRelease == 0)
      throw std::invalid_argument("Managed evaluator without its delegate");
  }

  ~EvaluatorLink() { myRelease(myKey); }

  EvaluatorLink(const EvaluatorLink&)            = delete;
  EvaluatorLink& operator=(const EvaluatorLink&) = delete;

  int Evaluate(EvaluatorCall& theCall) const
  {
    if (theCall.Result == nullptr || theCall.ResultCount <= 0 || theCall.ParameterCount < 0)
      throw std::invalid_argument("Managed evaluator called without a result array");
    char aMessage[1024];
    aMessage[0] = '\0';
    if (myDispatch(myKey, &theCall, aMessage, static_cast<int>(sizeof(aMessage))) != 0)
      throw std::runtime_error(aMessage);
    return theCall.ErrorCode;
  }

private:
  const std::uint64_t     myKey;
  const EvaluatorDispatch myDispatch;
  const EvaluatorRelease  myRelease;
};

class BSplCurveEvaluator final : public BSplCLib_EvaluatorFunction
{
public:
  BSplCurveEvaluator(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  void Evaluate(const int     theDerivativeRequest,
                const double* theStartEnd,
                const double  theParameter,
                double&       theResult,
                int&          theErrorCode) const override
  {
    EvaluatorCall aCall;
    aCall.StartEnd       = theStartEnd;
    aCall.Parameters     = &theParameter;
    aCall.ParameterCount = 1;
    aCall.Result         = &theResult;
    aCall.ResultCount    = 1;
    aCall.Order          = theDerivativeRequest;
    theErrorCode         = myLink.Evaluate(aCall);
  }

private:
  EvaluatorLink myLink;
};

class BSplSurfaceEvaluator final : public BSplSLib_EvaluatorFunction
{
public:
  BSplSurfaceEvaluator(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  void Evaluate(const int    theDerivativeRequest,
                const double theUParameter,
                const double theVParameter,
                double&      theResult,
                int&         theErrorCode) const override
  {
    const double  aParameters[2] = {theUParameter, theVParameter};
    EvaluatorCall aCall;
    aCall.Parameters     = aParameters;
    aCall.ParameterCount = 2;
    aCall.Result         = &theResult;
    aCall.ResultCount    = 1;
    aCall.Order          = theDerivativeRequest;
    theErrorCode         = myLink.Evaluate(aCall);
  }

private:
  EvaluatorLink myLink;
};
} // namespace OCCTBinding

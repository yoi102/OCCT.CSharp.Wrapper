#pragma once
#include "EvaluatorCallbacks.hxx"
#include <math_Function.hxx>
#include <math_FunctionSet.hxx>
#include <math_FunctionSetWithDerivatives.hxx>
#include <math_FunctionWithDerivative.hxx>
#include <math_Matrix.hxx>
#include <math_MultipleVarFunction.hxx>
#include <math_MultipleVarFunctionWithGradient.hxx>
#include <math_MultipleVarFunctionWithHessian.hxx>
#include <math_Vector.hxx>
#include <stdexcept>
#include <vector>

// D187: C# delegates as OCCT's abstract math function classes, which OCCT's root finders and minimizers take.
// Each call is one EvaluatorCall of native/common/EvaluatorCallbacks.hxx: the variables in Parameters, the
// requested results one after another in Result, what is requested in Order, and false as a nonzero ErrorCode.
// Vectors and matrices are copied in and out, so their bounds and storage do not matter to the delegate.
namespace OCCTBinding
{
namespace MathEvaluation
{
inline int Count(const int theCount)
{
  if (theCount <= 0)
    throw std::invalid_argument("A managed math function needs at least one variable and one equation");
  return theCount;
}

inline std::vector<double> Read(const math_Vector& theVector, const int theCount)
{
  if (theVector.Length() != theCount)
    throw std::invalid_argument("The vector passed to a managed math function has the wrong length");
  std::vector<double> aValues(static_cast<size_t>(theCount));
  for (int anIndex = 0; anIndex < theCount; ++anIndex)
    aValues[static_cast<size_t>(anIndex)] = theVector(theVector.Lower() + anIndex);
  return aValues;
}

inline void Write(const double* theValues, math_Vector& theVector, const int theCount)
{
  if (theVector.Length() != theCount)
    throw std::invalid_argument("The vector filled by a managed math function has the wrong length");
  for (int anIndex = 0; anIndex < theCount; ++anIndex)
    theVector(theVector.Lower() + anIndex) = theValues[anIndex];
}

// Row-major, as the delegate writes it.
inline void Write(const double* theValues, math_Matrix& theMatrix, const int theRows, const int theColumns)
{
  if (theMatrix.RowNumber() != theRows || theMatrix.ColNumber() != theColumns)
    throw std::invalid_argument("The matrix filled by a managed math function has the wrong size");
  for (int aRow = 0; aRow < theRows; ++aRow)
    for (int aColumn = 0; aColumn < theColumns; ++aColumn)
      theMatrix(theMatrix.LowerRow() + aRow, theMatrix.LowerCol() + aColumn) = theValues[static_cast<size_t>(aRow) * static_cast<size_t>(theColumns) + static_cast<size_t>(aColumn)];
}

// One call of the delegate: the variables, and a zeroed buffer for the requested results.
inline bool Evaluate(const EvaluatorLink&       theLink,
                     const double*              theVariables,
                     const int                  theVariableCount,
                     std::vector<double>&       theResult,
                     const int                  theOrder)
{
  EvaluatorCall aCall;
  aCall.Parameters     = theVariables;
  aCall.ParameterCount = theVariableCount;
  aCall.Result         = theResult.data();
  aCall.ResultCount    = static_cast<std::int64_t>(theResult.size());
  aCall.Order          = theOrder;
  return theLink.Evaluate(aCall) == 0;
}
} // namespace MathEvaluation

class MathFunctionEvaluator final : public math_Function
{
public:
  MathFunctionEvaluator(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  bool Value(const double theX, double& theF) override
  {
    std::vector<double> aResult(1);
    const bool          isDone = MathEvaluation::Evaluate(myLink, &theX, 1, aResult, 0);
    theF                       = aResult[0];
    return isDone;
  }

private:
  EvaluatorLink myLink;
};

// Order 1: the value, then the derivative. Value() and Derivative() keep only their part.
class MathFunctionWithDerivativeEvaluator final : public math_FunctionWithDerivative
{
public:
  MathFunctionWithDerivativeEvaluator(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  bool Value(const double theX, double& theF) override
  {
    double aDerivative = 0.0;
    return Values(theX, theF, aDerivative);
  }

  bool Derivative(const double theX, double& theD) override
  {
    double aValue = 0.0;
    return Values(theX, aValue, theD);
  }

  bool Values(const double theX, double& theF, double& theD) override
  {
    std::vector<double> aResult(2);
    const bool          isDone = MathEvaluation::Evaluate(myLink, &theX, 1, aResult, 1);
    theF                       = aResult[0];
    theD                       = aResult[1];
    return isDone;
  }

private:
  EvaluatorLink myLink;
};

class MathMultipleVarFunctionEvaluator final : public math_MultipleVarFunction
{
public:
  MathMultipleVarFunctionEvaluator(unsigned long long theKey,
                                   unsigned long long theDispatch,
                                   unsigned long long theRelease,
                                   int                theVariables)
      : myLink(theKey, theDispatch, theRelease),
        myVariables(MathEvaluation::Count(theVariables))
  {
  }

  int NbVariables() const override { return myVariables; }

  bool Value(const math_Vector& theX, double& theF) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(1);
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 0);
    theF                             = aResult[0];
    return isDone;
  }

private:
  EvaluatorLink myLink;
  const int     myVariables;
};

// Order 0: the value; order 1: the value, then the gradient.
class MathMultipleVarFunctionWithGradientEvaluator final : public math_MultipleVarFunctionWithGradient
{
public:
  MathMultipleVarFunctionWithGradientEvaluator(unsigned long long theKey,
                                               unsigned long long theDispatch,
                                               unsigned long long theRelease,
                                               int                theVariables)
      : myLink(theKey, theDispatch, theRelease),
        myVariables(MathEvaluation::Count(theVariables))
  {
  }

  int NbVariables() const override { return myVariables; }

  bool Value(const math_Vector& theX, double& theF) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(1);
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 0);
    theF                             = aResult[0];
    return isDone;
  }

  bool Gradient(const math_Vector& theX, math_Vector& theG) override
  {
    double aValue = 0.0;
    return Values(theX, aValue, theG);
  }

  bool Values(const math_Vector& theX, double& theF, math_Vector& theG) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(static_cast<size_t>(1 + myVariables));
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 1);
    theF                             = aResult[0];
    MathEvaluation::Write(aResult.data() + 1, theG, myVariables);
    return isDone;
  }

private:
  EvaluatorLink myLink;
  const int     myVariables;
};

// Order 0: the value; 1: the value and the gradient; 2: the value, the gradient and the Hessian (row-major).
class MathMultipleVarFunctionWithHessianEvaluator final : public math_MultipleVarFunctionWithHessian
{
public:
  MathMultipleVarFunctionWithHessianEvaluator(unsigned long long theKey,
                                              unsigned long long theDispatch,
                                              unsigned long long theRelease,
                                              int                theVariables)
      : myLink(theKey, theDispatch, theRelease),
        myVariables(MathEvaluation::Count(theVariables))
  {
  }

  int NbVariables() const override { return myVariables; }

  bool Value(const math_Vector& theX, double& theF) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(1);
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 0);
    theF                             = aResult[0];
    return isDone;
  }

  bool Gradient(const math_Vector& theX, math_Vector& theG) override
  {
    double aValue = 0.0;
    return Values(theX, aValue, theG);
  }

  bool Values(const math_Vector& theX, double& theF, math_Vector& theG) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(static_cast<size_t>(1 + myVariables));
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 1);
    theF                             = aResult[0];
    MathEvaluation::Write(aResult.data() + 1, theG, myVariables);
    return isDone;
  }

  bool Values(const math_Vector& theX, double& theF, math_Vector& theG, math_Matrix& theH) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(1 + static_cast<size_t>(myVariables) * (1 + static_cast<size_t>(myVariables)));
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 2);
    theF                             = aResult[0];
    MathEvaluation::Write(aResult.data() + 1, theG, myVariables);
    MathEvaluation::Write(aResult.data() + 1 + myVariables, theH, myVariables, myVariables);
    return isDone;
  }

private:
  EvaluatorLink myLink;
  const int     myVariables;
};

// Order 1: the values of the equations.
class MathFunctionSetEvaluator final : public math_FunctionSet
{
public:
  MathFunctionSetEvaluator(unsigned long long theKey,
                           unsigned long long theDispatch,
                           unsigned long long theRelease,
                           int                theVariables,
                           int                theEquations)
      : myLink(theKey, theDispatch, theRelease),
        myVariables(MathEvaluation::Count(theVariables)),
        myEquations(MathEvaluation::Count(theEquations))
  {
  }

  int NbVariables() const override { return myVariables; }

  int NbEquations() const override { return myEquations; }

  bool Value(const math_Vector& theX, math_Vector& theF) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(static_cast<size_t>(myEquations));
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 1);
    MathEvaluation::Write(aResult.data(), theF, myEquations);
    return isDone;
  }

private:
  EvaluatorLink myLink;
  const int     myVariables;
  const int     myEquations;
};

// Order bit 1: the values of the equations; bit 2: their derivatives, one row per equation. Both: values first.
class MathFunctionSetWithDerivativesEvaluator final : public math_FunctionSetWithDerivatives
{
public:
  MathFunctionSetWithDerivativesEvaluator(unsigned long long theKey,
                                          unsigned long long theDispatch,
                                          unsigned long long theRelease,
                                          int                theVariables,
                                          int                theEquations)
      : myLink(theKey, theDispatch, theRelease),
        myVariables(MathEvaluation::Count(theVariables)),
        myEquations(MathEvaluation::Count(theEquations))
  {
  }

  int NbVariables() const override { return myVariables; }

  int NbEquations() const override { return myEquations; }

  bool Value(const math_Vector& theX, math_Vector& theF) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(static_cast<size_t>(myEquations));
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 1);
    MathEvaluation::Write(aResult.data(), theF, myEquations);
    return isDone;
  }

  bool Derivatives(const math_Vector& theX, math_Matrix& theD) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(static_cast<size_t>(myEquations) * static_cast<size_t>(myVariables));
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 2);
    MathEvaluation::Write(aResult.data(), theD, myEquations, myVariables);
    return isDone;
  }

  bool Values(const math_Vector& theX, math_Vector& theF, math_Matrix& theD) override
  {
    const std::vector<double> aX = MathEvaluation::Read(theX, myVariables);
    std::vector<double>       aResult(static_cast<size_t>(myEquations) * (1 + static_cast<size_t>(myVariables)));
    const bool                isDone = MathEvaluation::Evaluate(myLink, aX.data(), myVariables, aResult, 3);
    MathEvaluation::Write(aResult.data(), theF, myEquations);
    MathEvaluation::Write(aResult.data() + myEquations, theD, myEquations, myVariables);
    return isDone;
  }

private:
  EvaluatorLink myLink;
  const int     myVariables;
  const int     myEquations;
};
} // namespace OCCTBinding

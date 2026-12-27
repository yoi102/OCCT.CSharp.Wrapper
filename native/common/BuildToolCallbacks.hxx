#pragma once
#include "EvaluatorCallbacks.hxx"
#include <BVH_BuildThread.hxx>
#include <mutex>
#include <string>

// D190: a C# delegate as BVH_BuildTool, the work that BVH_BuildThread does for every node of its queue. Perform runs
// on OCCT's thread, where an exception would end the process: the text of the first failure is kept instead.
namespace OCCTBinding
{
class BVHBuildTool final : public BVH_BuildTool
{
public:
  BVHBuildTool(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  void Perform(const int theNode) override
  {
    try
    {
      const double  aNode   = theNode;
      double        aUnused = 0.0;
      EvaluatorCall aCall;
      aCall.Parameters     = &aNode;
      aCall.ParameterCount = 1;
      aCall.Result         = &aUnused;
      aCall.ResultCount    = 1;
      myLink.Evaluate(aCall);
    }
    catch (const std::exception& anError)
    {
      const std::lock_guard<std::mutex> aLock(myMutex);
      if (myFailure.empty())
        myFailure = anError.what();
    }
  }

  std::string FirstFailure() const
  {
    const std::lock_guard<std::mutex> aLock(myMutex);
    return myFailure;
  }

private:
  EvaluatorLink      myLink;
  mutable std::mutex myMutex;
  std::string        myFailure;
};
} // namespace OCCTBinding

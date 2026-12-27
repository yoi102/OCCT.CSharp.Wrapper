#pragma once
#include <BRepGraph_UsagePath.hxx>

// Diagnostic construction only. All comparisons/hashes use OCCT's original
// member implementations; the fixture owns no graph or borrowed native data.
class UsagePathFixture
{
public:
  static BRepGraph_UsagePath Make(int first, int second)
  {
    BRepGraph_UsagePath path;
    for (int index : {first, second})
    {
      if (index < 0) continue;
      BRepGraph_UsagePath::Step step;
      step.StepIndex = index;
      path.Append(step);
    }
    return path;
  }
private:
  ~UsagePathFixture() = default;
};

#pragma once
#include "EvaluatorCallbacks.hxx"
#include <NCollection_DataMap.hxx>
#include <Poly_MakeLoops.hxx>
#include <gp_Dir.hxx>
#include <gp_Dir2d.hxx>

// D190: the helpers that Poly_MakeLoops2D and Poly_MakeLoops3D ask for the links at a node and for directions.
// The links are kept here, because OCCT takes the list by reference; the directions come from C# delegates:
// Parameters are the node a link is left from and the one it leads to (or one node, for a normal), Order is what
// is asked for, Result the coordinates, and false a nonzero ErrorCode.
namespace OCCTBinding
{
class PolyLoopsLinks
{
public:
  // Like Poly_MakeLoops::AddLink, a link from a node to itself is ignored; so is one that is already there.
  void Add(const int theNode1, const int theNode2)
  {
    const Poly_MakeLoops::Link aLink(theNode1, theNode2);
    if (theNode1 == theNode2 || Get(theNode1).Contains(aLink))
      return;
    for (const int aNode : {theNode1, theNode2})
    {
      if (!myLinks.IsBound(aNode))
        myLinks.Bind(aNode, Poly_MakeLoops::ListOfLink());
      myLinks.ChangeFind(aNode).Append(aLink);
    }
  }

  void Clear() { myLinks.Clear(); }

  const Poly_MakeLoops::ListOfLink& Get(const int theNode) const
  {
    const Poly_MakeLoops::ListOfLink* aLinks = myLinks.Seek(theNode);
    return aLinks == nullptr ? myNone : *aLinks;
  }

private:
  NCollection_DataMap<int, Poly_MakeLoops::ListOfLink> myLinks;
  const Poly_MakeLoops::ListOfLink                     myNone;
};

namespace PolyLoops
{
enum Request
{
  FirstTangent = 0,
  LastTangent  = 1,
  Normal       = 2
};

inline bool Tangent(const EvaluatorLink& theLink, const Poly_MakeLoops::Link& theSegment, const Request theRequest, double* theResult, const int theCount)
{
  const bool   isReversed    = theSegment.IsReversed();
  const double aNodes[2]     = {static_cast<double>(isReversed ? theSegment.node2 : theSegment.node1),
                                static_cast<double>(isReversed ? theSegment.node1 : theSegment.node2)};
  EvaluatorCall aCall;
  aCall.Parameters     = aNodes;
  aCall.ParameterCount = 2;
  aCall.Result         = theResult;
  aCall.ResultCount    = theCount;
  aCall.Order          = theRequest;
  return theLink.Evaluate(aCall) == 0;
}
} // namespace PolyLoops

class PolyLoops2DHelper final : public Poly_MakeLoops2D::Helper
{
public:
  PolyLoops2DHelper(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  void AddLink(int theNode1, int theNode2) { myLinks.Add(theNode1, theNode2); }

  void ClearLinks() { myLinks.Clear(); }

  const Poly_MakeLoops::ListOfLink& GetAdjacentLinks(int theNode) const override { return myLinks.Get(theNode); }

  bool GetFirstTangent(const Poly_MakeLoops::Link& theLink, gp_Dir2d& theDir) const override
  {
    return tangent(theLink, PolyLoops::FirstTangent, theDir);
  }

  bool GetLastTangent(const Poly_MakeLoops::Link& theLink, gp_Dir2d& theDir) const override
  {
    return tangent(theLink, PolyLoops::LastTangent, theDir);
  }

private:
  bool tangent(const Poly_MakeLoops::Link& theSegment, const PolyLoops::Request theRequest, gp_Dir2d& theDir) const
  {
    double aResult[2] = {0.0, 0.0};
    if (!PolyLoops::Tangent(myLink, theSegment, theRequest, aResult, 2))
      return false;
    theDir = gp_Dir2d(aResult[0], aResult[1]); // Normalizes; a zero vector is OCCT's construction error.
    return true;
  }

  EvaluatorLink  myLink;
  PolyLoopsLinks myLinks;
};

class PolyLoops3DHelper final : public Poly_MakeLoops3D::Helper
{
public:
  PolyLoops3DHelper(unsigned long long theKey, unsigned long long theDispatch, unsigned long long theRelease)
      : myLink(theKey, theDispatch, theRelease)
  {
  }

  void AddLink(int theNode1, int theNode2) { myLinks.Add(theNode1, theNode2); }

  void ClearLinks() { myLinks.Clear(); }

  const Poly_MakeLoops::ListOfLink& GetAdjacentLinks(int theNode) const override { return myLinks.Get(theNode); }

  bool GetFirstTangent(const Poly_MakeLoops::Link& theLink, gp_Dir& theDir) const override
  {
    double aResult[3] = {0.0, 0.0, 0.0};
    return PolyLoops::Tangent(myLink, theLink, PolyLoops::FirstTangent, aResult, 3) && set(aResult, theDir);
  }

  bool GetLastTangent(const Poly_MakeLoops::Link& theLink, gp_Dir& theDir) const override
  {
    double aResult[3] = {0.0, 0.0, 0.0};
    return PolyLoops::Tangent(myLink, theLink, PolyLoops::LastTangent, aResult, 3) && set(aResult, theDir);
  }

  bool GetNormal(int theNode, gp_Dir& theDir) const override
  {
    const double  aNode      = theNode;
    double        aResult[3] = {0.0, 0.0, 0.0};
    EvaluatorCall aCall;
    aCall.Parameters     = &aNode;
    aCall.ParameterCount = 1;
    aCall.Result         = aResult;
    aCall.ResultCount    = 3;
    aCall.Order          = PolyLoops::Normal;
    return myLink.Evaluate(aCall) == 0 && set(aResult, theDir);
  }

private:
  static bool set(const double (&theResult)[3], gp_Dir& theDir)
  {
    theDir = gp_Dir(theResult[0], theResult[1], theResult[2]);
    return true;
  }

  EvaluatorLink  myLink;
  PolyLoopsLinks myLinks;
};
} // namespace OCCTBinding

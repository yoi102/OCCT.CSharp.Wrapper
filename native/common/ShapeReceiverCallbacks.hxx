#pragma once
#include "BindingGuardErrors.hxx"
#include <RWObj_Material.hxx>
#include <RWObj_TriangulationReader.hxx>
#include <TCollection_AsciiString.hxx>
#include <TopoDS_Shape.hxx>
#include <vector>

// D190: RWObj_TriangulationReader hands every shape it finishes to an RWObj_IShapeReceiver. This one keeps them, in
// the order of reading, to be read after the OCCT call; no managed code runs during it. Indices start at 1.
namespace OCCTBinding
{
class RWObjShapeReceiver final : public RWObj_IShapeReceiver
{
public:
  void BindNamedShape(const TopoDS_Shape&            theShape,
                      const TCollection_AsciiString& theName,
                      const RWObj_Material*          theMaterial,
                      const bool                     theIsRootShape) override
  {
    myShapes.push_back({theShape, theName, theMaterial != nullptr ? *theMaterial : RWObj_Material(), theMaterial != nullptr, theIsRootShape});
  }

  int Size() const { return static_cast<int>(myShapes.size()); }

  void Clear() { myShapes.clear(); }

  TopoDS_Shape Shape(int theIndex) const { return at(theIndex).Shape; }

  TCollection_AsciiString Name(int theIndex) const { return at(theIndex).Name; }

  bool HasMaterial(int theIndex) const { return at(theIndex).HasMaterial; }

  // OCCT's default material when the shape has none.
  RWObj_Material Material(int theIndex) const { return at(theIndex).Material; }

  bool IsRootShape(int theIndex) const { return at(theIndex).IsRoot; }

private:
  struct Received
  {
    TopoDS_Shape            Shape;
    TCollection_AsciiString Name;
    RWObj_Material          Material;
    bool                    HasMaterial;
    bool                    IsRoot;
  };

  const Received& at(const int theIndex) const
  {
    if (theIndex < 1 || theIndex > Size())
      throw GuardOutOfRange("Index of a received shape");
    return myShapes[static_cast<size_t>(theIndex - 1)];
  }

  std::vector<Received> myShapes;
};
} // namespace OCCTBinding

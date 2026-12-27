#pragma once
#include <TopTools_ShapeSet.hxx>
#include <BRepTools_ShapeSet.hxx>
#include <GeomTools.hxx>
#include <GeomTools_UndefinedTypeHandler.hxx>
#include <stdexcept>
#include <typeinfo>

namespace OCCTBinding
{
inline void RequireReviewedShapeSetRead(const TopTools_ShapeSet& receiver, bool readsGraph)
{
  // Read invokes ReadGeometry through the original vtable. Restrict borrowed
  // stream calls to the source-reviewed implementations of that virtual graph.
  if (typeid(receiver) != typeid(TopTools_ShapeSet) && typeid(receiver) != typeid(BRepTools_ShapeSet))
    throw std::invalid_argument("ShapeSet stream lifetime requires a reviewed native receiver type");
  if (readsGraph)
  {
    const auto handler = GeomTools::GetUndefinedTypeHandler();
    if (handler.IsNull() || typeid(*handler.get()) != typeid(GeomTools_UndefinedTypeHandler))
      throw std::invalid_argument("ShapeSet graph input requires the reviewed default geometry stream handler");
  }
}
}

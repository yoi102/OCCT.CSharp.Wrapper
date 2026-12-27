#pragma once
#include "BindingPrivateFields.hxx"
#include <BRepFeat_Form.hxx>

namespace OCCTBinding::IteratorStorage
{
struct FeatureFormFirstTag
{
  using Type = TopoDS_Shape BRepFeat_Form::*;
  friend constexpr Type BindingMember(FeatureFormFirstTag) noexcept;
};
struct FeatureFormLastTag
{
  using Type = TopoDS_Shape BRepFeat_Form::*;
  friend constexpr Type BindingMember(FeatureFormLastTag) noexcept;
};
struct FeatureFormMapTag
{
  using Type = NCollection_DataMap<TopoDS_Shape, NCollection_List<TopoDS_Shape>, TopTools_ShapeMapHasher> BRepFeat_Form::*;
  friend constexpr Type BindingMember(FeatureFormMapTag) noexcept;
};
struct FeatureFormNewEdgesTag
{
  using Type = NCollection_List<TopoDS_Shape> BRepFeat_Form::*;
  friend constexpr Type BindingMember(FeatureFormNewEdgesTag) noexcept;
};
struct FeatureFormTangentEdgesTag
{
  using Type = NCollection_List<TopoDS_Shape> BRepFeat_Form::*;
  friend constexpr Type BindingMember(FeatureFormTangentEdgesTag) noexcept;
};

template struct FieldAccess<FeatureFormFirstTag, &BRepFeat_Form::myFShape>;
template struct FieldAccess<FeatureFormLastTag, &BRepFeat_Form::myLShape>;
template struct FieldAccess<FeatureFormMapTag, &BRepFeat_Form::myMap>;
template struct FieldAccess<FeatureFormNewEdgesTag, &BRepFeat_Form::myNewEdges>;
template struct FieldAccess<FeatureFormTangentEdgesTag, &BRepFeat_Form::myTgtEdges>;
}

namespace OCCTBinding
{
class FeatureFormState
{
public:
  static TopoDS_Shape FirstSourceShape(const BRepFeat_Form& builder)
  {
    return builder.*BindingMember(IteratorStorage::FeatureFormFirstTag{});
  }
  static TopoDS_Shape LastSourceShape(const BRepFeat_Form& builder)
  {
    return builder.*BindingMember(IteratorStorage::FeatureFormLastTag{});
  }
  static NCollection_List<TopoDS_Shape> MappedShapes(const BRepFeat_Form& builder, const TopoDS_Shape& source)
  {
    const auto& map = builder.*BindingMember(IteratorStorage::FeatureFormMapTag{});
    const auto* shapes = map.Seek(source);
    return shapes ? *shapes : NCollection_List<TopoDS_Shape>{};
  }
  static NCollection_List<TopoDS_Shape> NewEdges(const BRepFeat_Form& builder)
  {
    return builder.*BindingMember(IteratorStorage::FeatureFormNewEdgesTag{});
  }
  static NCollection_List<TopoDS_Shape> TangentEdges(const BRepFeat_Form& builder)
  {
    return builder.*BindingMember(IteratorStorage::FeatureFormTangentEdgesTag{});
  }
};
}

#ifndef OCCT_FEATURE_FORM_STATE_I
#define OCCT_FEATURE_FORM_STATE_I
%{
#include "BindingFeatureFormState.hxx"
%}
%rename(BRepFeatFormState) OCCTBinding::FeatureFormState;
%typemap(csclassmodifiers) OCCTBinding::FeatureFormState "public static class";
%typemap(csbody) OCCTBinding::FeatureFormState "";
%typemap(csinterfaces) OCCTBinding::FeatureFormState "";
%typemap(csdispose) OCCTBinding::FeatureFormState "";
%typemap(csdisposing) OCCTBinding::FeatureFormState "";
namespace OCCTBinding {
class FeatureFormState {
public:
  static TopoDS_Shape FirstSourceShape(const BRepFeat_Form& builder);
  static TopoDS_Shape LastSourceShape(const BRepFeat_Form& builder);
  static NCollection_List<TopoDS_Shape> MappedShapes(const BRepFeat_Form& builder, const TopoDS_Shape& source);
  static NCollection_List<TopoDS_Shape> NewEdges(const BRepFeat_Form& builder);
  static NCollection_List<TopoDS_Shape> TangentEdges(const BRepFeat_Form& builder);
};
}
#endif

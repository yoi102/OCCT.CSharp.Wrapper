#pragma once
#include <BRepMesh_EdgeDiscret.hxx>
#include <BRepMesh_FaceChecker.hxx>
#include <BRepMesh_ModelHealer.hxx>
#include <BRepMeshData_Model.hxx>
#include <BRepBuilderAPI_MakeEdge.hxx>
#include <BRepBuilderAPI_MakeFace.hxx>
#include <IMeshData_Curve.hxx>
#include <IMeshData_PCurve.hxx>
#include <IMeshData_Wire.hxx>
#include <gp_Pln.hxx>
#include <atomic>

// Test setup only: explicit instantiation permits obtaining private member
// pointers without changing the original headers or object layout. This is
// never included by a product module. No algorithm body is replaced.
namespace MeshFixtureSetup
{
template<class Tag, typename Tag::Type Member> struct MemberAccess
{
  friend typename Tag::Type Access(Tag) { return Member; }
};
#define MESH_FIXTURE_MEMBER(Tag, Class, MemberType, Member) \
  struct Tag { using Type = MemberType Class::*; friend Type Access(Tag); }; \
  template struct MemberAccess<Tag, &Class::Member>;
MESH_FIXTURE_MEMBER(EdgeModel, BRepMesh_EdgeDiscret, occ::handle<IMeshData_Model>, myModel)
MESH_FIXTURE_MEMBER(EdgeParameters, BRepMesh_EdgeDiscret, IMeshTools_Parameters, myParameters)
MESH_FIXTURE_MEMBER(HealerModel, BRepMesh_ModelHealer, occ::handle<IMeshData_Model>, myModel)
MESH_FIXTURE_MEMBER(HealerParameters, BRepMesh_ModelHealer, IMeshTools_Parameters, myParameters)
MESH_FIXTURE_MEMBER(HealerMap, BRepMesh_ModelHealer, Handle(IMeshData::DMapOfIFacePtrsMapOfIEdgePtrs), myFaceIntersectingEdges)
MESH_FIXTURE_MEMBER(CheckerMap, BRepMesh_FaceChecker, Handle(IMeshData::MapOfIEdgePtr), myIntersectingEdges)
#undef MESH_FIXTURE_MEMBER
struct CheckerCollect { using Type = void (BRepMesh_FaceChecker::*)(); friend Type Access(CheckerCollect); };
template struct MemberAccess<CheckerCollect, &BRepMesh_FaceChecker::collectSegments>;
struct CheckerResult { using Type = void (BRepMesh_FaceChecker::*)(); friend Type Access(CheckerResult); };
template struct MemberAccess<CheckerResult, &BRepMesh_FaceChecker::collectResult>;
inline std::atomic<int> liveContexts{0};
class ModelContext : public BRepMeshData_Model
{
public:
  explicit ModelContext(const TopoDS_Shape& shape) : BRepMeshData_Model(shape) { ++liveContexts; }
  ~ModelContext() override { --liveContexts; }
};

inline const IMeshTools_Parameters& Parameters()
{
  static const IMeshTools_Parameters value = [] {
    IMeshTools_Parameters p;
    p.InParallel = false; p.Relative = false;
    p.Deflection = p.DeflectionInterior = 0.01;
    p.Angle = 0.5;
    p.MinSize = 0.0001; // Required by BRepMesh_CurveTessellator::init().
    return p;
  }();
  return value;
}

inline occ::handle<BRepMeshData_Model> FaceModel(bool crossing, bool gaps)
{
  const TopoDS_Face shape = BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(0,0,0), gp_Dir(0,0,1)), 0.,2.,0.,2.).Face();
  occ::handle<BRepMeshData_Model> model = new ModelContext(shape);
  const IMeshData::IFaceHandle face = model->AddFace(shape);
  const IMeshData::IWireHandle wire = face->AddWire(TopoDS_Wire(), 4);
  const gp_Pnt2d square[4] = {gp_Pnt2d(0,0),gp_Pnt2d(2,0),gp_Pnt2d(2,2),gp_Pnt2d(0,2)};
  const gp_Pnt2d bowtie[4] = {gp_Pnt2d(0,0),gp_Pnt2d(2,2),gp_Pnt2d(0,2),gp_Pnt2d(2,0)};
  const gp_Pnt2d* points = crossing ? bowtie : square;
  for (int i=0;i<4;++i)
  {
    const gp_Pnt2d& a=points[i]; const gp_Pnt2d& b=points[(i+1)%4];
    const IMeshData::IEdgeHandle edge = model->AddEdge(BRepBuilderAPI_MakeEdge(gp_Pnt(a.X(),a.Y(),0),gp_Pnt(b.X(),b.Y(),0)).Edge());
    const IMeshData::IPCurveHandle pcurve = edge->AddPCurve(face.get(),TopAbs_FORWARD);
    pcurve->AddPoint(gp_Pnt2d(a.X()+(gaps?0.005:0.),a.Y()),0.);
    pcurve->AddPoint(b,1.);
    edge->SetDeflection(0.01); wire->AddEdge(edge.get(),TopAbs_FORWARD);
  }
  face->SetDeflection(0.01); return model;
}

class ModelHolder
{
public:
  explicit ModelHolder(const occ::handle<BRepMeshData_Model>& model) : myModel(model) {}
private:
  occ::handle<BRepMeshData_Model> myModel;
};

// The original checker stores borrowed segment/edge pointers. Destroy it
// before the model holder, including all its original base-class members.
class CheckerContext : private ModelHolder, public BRepMesh_FaceChecker
{
public:
  explicit CheckerContext(const occ::handle<BRepMeshData_Model>& model)
    : ModelHolder(model), BRepMesh_FaceChecker(model->GetFace(0),Parameters()) { ++liveContexts; }
  ~CheckerContext() override { --liveContexts; }
};
}

class MeshClosureFixture
{
public:
  static int LiveContexts() { return MeshFixtureSetup::liveContexts.load(); }
  static occ::handle<BRepMesh_EdgeDiscret> Edge()
  {
    using namespace MeshFixtureSetup;
    occ::handle<BRepMeshData_Model> model = new MeshFixtureSetup::ModelContext(TopoDS_Shape());
    model->SetMaxSize(10.);
    model->AddEdge(BRepBuilderAPI_MakeEdge(gp_Pnt(0,0,0),gp_Pnt(10,0,0)).Edge());
    occ::handle<BRepMesh_EdgeDiscret> tool = new BRepMesh_EdgeDiscret;
    tool.get()->*Access(EdgeModel{}) = model;
    tool.get()->*Access(EdgeParameters{}) = Parameters();
    return tool;
  }
  static bool EdgeCorrect(const occ::handle<BRepMesh_EdgeDiscret>& tool)
  {
    const auto& edge=(tool.get()->*Access(MeshFixtureSetup::EdgeModel{}))->GetEdge(0);
    const auto& curve=edge->GetCurve(); const int n=curve->ParametersNb();
    return !edge->IsSet(IMeshData_Failure) && n>=2 && curve->GetPoint(0).Distance(gp_Pnt(0,0,0))<1e-12
           && curve->GetPoint(n-1).Distance(gp_Pnt(10,0,0))<1e-12;
  }
  static occ::handle<BRepMesh_FaceChecker> Checker(bool crossing)
  {
    using namespace MeshFixtureSetup;
    occ::handle<BRepMesh_FaceChecker> tool = new CheckerContext(FaceModel(crossing,false));
    tool.get()->*Access(CheckerMap{}) = new IMeshData::MapOfIEdgePtr;
    (tool.get()->*Access(CheckerCollect{}))();
    return tool;
  }
  static size_t Intersections(const occ::handle<BRepMesh_FaceChecker>& tool)
  {
    (tool.get()->*Access(MeshFixtureSetup::CheckerResult{}))();
    return tool->GetIntersectingEdges()->Size();
  }
  static occ::handle<BRepMesh_ModelHealer> Healer()
  {
    using namespace MeshFixtureSetup;
    const occ::handle<BRepMeshData_Model> model=FaceModel(false,true);
    occ::handle<BRepMesh_ModelHealer> tool = new BRepMesh_ModelHealer;
    tool.get()->*Access(HealerModel{}) = model;
    tool.get()->*Access(HealerParameters{}) = Parameters();
    Handle(IMeshData::DMapOfIFacePtrsMapOfIEdgePtrs) map = new IMeshData::DMapOfIFacePtrsMapOfIEdgePtrs;
    map->Bind(model->GetFace(0).get(),Handle(IMeshData::MapOfIEdgePtr)());
    tool.get()->*Access(HealerMap{}) = map;
    return tool;
  }
  static occ::handle<IMeshData_Face> Face(const occ::handle<BRepMesh_ModelHealer>& tool)
  {
    return (tool.get()->*Access(MeshFixtureSetup::HealerModel{}))->GetFace(0);
  }
  static bool HealerCorrect(const occ::handle<BRepMesh_ModelHealer>& tool)
  {
    const auto face=Face(tool); const auto& wire=face->GetWire(0);
    if (face->IsSet(IMeshData_Failure)) return false;
    for (int i=0;i<4;++i)
    {
      const auto& first=wire->GetEdge(i)->GetPCurve(face.get(),TopAbs_FORWARD);
      const auto& next=wire->GetEdge((i+1)%4)->GetPCurve(face.get(),TopAbs_FORWARD);
      if (first->GetPoint(1).Distance(next->GetPoint(0))>1e-12) return false;
    }
    return true;
  }
private:
  ~MeshClosureFixture() = default;
};

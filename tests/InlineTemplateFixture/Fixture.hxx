#pragma once
#include <NCollection_Vec3.hxx>
#include <NCollection_Vec2.hxx>
#include <AIS_ViewInputBuffer.hxx>
#include <IVtkDraw.hxx>
#include "../MutableStringFixture/Allocator.hxx"

class InlineTemplateFixture
{
public:
  struct Borrowed { NCollection_Vec3<float> Values; int* Pointer=nullptr; };
  struct Unreviewed { NCollection_Vec3<double> Values; };
  struct StillUnreviewed { NCollection_Vec3<unsigned int> Values; };
  static void SetReviewed(Unreviewed& value, double x, double y, double z) { value.Values.SetValues(x,y,z); }
  static double ReviewedX(const Unreviewed& value) { return value.Values.x(); }
  static void SetDragging(AIS_ViewInputBuffer::_draggingParams& value, int x, int y)
  { value.PointStart.SetValues(x,y); value.PointTo.SetValues(y,x); }
  static int DraggingX(const AIS_ViewInputBuffer::_draggingParams& value) { return value.PointStart.x(); }
  static void SetHighlighting(AIS_ViewInputBuffer::_highlighting& value, int x, int y) { value.Point.SetValues(x,y); }
  static int HighlightingY(const AIS_ViewInputBuffer::_highlighting& value) { return value.Point.y(); }
  static void SetOrbit(AIS_ViewInputBuffer::_orbitRotation& value, double x, double y)
  { value.PointStart.SetValues(x,y); value.PointTo.SetValues(y,x); }
  static double OrbitX(const AIS_ViewInputBuffer::_orbitRotation& value) { return value.PointStart.x(); }
  static void SetPanning(AIS_ViewInputBuffer::_panningParams& value, int x, int y)
  { value.PointStart.SetValues(x,y); value.Delta.SetValues(y,x); }
  static int PanningY(const AIS_ViewInputBuffer::_panningParams& value) { return value.Delta.y(); }
  static void SetRotation(AIS_ViewInputBuffer::_viewRotation& value, double x, double y)
  { value.PointStart.SetValues(x,y); value.PointTo.SetValues(y,x); }
  static double RotationY(const AIS_ViewInputBuffer::_viewRotation& value) { return value.PointTo.y(); }
  static void SetZRotation(AIS_ViewInputBuffer::_zrotateParams& value, int x, int y) { value.Point.SetValues(x,y); }
  static int ZRotationX(const AIS_ViewInputBuffer::_zrotateParams& value) { return value.Point.x(); }
  static void SetWindow(IVtkDraw::IVtkWinParams& value, int x, int y)
  { value.TopLeft.SetValues(x,y); value.Size.SetValues(y,x); }
  static int WindowWidth(const IVtkDraw::IVtkWinParams& value) { return value.Size.x(); }
  static void ArmAllocation(int index) { MutableStringAllocator::Arm(index); }
  static int AllocationCalls() { return MutableStringAllocator::Calls(); }
  static int OutstandingAllocations() { return MutableStringAllocator::Outstanding(); }
private:
  InlineTemplateFixture()=delete;
};

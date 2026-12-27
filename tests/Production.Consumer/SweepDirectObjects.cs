using OCCT;

// Ninth batch: objects that a caller fills first, and calls whose null argument OCCT accepts.
internal static partial class SweepCases
{
    private static partial class Direct
    {

        public static void LightsOfAView(List<IDisposable> made)
        {
            var view = Keep(Handle_ViewerTest_V3dView.Create(S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made)), made);
            view.SetLightOn();
            int count = 0;
            for (view.InitActiveLights(); view.MoreActiveLights(); view.NextActiveLights(), count++) Keep(view.ActiveLight(), made);
            Require.True(count > 0, "The viewer's lights are on.");
        }

        public static void PartsOfAMeshModel(List<IDisposable> made)
        {
            TopoDS_Shape box = FormShape(false, made);
            var model = Keep(Handle_BRepMeshData_Model.Create(box), made);
            model.AddFace(BoxFace(0, made)).Dispose();
            model.AddEdge(EdgeOf(box, made)).Dispose();
            model.GetFace(0).Dispose();
            model.GetEdge(0).Dispose();
        }

        public static void MomentOfAFace(List<IDisposable> made)
        {
            double mass = 0;
            gp_Pnt centre = P(0, 0, 0, made);
            var inertia = Keep(new gp_Mat(), made);
            var gauss = Keep(new BRepGProp_Gauss(BRepGProp_Gauss_BRepGProp_GaussType.Sinert), made);
            gauss.Compute(Keep(new BRepGProp_Face(BoxFace(0, made)), made), P(0, 0, 0, made), ref mass, centre, inertia);
            Require.True(mass > 0, "The area of a face.");
        }

        public static void MomentOfAVolume(List<IDisposable> made)
        {
            double mass = 0;
            var gauss = Keep(new BRepGProp_Gauss(BRepGProp_Gauss_BRepGProp_GaussType.Vinert), made);
            gauss.Compute(Keep(new BRepGProp_Face(BoxFace(0, made)), made), P(0, 0, 0, made), [0.0, 0.0, 0.0], true, ref mass, P(0, 0, 0, made), Keep(new gp_Mat(), made));
        }

        public static void PointOfASelection(List<IDisposable> made)
        {
            var manager = Keep(new SelectMgr_SelectingVolumeManager(), made);
            manager.InitPointSelectingVolume(Q(10, 10, made));
            manager.SetCamera(Keep(Handle_Graphic3d_Camera.Create(), made));
            manager.SetWindowSize(64, 48);
            manager.SetPixelTolerance(2);
            manager.BuildSelectingVolume();
            SelectBasics_SelectingVolumeManager plain = manager;
            Keep(plain.DetectedPoint(1), made);
        }

        public static void PersistenceOfAnIvtkObject(List<IDisposable> made)
        {
            var ivtk = S<Handle_IVtkOCC_SelectableObject>("Handle_IVtkOCC_SelectableObject", made);
            ivtk.SetTransformPersistence(Keep(Handle_Graphic3d_TransformPers.Create(Graphic3d_TransModeFlags.Graphic3d_TMF_ZoomPers, P(0, 0, 0, made)), made));
        }

        public static void LoadedResultOfAnOperation(List<IDisposable> made)
        {
            var fuse = Keep(new BRepAlgoAPI_Fuse(Block(0, 2, made), Block(1, 2, made)), made);
            DNaming.LoadResult(NewLabel(made), fuse);
        }

        public static void HiddenDataOfATriangle(List<IDisposable> made)
        {
            var data = Keep(Handle_HLRAlgo_PolyData.Create(), made);
            data.HPHDat(Keep(Handle_NCollection_HArray1_HLRAlgo_PolyHidingData.Create(1, 1), made));
            Keep(data.PHDat(), made);
        }
    }
}

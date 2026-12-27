using OCCT;
#if OCCT_WINDOWS
using System.Runtime.InteropServices;
using SceneWindow = OCCT.Handle_WNT_Window;
#else
using SceneWindow = OCCT.Handle_Xw_Window;
#endif

// Ninth batch: members whose Windows form returns even from an empty object or with a made-up address, while the Linux form reads what it is
// given (they end the process there). Each gets the real thing here, on every platform. The second part is for linux-x64 only.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        public static void ColorOfAConsole(List<IDisposable> made)
        {
            var printer = Keep(Handle_Message_PrinterOStream.Create("direct-printer.txt", false), made);
            Handle_Message_PrinterOStream.SetConsoleTextColor(printer.GetStream(), Message_ConsoleColor.Message_ConsoleColor_Green);
            Handle_Message_PrinterOStream.SetConsoleTextColor(printer.GetStream(), Message_ConsoleColor.Message_ConsoleColor_Default, true);
            printer.Close();
        }

        public static void ListedFolder(List<IDisposable> made)
        {
            string name = $"direct-folder-{Environment.ProcessId}";
            Directory.CreateDirectory(Path.Combine(name, "inner"));
            foreach (string file in new[] { "one.txt", "two.txt" }) File.WriteAllText(Path.Combine(name, file), file);
            var place = Keep(new OSD_Path(Ascii(name + "/", made)), made);
            var files = Keep(OSD_FileIterator.Create(place, Ascii("*.txt", made)), made);
            files.Initialize(place, Ascii("*.txt", made)); // Without effect in OCCT's code for Windows, hence the places at the creation.
            int count = 0;
            for (; files.More(); files.Next()) count++;
            Require.True(count == 2, $"{count} files.");
            var folders = Keep(OSD_DirectoryIterator.Create(place, Ascii("*", made)), made);
            folders.Initialize(place, Ascii("*", made));
            for (count = 0; folders.More(); folders.Next()) count++;
            Require.True(count >= 1, "The inner folder was not found.");
            Directory.Delete(name, true);
        }

        public static void ClosedLibrary(List<IDisposable> made)
        {
            var library = Keep(new OSD_SharedLibrary(OperatingSystem.IsWindows() ? "version.dll" : "libm.so.6"), made);
            Require.True(library.DlOpen(OSD_LoadMode.OSD_RTLD_LAZY), "The system library was not opened.");
            library.DlClose();
        }

        public static void RootOfAPolynomial(List<IDisposable> made)
        {
            double[] coefficients = [-1, 1, -1, 1, 0, 0, 0, 0]; // x^3 - x^2 + x - 1 = (x - 1)(x^2 + 1).
            int degree = 3;
            MathPoly_detailFunctions.DeflateComplex(coefficients, ref degree, Keep(new std_complex_double(0, 1), made));
            Require.True(degree == 1 && Math.Abs(coefficients[0] + 1) < 1e-12 && Math.Abs(coefficients[1] - 1) < 1e-12, $"The rest is {coefficients[1]} x + {coefficients[0]}.");
        }

        public static void ParsedText(List<IDisposable> made)
        {
            File.WriteAllText("direct-parsed.xml", "<?xml version=\"1.0\"?><occt><part name=\"box\"/></occt>");
            var parser = Keep(new LDOMParser(), made);
            Require.True(!parser.parse("direct-parsed.xml"), "The file has an error."); // It returns whether there was one.
            LDOM_Document document = Keep(parser.getDocument(), made);
            LDOM_Element root = Keep(document.getDocumentElement(), made);
            Require.True(!Keep(root.getOwnerDocument(), made).IsNull(), "The element has no document.");
            LDOM_Node node = Keep(root.getFirstChild(), made);
            Require.True(!Keep(node.getOwnerDocument(), made).IsNull(), "The node has no document.");
        }

        public static void MeshOfAFace(List<IDisposable> made)
        {
            TopoDS_Shape box = Keep(Keep(new BRepPrimAPI_MakeBox(10, 20, 30), made).Shape(), made);
            IMeshTools_Parameters parameters = MeshParameters(made);
            var range = Keep(new Message_ProgressRange(), made);
            // The steps of BRepMesh_IncrementalMesh up to the faces; a BRepMesh_Context would take its own, raw parameters, with which the algorithm ends the process.
            Handle_IMeshData_Model model = Keep(Keep(Handle_BRepMesh_ModelBuilder.Create(), made).Perform(box, parameters), made);
            Require.True(Keep(Handle_BRepMesh_EdgeDiscret.Create(), made).Perform(model, parameters, range) && Keep(Handle_BRepMesh_ModelHealer.Create(), made).Perform(model, parameters, range)
                         && Keep(Handle_BRepMesh_ModelPreProcessor.Create(), made).Perform(model, parameters, range), "The box was not prepared.");
            Handle_IMeshData_Face Face(int number) => Keep(model.GetFace(number), made);
            Handle_BRepMesh_DelabellaBaseMeshAlgo Algorithm() => Keep(Handle_BRepMesh_DelabellaBaseMeshAlgo.Create(), made);
            Algorithm().Perform(Face(0), parameters);
            Keep(Algorithm().AsBRepMesh_CustomBaseMeshAlgo(), made).Perform(Face(1), parameters);
            Keep(Algorithm().AsBRepMesh_ConstrainedBaseMeshAlgo(), made).Perform(Face(2), parameters);
            Keep(Algorithm().AsBRepMesh_BaseMeshAlgo(), made).Perform(Face(3), parameters);
            Algorithm().Perform(Face(4), parameters, range);
            Keep(Algorithm().AsBRepMesh_CustomBaseMeshAlgo(), made).Perform(Face(5), parameters, range);
            Keep(Algorithm().AsBRepMesh_ConstrainedBaseMeshAlgo(), made).Perform(Face(0), parameters, range);
            Keep(Algorithm().AsBRepMesh_BaseMeshAlgo(), made).Perform(Face(1), parameters, range);
            int triangles = 0;
            for (int i = 0; i < 6; i++)
            {
                Handle_Poly_Triangulation mesh = Keep(BRep_Tool.Triangulation(BoxSide(box, i, made), Keep(new TopLoc_Location(), made)), made);
                if (!mesh.IsNull()) triangles += mesh.NbTriangles();
            }
            Require.True(triangles == 12, $"The box has {triangles} triangles.");
        }

        private static TopoDS_Face BoxSide(TopoDS_Shape box, int number, List<IDisposable> made)
        {
            var explorer = Keep(new TopExp_Explorer(box, TopAbs_ShapeEnum.TopAbs_FACE), made);
            for (int i = 0; i < number; i++) explorer.Next();
            return Keep(TopoDSFunctions.Face(Keep(explorer.Current(), made)), made);
        }

        public static void StoredPlace(List<IDisposable> made)
        {
            var move = Keep(new gp_Trsf(), made);
            move.SetTranslation(Keep(new gp_Vec(1, 2, 3), made));
            var datum = Keep(StdPersistent_TopLoc.Translate(Keep(Handle_TopLoc_Datum3D.Create(move), made),
                Keep(new NCollection_DataMap_opencascade__handle_Standard_Transient_opencascade__handle_StdObjMgt_Persistent(), made)), made);
            var shared = Keep(datum.AsStdObjMgt_SharedObject_SharedBase_TopLoc_Datum3D_(), made);
            InSection(false, null, () =>
            {
                Handle_Storage_BaseDriver driver = Keep(Keep(Driver(Handle_FSD_File.Create, d => d.AsStorage_BaseDriver(), "direct-place.fsd", made), made).AsStorage_BaseDriver(), made);
                Written(driver.BeginWriteDataSection(), "data");
                driver.WritePersistentObjectHeader(1, 1);
                driver.BeginWritePersistentObjectData();
                shared.Write(Keep(new StdObjMgt_WriteData(driver), made));
                driver.EndWritePersistentObjectData();
            });
        }

        // ---- OpenGL: windows and views

        public static void ViewsWithinAView(List<IDisposable> made)
        {
            Handle_V3d_View outer = S<Handle_V3d_View>("Handle_V3d_View", made);
            var half = Keep(new NCollection_Vec2_double_(0.5, 0.5), made);
            var none = Keep(new NCollection_Vec2_double_(0, 0), made);
            var margins = Keep(new NCollection_Vec2_int_(1, 1), made);
            const Aspect_TypeOfTriedronPosition corner = Aspect_TypeOfTriedronPosition.Aspect_TOTP_RIGHT_LOWER;
            Action<Handle_V3d_View>[] places =
            [
                view => view.SetWindow(outer, half),
                view => view.SetWindow(outer, half, corner),
                view => view.SetWindow(outer, half, corner, none),
                view => view.SetWindow(outer, half, corner, none, margins),
            ];
            foreach (Action<Handle_V3d_View> place in places)
            {
                using Handle_V3d_View inner = S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made).CreateView();
                place(inner);
                Require.True(inner.IsSubview(), "The view is not within the other one.");
                inner.Redraw();
                inner.Remove();
            }
        }

        public static void WindowsOfTheDriver(List<IDisposable> made)
        {
            Handle_OpenGl_GraphicDriver driver = S<Handle_OpenGl_GraphicDriver>("Handle_OpenGl_GraphicDriver", made);
            S<Handle_V3d_View>("Handle_V3d_View", made); // The first window makes the context that the others share.
            Handle_Aspect_Window window = Keep(S<SceneWindow>("window2", made).AsAspect_Window(), made);
            using (Handle_OpenGl_Window made1 = driver.CreateRenderWindow(window, window, 0))
            using (Handle_OpenGl_Context context = made1.GetGlContext())
                Require.True(context.MakeCurrent(), "The window's context cannot be made current.");
            using (Handle_OpenGl_Window made2 = Handle_OpenGl_Window.Create())
            {
                made2.Init(driver, window, window, 0, Keep(driver.Options(), made), Keep(driver.GetSharedContext(), made));
                using Handle_OpenGl_Context context = made2.GetGlContext();
                Require.True(context.MakeCurrent(), "The window's context cannot be made current.");
            }
            foreach (bool derived in new[] { false, true })
            {
                using Handle_V3d_View view = S<Handle_V3d_Viewer>("Handle_V3d_Viewer", made).CreateView();
                using (Handle_Graphic3d_CView drawn = view.View())
                {
                    using Handle_OpenGl_View plain = Handle_OpenGl_View.DownCast(drawn);
                    using var alone = new Handle_Graphic3d_CView();
                    if (derived) plain.SetWindow(alone, window, 0);
                    else drawn.SetWindow(alone, window, 0);
                }
                view.Remove();
            }
        }

        public static void BoundBuffer(List<IDisposable> made)
        {
            Handle_OpenGl_Context context = Gl(made);
            Require.True(context.MakeCurrent(), "The context cannot be made current.");
            var indices = Keep(Handle_OpenGl_IndexBuffer.Create(), made);
            Require.True(indices.Create(context), "No buffer was made.");
            indices.Bind(context);
            indices.Unbind(context);
            Handle_OpenGl_Buffer buffer = Keep(indices.AsOpenGl_Buffer(), made);
            buffer.Bind(context);
            buffer.Unbind(context);
            indices.Release(context);
        }

        public static void LoadedFunctions(List<IDisposable> made)
        {
            Require.True(Gl(made).MakeCurrent(), "The context cannot be made current.");
            using var functions = new OpenGl_GlFunctions(); // The context uses this table from then on, so that it goes first.
            using Handle_OpenGl_Context context = Handle_OpenGl_Context.Create();
            Require.True(context.Init(), "The current context was not taken over.");
            functions.load(context, false);
            Require.True(context.GetField_core11fwd() != 0, "The context has no functions.");
        }

        public static void DumpedShader(List<IDisposable> made)
        {
            Handle_OpenGl_Context context = Gl(made);
            Require.True(context.MakeCurrent(), "The context cannot be made current.");
            var shader = Keep(Handle_OpenGl_ShaderObject.Create(0x8B31), made); // GL_VERTEX_SHADER.
            TCollection_AsciiString name = Ascii("direct-shader", made), folder = Ascii(".", made);
            Require.True(shader.Create(context) && shader.LoadSource(context, Ascii("void main() { gl_Position = vec4(0.0); }", made)), "No shader was made.");
            Require.True(!shader.updateDebugDump(context, name, folder, false, true), "The source was read again.");
            Require.True(File.Exists("direct-shader.vs"), "The source was not written.");
            shader.Release(context);
        }
#if OCCT_WINDOWS

        public static void WindowClassForms(List<IDisposable> made)
        {
            nint procedure = NativeLibrary.GetExport(NativeLibrary.Load("user32.dll"), "DefWindowProcW");
            int pid = Environment.ProcessId;
            Keep(Handle_WNT_WClass.Create(Ascii($"OCCTDirect_{pid}_3", made), procedure, 0u), made);
            Keep(Handle_WNT_WClass.Create(Ascii($"OCCTDirect_{pid}_4", made), procedure, 0u, 0), made);
            Keep(Handle_WNT_WClass.Create(Ascii($"OCCTDirect_{pid}_5", made), procedure, 0u, 0, 0), made);
            Keep(Handle_WNT_WClass.Create(Ascii($"OCCTDirect_{pid}_6", made), procedure, 0u, 0, 0, 0), made);
            Keep(Handle_WNT_WClass.Create(Ascii($"OCCTDirect_{pid}_7", made), procedure, 0u, 0, 0, 0, 0), made);
            Keep(Handle_WNT_WClass.Create(Ascii($"OCCTDirect_{pid}_8", made), procedure, 0u, 0, 0, 0, 0, Ascii("", made)), made);
        }
#else

        // ---- linux-x64 only: functions and members that OCCT's Windows libraries do not export.

        // ---- Fillets and chamfers between two planes, or a plane and a cylinder

        private const TopAbs_Orientation Ahead = TopAbs_Orientation.TopAbs_FORWARD;

        private static gp_Pln Wall(double x, double y, double z, List<IDisposable> made) => // Through the origin, with that normal.
            Keep(new gp_Pln(P(0, 0, 0, made), Keep(new gp_Dir(x, y, z), made)), made);

        private static gp_Lin Crease(double x, List<IDisposable> made) => Keep(new gp_Lin(P(x, 0, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made); // Along y.

        private static gp_Cylinder Pipe(bool upright, List<IDisposable> made) => Keep(new gp_Cylinder(upright
            ? Keep(new gp_Ax3(P(0, 0, 0, made), Up(made), Keep(new gp_Dir(1, 0, 0), made)), made)
            : Keep(new gp_Ax3(P(0, 0, 3, made), Keep(new gp_Dir(0, 1, 0), made), Keep(new gp_Dir(1, 0, 0), made)), made), 5), made); // It cuts z = 0 at x = -4 and 4.

        private static gp_Circ Rim(List<IDisposable> made) => Keep(new gp_Circ(Keep(new gp_Ax2(P(0, 0, 0, made), Up(made), Keep(new gp_Dir(1, 0, 0), made)), made), 5), made);

        private static (TopOpeBRepDS_DataStructure Structure, Handle_ChFiDS_SurfData Data) Blank(List<IDisposable> made) =>
            (Keep(new TopOpeBRepDS_DataStructure(), made), Keep(Handle_ChFiDS_SurfData.Create(), made));

        private static void Built(bool done, Handle_ChFiDS_SurfData data) => Require.True(done && data.Surf() > 0, "No surface was made.");

        public static void FilletOfTwoPlanes(List<IDisposable> made) => RoundedCrease(made);

        private static (TopOpeBRepDS_DataStructure Structure, Handle_ChFiDS_SurfData Data) RoundedCrease(List<IDisposable> made, bool crossing = false)
        {
            var (structure, data) = Blank(made);
            gp_Lin line = crossing ? Keep(new gp_Lin(P(0, 0, 0, made), Keep(new gp_Dir(1, 0, 0), made)), made) : Crease(0, made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeFillet(structure, data, Wall(0, 0, 1, made), crossing ? Wall(0, 1, 0, made) : Wall(1, 0, 0, made),
                Ahead, Ahead, 1, line, 0, Ahead), data);
            return (structure, data);
        }

        public static void ChamferOfTwoPlanes(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeChamfer(structure, data, ChFiDS_ChamfMode.ChFiDS_ClassicChamfer, Wall(0, 0, 1, made), Wall(1, 0, 0, made),
                Ahead, Ahead, 1, 2, Crease(0, made), 0, Ahead), data);
        }

        public static void AngledChamferOfTwoPlanes(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeChAsym(structure, data, Wall(0, 0, 1, made), Wall(1, 0, 0, made), Ahead, Ahead, 1, 0.6, Crease(0, made), 0, Ahead, true), data);
        }

        public static void FilletAlongAPipe(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeFillet(structure, data, Wall(0, 0, 1, made), Pipe(false, made), 0, 2 * Math.PI, Ahead, Ahead, 1, Crease(4, made), 0, Ahead, true), data);
        }

        public static void FilletAroundAPipe(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeFillet(structure, data, Wall(0, 0, 1, made), Pipe(true, made), 0, 2 * Math.PI, Ahead, Ahead, 1, Rim(made), 0, Ahead, true), data);
        }

        public static void ChamferAroundAPipe(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeChamfer(structure, data, ChFiDS_ChamfMode.ChFiDS_ClassicChamfer, Wall(0, 0, 1, made), Pipe(true, made), 0, 2 * Math.PI,
                Ahead, Ahead, 1, 1, Rim(made), 0, Ahead, true), data);
        }

        public static void AngledChamferAlongAPipe(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeChAsym(structure, data, Wall(0, 0, 1, made), Pipe(false, made), 0, 2 * Math.PI, Ahead, Ahead, 1, 0.6, Crease(4, made), 0, Ahead, true, true), data);
        }

        public static void AngledChamferAroundAPipe(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeChAsym(structure, data, Wall(0, 0, 1, made), Pipe(true, made), 0, 2 * Math.PI, Ahead, Ahead, 1, 0.6, Rim(made), 0, Ahead, true, true), data);
        }

        public static void BallAtThreePlanes(List<IDisposable> made)
        {
            var (structure, data) = Blank(made);
            Built(OCCTModelingFunctions.ChFiKPart_MakeRotule(structure, data, Wall(0, 0, 1, made), Wall(1, 0, 0, made), Wall(0, 1, 0, made), Ahead, Ahead, Ahead, 1, Ahead), data);
        }

        public static void SpineOfACorner(List<IDisposable> made)
        {
            Handle_Adaptor3d_Surface Flat(gp_Pln plane) => Keep(Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_Plane.Create(plane), made).AsGeom_Surface(), made)), made).AsAdaptor3d_Surface(), made);
            gp_Pln floor = Wall(0, 0, 1, made), wall = Wall(1, 0, 0, made);
            gp_Pnt2d On(gp_Pln plane, double x, double y, double z)
            {
                double u = 0, v = 0;
                ElSLib.Parameters(plane, P(x, y, z, made), ref u, ref v);
                return Q(u, v, made);
            }
            gp_Cylinder tube = Keep(new gp_Cylinder(), made);
            gp_Circ arc = Keep(new gp_Circ(), made);
            double first = -1, last = -1;
            OCCTModelingFunctions.ChFiKPart_CornerSpine(Flat(floor), Flat(wall), On(floor, 2, 0, 0), On(floor, 2, 5, 0), On(wall, 0, 0, 0), On(wall, 0, 0, 2), 2, tube, arc, ref first, ref last);
            Require.True(first == 0 && last > 0 && arc.Radius() == 2, $"The arc is {first} to {last}.");
        }

        public static void NumbersWithinAPeriod(List<IDisposable> made)
        {
            Require.Near(1, OCCTModelingFunctions.ChFi3d_InPeriod(1 + 4 * Math.PI, 0, 2 * Math.PI, 1e-9), 1e-9);
            Require.Near(1, OCCTModelingFunctions.ChFiKPart_InPeriod(1 - 2 * Math.PI, 0, 2 * Math.PI, 1e-9), 1e-9);
            var round = Keep(new IntRes2d_Domain(Q(1, 0, made), 0, 1e-7, Q(1, 0, made), 2 * Math.PI, 1e-7), made);
            Require.Near(1, OCCTModelingFunctions.NormalizeOnCircleDomain(1 + 2 * Math.PI, round), 1e-9);
        }

        public static void CommonCurveOfTwoPlanes(List<IDisposable> made)
        {
            gp_Pln floor = Wall(0, 0, 1, made), wall = Wall(1, 0, 0, made);
            Handle_Adaptor3d_Surface Flat(gp_Pln plane) => Keep(Keep(Handle_GeomAdaptor_Surface.Create(Keep(Keep(Handle_Geom_Plane.Create(plane), made).AsGeom_Surface(), made)), made).AsAdaptor3d_Surface(), made);
            NCollection_Array1_double At(double y)
            {
                var place = Keep(new NCollection_Array1_double(1, 4), made);
                double u = 0, v = 0;
                ElSLib.Parameters(floor, P(0, y, 0, made), ref u, ref v);
                place.SetValue(1, u); place.SetValue(2, v);
                ElSLib.Parameters(wall, P(0, y, 0, made), ref u, ref v);
                place.SetValue(3, u); place.SetValue(4, v);
                return place;
            }
            double reached = 0;
            foreach (bool whole in new[] { true, false })
            {
                Handle_Geom_Curve curve = Keep(new Handle_Geom_Curve(), made);
                Handle_Geom2d_Curve first = Keep(new Handle_Geom2d_Curve(), made), second = Keep(new Handle_Geom2d_Curve(), made);
                Require.True(whole ? OCCTModelingFunctions.ChFi3d_ComputeCurves(Flat(floor), Flat(wall), At(0), At(10), curve, first, second, 1e-4, 1e-4, ref reached)
                    : OCCTModelingFunctions.ChFi3d_ComputeCurves(Flat(floor), Flat(wall), At(0), At(10), curve, first, second, 1e-4, 1e-4, ref reached, false), "The planes have no common curve.");
            }
        }

        // ---- What the fillet builder asks about the edges and vertices of a solid

        private static ChFiDS_Map Around(TopoDS_Shape shape, TopAbs_ShapeEnum part, TopAbs_ShapeEnum whole, List<IDisposable> made)
        {
            var map = Keep(new ChFiDS_Map(), made);
            map.Fill(shape, part, whole);
            return map;
        }

        public static void EdgesOfACorner(List<IDisposable> made)
        {
            TopoDS_Shape box = FormShape(false, made);
            ChFiDS_Map edges = Around(box, TopAbs_ShapeEnum.TopAbs_VERTEX, TopAbs_ShapeEnum.TopAbs_EDGE, made), faces = Around(box, TopAbs_ShapeEnum.TopAbs_EDGE, TopAbs_ShapeEnum.TopAbs_FACE, made);
            TopoDS_Edge edge = EdgeOf(box, made);
            TopoDS_Vertex corner = Keep(TopExp.FirstVertex(edge), made);
            Require.True(OCCTModelingFunctions.ChFi3d_NumberOfEdges(corner, edges) == 3, "The corner has not three edges.");
            Require.True(OCCTModelingFunctions.ChFi3d_NbNotDegeneratedEdges(corner, edges) >= 3 && OCCTModelingFunctions.ChFi3d_NumberOfSharpEdges(corner, edges, faces) == 3, "The corner has not three sharp edges.");
            bool free = true;
            OCCTModelingFunctions.ChFi3d_ChercheBordsLibres(edges, corner, ref free, Keep(new TopoDS_Edge(), made), Keep(new TopoDS_Edge(), made));
            Require.True(!free, "The solid has a free border.");
            TopoDS_Face first = Keep(new TopoDS_Face(), made), second = Keep(new TopoDS_Face(), made);
            OCCTModelingFunctions.ChFi3d_conexfaces(edge, first, second, faces);
            Require.True(!first.IsNull() && !second.IsNull(), "The edge has not two faces.");
            TopoDS_Edge other = Enumerable.Range(1, 11).Select(i => EdgeOf(box, made, i))
                .First(e => !e.IsSame(edge) && (Keep(TopExp.FirstVertex(e), made).IsSame(corner) || Keep(TopExp.LastVertex(e), made).IsSame(corner)));
            Require.Near(Math.PI / 2, OCCTModelingFunctions.ChFi3d_AngleEdge(corner, edge, other), 1e-9);
        }

        public static void SolidOfASpine(List<IDisposable> made)
        {
            TopoDS_Shape box = FormShape(false, made);
            TopoDS_Edge edge = EdgeOf(box, made);
            var builder = Keep(new ChFi3d_FilBuilder(box), made);
            builder.Add(1, edge);
            Handle_ChFiDS_Spine spine = Keep(builder.Value(1), made);
            var structure = Keep(new TopOpeBRepDS_DataStructure(), made);
            Require.True(OCCTModelingFunctions.ChFi3d_SolidIndex(spine, structure, Around(box, TopAbs_ShapeEnum.TopAbs_EDGE, TopAbs_ShapeEnum.TopAbs_SOLID, made),
                Around(box, TopAbs_ShapeEnum.TopAbs_EDGE, TopAbs_ShapeEnum.TopAbs_SHELL, made)) > 0, "The solid has no number.");
        }

        public static void SurfacesOfTwoFillets(List<IDisposable> made)
        {
            var (structure, along) = RoundedCrease(made);
            var (others, across) = RoundedCrease(made, true);
            Handle_GeomAdaptor_Surface first = Keep(OCCTModelingFunctions.ChFi3d_BoundSurf(structure, along, 1, 2), made);
            Handle_GeomAdaptor_Surface second = Keep(OCCTModelingFunctions.ChFi3d_BoundSurf(others, across, 0, 0), made);
            Handle_GeomAdaptor_Surface whole = Keep(OCCTModelingFunctions.ChFi3d_BoundSurf(structure, along, 0, 0), made);
            // Both touch the plane z = 0: the lines x = 1 and y = 1 cross at (1, 1, 0).
            double u = 1.01, v = 1.01;
            gp_Pnt at = P(0, 0, 0, made);
            ChFiDS_FaceInterference one = Keep(along.InterferenceOnS1(), made), two = Keep(across.InterferenceOnS1(), made);
            foreach (ChFiDS_FaceInterference line in new[] { one, two }) { line.SetFirstParameter(0); line.SetLastParameter(10); }
            OCCTModelingFunctions.ChFi3d_ComputesIntPC(one, two, whole, second, ref u, ref v, at);
            Require.True(Math.Abs(at.X() - 1) < 1e-3 && Math.Abs(at.Y() - 1) < 1e-3 && Math.Abs(at.Z()) < 1e-3, $"The lines cross at ({at.X()}, {at.Y()}, {at.Z()}).");
            (u, v) = (1.01, 1.01);
            OCCTModelingFunctions.ChFi3d_ComputesIntPC(one, two, whole, second, ref u, ref v);
            Require.True(!first.IsNull(), "The bounded surface is missing.");
        }

        public static void ToleranceOfAPoint(List<IDisposable> made)
        {
            var structure = Keep(new TopOpeBRepDS_DataStructure(), made);
            int number = structure.AddPoint(Keep(new TopOpeBRepDS_Point(P(1, 2, 3, made), 1e-7), made));
            var box = Keep(new Bnd_Box(P(0, 0, 0, made), P(1, 1, 1, made)), made);
            OCCTModelingFunctions.ChFi3d_SetPointTolerance(structure, box, number);
            Require.True(Keep(structure.Point(number), made).Tolerance() > 1, "The point kept its tolerance.");
        }

        // ---- Other functions

        public static void PolynomialCircle(List<IDisposable> made)
        {
            NCollection_Array1_double Numbers() => Keep(new NCollection_Array1_double(1, 8), made);
            OCCTFoundationFunctions.BuildPolynomialCosAndSin(0, 1, 8, Numbers(), Numbers(), Numbers());
        }

        public static void ParsedExpression(List<IDisposable> made)
        {
            // ExprIntrp::Parse keeps the generator for the parser's actions; its result is taken away again.
            var parser = Keep(Handle_ExprIntrp_GenExp.Create(), made);
            parser.Process(Ascii("1+2", made));
            OCCTExpressFunctions.ExprIntrp_start_string("2*3");
            Require.True(OCCTExpressFunctions.ExprIntrpparse() == 0, "The expression was not parsed.");
            OCCTExpressFunctions.ExprIntrp_stop_string();
        }

        public static void RecordsOfAStepFile(List<IDisposable> made)
        {
            // As the parser does for #1=POINT(1.5); and #2=POINT(wrong);
            var data = Keep(new StepFile_ReadData(), made);
            void Text(string text) => data.CreateNewText(text, text.Length);
            void Start(string number)
            {
                Text(number); data.RecordIdent();
                Text("POINT"); data.RecordType();
            }
            Start("#1");
            data.PrepareNewArg();
            data.SetTypeArg(Interface_ParamType.Interface_ParamReal);
            Text("1.5"); data.CreateNewArg();
            data.RecordNewEntity();
            Start("#2");
            Text("wrong"); data.CreateErrorArg();
            data.RecordNewEntity();
            data.FinalOfHead();
            nint counts = System.Runtime.InteropServices.Marshal.AllocHGlobal(12);
            try
            {
                data.GetFileNbR(counts, counts + 4, counts + 8); // Back to the first record.
                data.NextRecord();
            }
            finally { System.Runtime.InteropServices.Marshal.FreeHGlobal(counts); }
            Require.True(data.GetNbRecord() == 2, $"{data.GetNbRecord()} records.");
        }

        public static void StepsOfACone(List<IDisposable> made)
        {
            TopoDS_Shape cone = Keep(Keep(new BRepPrimAPI_MakeCone(5, 2, 10), made).Shape(), made);
            var parameters = Keep(new IMeshTools_Parameters(), made);
            parameters.SetField_Angle(0.5);
            parameters.SetField_Deflection(0.1);
            parameters.SetField_MinSize(1e-3);
            var context = Keep(Handle_BRepMesh_Context.Create(), made);
            var model = Keep(Keep(Handle_BRepMesh_ModelBuilder.Create(), made).Perform(cone, parameters), made);
            for (int i = 0; i < model.FacesNb(); i++)
            {
                Handle_IMeshData_Face face = Keep(model.GetFace(i), made);
                if (Keep(face.GetSurface(), made).GetType() != GeomAbs_SurfaceType.GeomAbs_Cone) continue;
                var splitter = Keep(new BRepMesh_ConeRangeSplitter(), made);
                splitter.Reset(face, parameters);
                splitter.AddPoint(Q(0, 0, made));
                splitter.AddPoint(Q(6, 10, made));
                splitter.AdjustRange();
                face.SetDeflection(0.1);
                Keep(splitter.GetSplitSteps(parameters, Keep(new std_pair_int_int(), made)), made);
                return;
            }
            throw new InvalidOperationException("The cone has no conical face.");
        }

        // ---- OpenGL and X

        public static void ContextOfAWindow(List<IDisposable> made)
        {
            Handle_OpenGl_Context known = Gl(made); // Its window and GLX context are used again.
            Require.True(known.MakeCurrent(), "The context cannot be made current.");
            Require.True(Keep(Handle_OpenGl_Context.Create(), made).Init(known.Window(), known.GetDisplay(), known.RenderingContext()), "The context was not taken over.");
            Require.True(Keep(Handle_OpenGl_Context.Create(), made).Init(known.Window(), known.GetDisplay(), known.RenderingContext(), false), "The context was not taken over.");
        }

        public static void StateOfTheWorkspace(List<IDisposable> made)
        {
            Handle_OpenGl_Workspace workspace = Workspace(made);
            Require.True(workspace.Activate(), "The window's context cannot be made current.");
            workspace.ResetAppliedAspect();
            var image = Keep(Handle_Image_PixMap.Create(), made);
            Require.True(image.InitZero(Image_Format.Image_Format_RGBA, 8, 8), "No memory for the image.");
            Require.True(workspace.BufferDump(Keep(new Handle_OpenGl_FrameBuffer(), made), image, Graphic3d_BufferType.Graphic3d_BT_RGBA), "The window's pixels were not read.");
        }

        public static void ValueOfAUniform(List<IDisposable> made)
        {
            Handle_OpenGl_Context context = Gl(made);
            Require.True(context.MakeCurrent(), "The context cannot be made current.");
            var program = Keep(Handle_Graphic3d_ShaderProgram.Create(), made);
            program.PushVariableFloat(Ascii("uScale", made), 2);
            Handle_Graphic3d_ShaderVariable scale = Keep(Keep(program.Variables(), made).Value(1), made);
            // No source makes this program, so the context knows no place for the value and ignores it.
            Keep(new OpenGl_VariableSetterSelector(), made).Set(context, scale, Keep(Handle_OpenGl_ShaderProgram.Create(program), made));
        }

        public static void WindowOfTheApplication(List<IDisposable> made)
        {
            var display = Keep(Handle_Aspect_DisplayConnection.Create(), made);
            Require.True(Keep(Handle_Aspect_DisplayConnection.Create(display.GetDisplayAspect()), made).GetDisplayAspect() == display.GetDisplayAspect(), "Another display was taken.");
            var later = Keep(Handle_Aspect_DisplayConnection.Create(), made);
            later.Init(display.GetDisplayAspect());
            var own = Keep(Handle_Xw_Window.Create(display, "OCCT sweep", 0, 0, 64, 48), made);
            Require.True(Keep(Handle_Xw_Window.Create(display, own.NativeHandle()), made).NativeHandle() == own.NativeHandle(), "Another window was taken.");
            Require.True(Keep(Handle_Xw_Window.Create(display, own.NativeHandle(), own.NativeFBConfig()), made).NativeHandle() == own.NativeHandle(), "Another window was taken.");
        }
#endif
    }
}

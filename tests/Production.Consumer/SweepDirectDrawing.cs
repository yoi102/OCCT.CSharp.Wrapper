using OCCT;

// Ninth batch: presentations, their sets and the test harness's own objects.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        public static void SymmetricCircles(List<IDisposable> made) // Two circles of radius 5 at both sides of the y axis.
        {
            var structure = Keep(Handle_Graphic3d_Structure.Create(Structures(made)), made);
            gp_Dir up = Keep(new gp_Dir(0, 0, 1), made);
            var circle = Keep(new gp_Circ(Keep(new gp_Ax2(P(10, 0, 0, made), up), made), 5), made);
            var axis = Keep(new gp_Lin(P(0, 0, 0, made), Keep(new gp_Dir(0, 1, 0), made)), made);
            var drawer = Keep(Handle_Prs3d_Drawer.Create(), made);
            drawer.SetupOwnDefaults();
            DsgPrs_SymmetricPresentation.Add(structure, drawer, P(15, 0, 0, made), P(-15, 0, 0, made), circle, axis, P(0, 2, 0, made));
        }

        public static void ElementsOfIterators(List<IDisposable> made)
        {
            var pairs = Keep(new NCollection_Array1_std__pair_unsigned_int__int(1, 2), made);
            Keep(Keep(NCollection_IndexedIterator_std_random_access_iterator_tag_NCollection_Array1_std_p_3e84275b929de97a.Create(pairs), made).OperatorIndex(1), made);
            var slots = Keep(new NCollection_Array1_OpenGl_TextureSet__TextureSlot(1, 2), made);
            Keep(Keep(NCollection_IndexedIterator_std_random_access_iterator_tag_NCollection_Array1_OpenG_4af67fba31d51ba0.Create(slots), made).OperatorIndex(1), made);
            var maps = Keep(new NCollection_Array1_opencascade__handle_Graphic3d_TextureMap(1, 2), made);
            Keep(Keep(NCollection_IndexedIterator_std_random_access_iterator_tag_NCollection_Array1_openc_cb543d11905ec7f8.Create(maps), made).OperatorIndex(1), made);
        }

        // ---- Draw

        private static Draw_Interpretor Commands()
        {
            Draw_Interpretor interpreter = Draw.GetInterpretor();
            interpreter.Init();
            return interpreter;
        }

        /// The first registration of these commands always throws (the help text of "distmini" is in the place of its file name); BRepTest then takes them as registered.
        private static void ExtremaCommands(Draw_Interpretor interpreter)
        {
            try { BRepTest.ExtremaCommands(interpreter); } catch (ArgumentOutOfRangeException) { }
        }

        public static void CommandsOfTheFactory(List<IDisposable> made)
        {
            Draw_Interpretor interpreter = Commands();
            ExtremaCommands(interpreter);
            BOPTest.Factory(interpreter);
        }

        public static void CommandsOfAPlugin(List<IDisposable> made)
        {
            File.WriteAllText("DirectPlugin", "KEY : TKTopTest\n");
            var here = Keep(new TCollection_AsciiString(Environment.CurrentDirectory.Replace('\\', '/')), made);
            Draw_Interpretor interpreter = Commands();
            ExtremaCommands(interpreter);
            var key = Keep(new TCollection_AsciiString("KEY"), made);
            var file = Keep(new TCollection_AsciiString("DirectPlugin"), made);
            Draw.Load(interpreter, key, file, here, here, true);
            Draw.Load(interpreter, key, file, here, here);
        }

        public static void IsolinesOfAFace(List<IDisposable> made)
        {
            TopoDS_Face face = TopoDSFunctions.Face(Part(OperationBox(true, made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made));
            var lines = Keep(new DBRep_IsoBuilder(face, 100, 2), made);
            lines.LoadIsos(Keep(Handle_DBRep_Face.Create(face, lines.NbDomains(), Keep(new Draw_Color(Draw_ColorKind.Draw_blanc), made)), made));
        }

        public static void AttributeInABrowser(List<IDisposable> made)
        {
            var data = Keep(Handle_TDF_Data.Create(), made);
            TDF_Label root = Keep(data.Root(), made);
            Keep(Handle_TDataStd_Integer.Set(root, 7), made);
            var browser = Keep(Handle_DDF_Browser.Create(data), made);
            Keep(browser.OpenAttributeList(root), made);
            Keep(browser.OpenAttribute(1), made);
        }

        public static void RadiusOfACylinder(List<IDisposable> made)
        {
            TopoDS_Shape cylinder = Keep(Keep(new BRepPrimAPI_MakeCylinder(5, 10), made).Shape(), made);
            Until(Enumerable.Range(0, 3).Select(i => (Action)(() =>
            {
                TopoDS_Face face = TopoDSFunctions.Face(Part(cylinder, TopAbs_ShapeEnum.TopAbs_FACE, i, made));
                var surface = Keep(Handle_BRepAdaptor_Surface.Create(face), made);
                Require.True(surface.GetType() == GeomAbs_SurfaceType.GeomAbs_Cylinder, "The face is the cylinder.");
                Keep(Handle_DrawDim_Radius.Create(face), made).DrawOn(Display(made));
            })));
        }

        public static void ProjectorReadAgain(List<IDisposable> made)
        {
            using var stream = new NativeMemoryStream();
            stream.Write("0 1 0 0 0 0 1 0 0 0 0 1 0 "u8.ToArray());
            Keep(Handle_HLRTest_Projector.Restore(stream), made);
        }

        public static void EntryOfACommand(List<IDisposable> made) // What a Draw command gets: its name, the data framework's name, the label's entry.
        {
            var data = Keep(Handle_TDF_Data.Create(), made);
            Commands();
            Draw.Set("direct", Keep(Keep(Handle_DDF_Data.Create(data), made).AsDraw_Drawable3D(), made));
            nint[] words = [.. new[] { "command", "direct", "0:1" }.Select(System.Runtime.InteropServices.Marshal.StringToHGlobalAnsi)];
            nint list = System.Runtime.InteropServices.Marshal.AllocHGlobal(words.Length * IntPtr.Size);
            try
            {
                System.Runtime.InteropServices.Marshal.Copy(words, 0, list, words.Length);
                Require.True(QADNaming.Entry(list, Keep(new TDF_Label(), made)), "The label is found.");
            }
            finally
            {
                System.Runtime.InteropServices.Marshal.FreeHGlobal(list);
                foreach (nint word in words) System.Runtime.InteropServices.Marshal.FreeHGlobal(word);
            }
        }

        public static void EntitiesInADrawSession(List<IDisposable> made)
        {
            Commands();
            XSDRAW.LoadSession();
            XSDRAW.SetSession(GraphSession(made));
            Keep(XSDRAW.GetList("1", ""), made);
            Keep(XSDRAW.GetList("1"), made); // Without a text it reads the console.
        }

        public static void NameOfTheCurrentView(List<IDisposable> made)
        {
            Commands();
            Handle_V3d_View view = S<Handle_V3d_View>("Handle_V3d_View", made);
            ViewerTest.InitViewName(Keep(new TCollection_AsciiString("direct"), made), view);
            ViewerTest.CurrentView(view);
            Keep(ViewerTest.GetCurrentViewName(), made);
        }
    }
}

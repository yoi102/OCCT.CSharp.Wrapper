using OCCT;

// Ninth batch: entities of IGES files made whole, read and written by their own tools.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        private static Handle_IGESData_IGESReaderData IgesData(List<IDisposable> made) => Keep(Handle_IGESData_IGESReaderData.Create(1, 10), made);

        private static IGESData_ParamReader IgesParameters(List<IDisposable> made, params (string Text, Interface_ParamType Type, int Entity)[] values)
        {
            var parameters = Keep(Handle_Interface_ParamSet.Create(values.Length + 1), made);
            foreach ((string text, Interface_ParamType type, int entity) in values) parameters.Append(Keep(Utf8Symbol.Intern(text), made), text.Length, type, entity);
            return Keep(new IGESData_ParamReader(Keep(parameters.Params(0, 0), made), ReadingCheck(made), 0, values.Length + 1, 1), made); // The count includes the type number that a file puts first.
        }

        // y = t² over [0, 1].
        private static Handle_IGESGeom_SplineCurve IgesCurve(List<IDisposable> made)
        {
            Handle_NCollection_HArray2_double Polynomial(params double[] values)
            {
                var table = Keep(Handle_NCollection_HArray2_double.Create(1, 1, 1, 4), made);
                for (int i = 0; i < 4; i++) table.SetValue(1, i + 1, values[i]);
                return table;
            }
            var curve = Keep(Handle_IGESGeom_SplineCurve.Create(), made);
            curve.Init(3, 2, 3, HeldReals(made, 0, 1), Polynomial(0, 1, 0, 0), Polynomial(0, 0, 1, 0), Polynomial(0, 0, 0, 0), HeldReals(made, 1, 1, 0, 0), HeldReals(made, 1, 2, 2, 0), HeldReals(made, 0, 0, 0, 0));
            return curve;
        }

        public static void IgesSplineCurve(List<IDisposable> made)
        {
            Handle_IGESGeom_SplineCurve curve = IgesCurve(made), copy = Keep(Handle_IGESGeom_SplineCurve.Create(), made);
            var tool = Keep(new IGESGeom_ToolSplineCurve(), made);
            Handle_IGESData_IGESModel model = S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made);
            tool.OwnCopy(curve, copy, Keep(new Interface_CopyTool(Keep(model.AsInterface_InterfaceModel(), made), IgesProtocol(false, made)), made));
            Require.True(copy.NbSegments() == 1, "The copy has the segment.");
            tool.WriteOwnParams(curve, Writer("OwnParams", made));
        }

        private static Handle_IGESGeom_SplineSurface IgesSurface(List<IDisposable> made) // x = u, y = v, z = 0: the coefficients go by 1, u, u², u³, v, uv...
        {
            Handle_NCollection_HArray2_opencascade__handle_NCollection_HArray1_double Patch(int one)
            {
                var table = Keep(Handle_NCollection_HArray2_opencascade__handle_NCollection_HArray1_double.Create(1, 1, 1, 1), made);
                table.SetValue(1, 1, HeldReals(made, [.. Enumerable.Range(0, 16).Select(i => i == one ? 1.0 : 0.0)]));
                return table;
            }
            var surface = Keep(Handle_IGESGeom_SplineSurface.Create(), made);
            surface.Init(3, 1, HeldReals(made, 0, 1), HeldReals(made, 0, 1), Patch(1), Patch(4), Patch(-1));
            return surface;
        }

        public static void IgesSplineSurface(List<IDisposable> made)
        {
            var surface = Keep(new Handle_Geom_BSplineSurface(), made);
            IGESConvGeom.SplineSurfaceFromIGES(IgesSurface(made), 1e-4, 1e-4, surface);
            Require.True(!surface.IsNull(), "The surface is converted.");
        }

        public static void TransferredIgesSurface(List<IDisposable> made)
        {
            var transfer = Keep(new IGESToBRep_BasicSurface(), made);
            transfer.SetModel(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made));
            Keep(transfer.TransferSplineSurface(IgesSurface(made)), made);
        }

        public static void ReadIgesSplineSurface(List<IDisposable> made)
        {
            (string, Interface_ParamType, int) Whole(int value) => (value.ToString(System.Globalization.CultureInfo.InvariantCulture), Interface_ParamType.Interface_ParamInteger, 0);
            (string, Interface_ParamType, int) Real(double value) => (value.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture), Interface_ParamType.Interface_ParamReal, 0);
            IEnumerable<(string, Interface_ParamType, int)> Patch(int one) => Enumerable.Range(0, 16).Select(i => Real(i == one ? 1 : 0));
            // One patch, then the arbitrary values that the format asks for at the ends of both directions.
            var parameters = IgesParameters(made, [Whole(3), Whole(1), Whole(1), Whole(1), Real(0), Real(1), Real(0), Real(1), .. Patch(1), .. Patch(4), .. Patch(-1), .. Enumerable.Repeat(Real(0), 200)]);
            var surface = Keep(Handle_IGESGeom_SplineSurface.Create(), made);
            Keep(new IGESGeom_ToolSplineSurface(), made).ReadOwnParams(surface, IgesData(made), parameters);
            Require.True(surface.NbUSegments() == 1, "The patch is read.");
        }

        private static Handle_IGESData_IGESEntity IgesLine(double x1, double y1, double x2, double y2, List<IDisposable> made)
        {
            var line = Keep(Handle_IGESGeom_Line.Create(), made);
            line.Init(Keep(new gp_XYZ(x1, y1, 0), made), Keep(new gp_XYZ(x2, y2, 0), made));
            return Keep(line.AsIGESData_IGESEntity(), made);
        }

        public static void ReadDimensionedIgesGeometry(List<IDisposable> made) // One dimension of one line: entity 1 of the file for both.
        {
            Handle_IGESData_IGESReaderData data = IgesData(made);
            data.SetDirPart(1, 110, 1, 0, 0, 0, 0, 0, 0, 0, 1, 110, 0, 0, 1, 0, 0, 0, "", "", "", "");
            data.BindEntity(1, Keep(IgesLine(0, 0, 10, 0, made).AsStandard_Transient(), made));
            var parameters = IgesParameters(made, ("1", Interface_ParamType.Interface_ParamInteger, 0), ("1", Interface_ParamType.Interface_ParamInteger, 0),
                ("1", Interface_ParamType.Interface_ParamInteger, 1), ("1", Interface_ParamType.Interface_ParamInteger, 1));
            var geometry = Keep(Handle_IGESDimen_DimensionedGeometry.Create(), made);
            Keep(new IGESDimen_ToolDimensionedGeometry(), made).ReadOwnParams(geometry, data, parameters);
            Require.True(geometry.NbGeometryEntities() == 1, "The geometry is read.");
        }

        public static void IgesBoundaryOnAFace(List<IDisposable> made) // A border of four lines, given in space only.
        {
            (double X, double Y)[] corners = [(0, 0), (10, 0), (10, 10), (0, 10)];
            var curves = Keep(Handle_NCollection_HArray1_opencascade__handle_IGESData_IGESEntity.Create(1, 4), made);
            var senses = Keep(Handle_NCollection_HArray1_int.Create(1, 4), made);
            for (int i = 0; i < 4; i++)
            {
                (double x, double y) = corners[(i + 1) % 4];
                curves.SetValue(i + 1, IgesLine(corners[i].X, corners[i].Y, x, y, made));
                senses.SetValue(i + 1, 1);
            }
            var plane = Keep(Handle_IGESGeom_Plane.Create(), made);
            plane.Init(0, 0, 1, 0, Keep(new Handle_IGESData_IGESEntity(), made), Keep(new gp_XYZ(0, 0, 0), made), 0);
            var boundary = Keep(Handle_IGESGeom_Boundary.Create(), made);
            boundary.Init(0, 1, Keep(plane.AsIGESData_IGESEntity(), made), curves, senses, Keep(Handle_IGESBasic_HArray1OfHArray1OfIGESEntity.Create(1, 4), made));
            ShapeAlgo.Init();
            IGESToBRep.Init();
            var transfer = Keep(new IGESToBRep_TopoCurve(1e-4, 1e-4, 1e-4, true, false, false), made);
            transfer.SetModel(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made));
            transfer.SetTransferProcess(Keep(Handle_Transfer_TransientProcess.Create(), made));
            TopoDS_Face face = Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Pln(P(0, 0, 0, made), Keep(new gp_Dir(0, 0, 1), made)), made)), made).Face(), made);
            Keep(transfer.TransferBoundaryOnFace(face, boundary, Keep(new gp_Trsf2d(), made), 1), made);
        }

        public static void RecordOfAnIgesLine(List<IDisposable> made)
        {
            Handle_IGESData_IGESReaderData data = IgesData(made);
            data.SetDirPart(1, 110, 1, 0, 0, 0, 0, 0, 0, 0, 1, 110, 0, 0, 1, 0, 0, 0, "", "", "", "");
            foreach (string value in new[] { "110", "0.0", "0.0", "0.0", "10.0", "0.0", "0.0" })
                data.AddParam(1, Keep(Utf8Symbol.Intern(value), made), value.Length == 3 && value != "0.0" ? Interface_ParamType.Interface_ParamInteger : Interface_ParamType.Interface_ParamReal);
            data.InitParams(1);
            var line = Keep(Handle_IGESGeom_Line.Create(), made);
            Handle_Standard_Transient record = Keep(Keep(line.AsIGESData_IGESEntity(), made).AsStandard_Transient(), made);
            data.BindEntity(1, record);
            var tool = Keep(new IGESData_IGESReaderTool(data, Keep(Handle_IGESData_Protocol.DownCast(IgesProtocol(false, made)), made)), made);
            tool.Prepare(Keep(new Handle_IGESData_FileRecognizer(), made));
            tool.AnalyseRecord(1, record, ReadingCheck(made));
        }

        public static void ResultsOfAnIgesElement(List<IDisposable> made) // One value in one layer at one place.
        {
            Handle_NCollection_HArray1_int One(int value)
            {
                var list = Keep(Handle_NCollection_HArray1_int.Create(1, 1), made);
                list.SetValue(1, value);
                return list;
            }
            var places = Keep(Handle_IGESBasic_HArray1OfHArray1OfInteger.Create(1, 1), made);
            places.SetValue(1, One(1));
            var values = Keep(Handle_IGESBasic_HArray1OfHArray1OfReal.Create(1, 1), made);
            values.SetValue(1, HeldReals(made, 7));
            var results = Keep(Handle_IGESAppli_ElementResults.Create(), made);
            results.Init(Keep(new Handle_IGESDimen_GeneralNote(), made), 1, 0, 1, 0, One(1), Keep(Handle_NCollection_HArray1_opencascade__handle_IGESAppli_FiniteElement.Create(1, 1), made),
                One(1), One(1), One(0), One(1), places, values);
            Require.True(results.ResultData(1, 1, 0, 0) == 7, "The value is found."); // Layers and places count from zero.
        }

        public static void ViewOfAnIgesSorter(List<IDisposable> made)
        {
            var sorter = Keep(Handle_IGESSelect_ViewSorter.Create(), made);
            sorter.SetModel(S<Handle_IGESData_IGESModel>("Handle_IGESData_IGESModel", made));
            sorter.AddEntity(Keep(Keep(Handle_IGESDraw_View.Create(), made).AsIGESData_IGESEntity(), made));
            Keep(sorter.SetItem(1, false), made);
            sorter.SortSingleViews(false);
            Keep(sorter.SetItem(1, true), made);
        }

        public static void ShapeSentToAnIgesModel(List<IDisposable> made)
        {
            Handle_IGESControl_Controller.Init();
            var controller = Keep(Handle_IGESControl_Controller.Create(false), made);
            Handle_Interface_InterfaceModel model = Keep(controller.NewModel(), made);
            model.SetProtocol(IgesProtocol(false, made));
            controller.TransferWriteShape(S<TopoDS_Shape>("TopoDS_Shape", made), Keep(Handle_Transfer_FinderProcess.Create(), made), model, 0);
            controller.TransferWriteShape(S<TopoDS_Shape>("TopoDS_Shape", made), Keep(Handle_Transfer_FinderProcess.Create(), made), model);
        }

        public static void IgesFileReadAgain(List<IDisposable> made)
        {
            Handle_IGESControl_Controller.Init();
            var writer = Keep(new IGESControl_Writer(), made);
            Require.True(writer.AddShape(OperationBox(true, made)) && writer.Write("direct.igs"), "The file is written.");
            byte[] name = System.Text.Encoding.UTF8.GetBytes("direct.igs\0");
            var protocol = Keep(Handle_IGESData_Protocol.DownCast(IgesProtocol(false, made)), made);
            var none = Keep(new Handle_IGESData_FileRecognizer(), made);
            foreach (bool modes in new[] { true, false })
            {
                var model = Keep(Handle_IGESData_IGESModel.Create(), made);
                int failed = modes ? OCCTIGESFunctions.IGESFile_Read(name, model, protocol, none, false) : OCCTIGESFunctions.IGESFile_Read(name, model, protocol, none);
                Require.True(failed == 0 && model.NbEntities() > 0, $"Reading returned {failed} with {model.NbEntities()} entities.");
            }
        }
    }
}

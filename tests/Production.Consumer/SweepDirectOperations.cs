using OCCT;

// Ninth batch: the old Boolean operations (TopOpeBRep). Each pair of solids fills its own data structure.
internal static partial class SweepCases
{
    private static partial class Direct
    {
        private sealed record Operation(TopoDS_Shape First, TopoDS_Shape Second, TopOpeBRep_DSFiller Filler, Handle_TopOpeBRepDS_HDataStructure Data) : IDisposable
        {
            public TopOpeBRepDS_DataStructure Structure => Data.ChangeDS();
            public void Dispose() { } // Its parts are kept on their own.
        }

        private static readonly string[] OperationKinds = ["corner", "stacked", "aligned", "drilled", "cylinders", "ball", "roof"];

        private static Operation OldOperation(string kind, List<IDisposable> made) => Shared("operation " + kind, () =>
        {
            TopoDS_Shape Box(double x, double y, double z, double size) => Keep(Keep(new BRepPrimAPI_MakeBox(P(x, y, z, made), size, size, size), made).Shape(), made);
            TopoDS_Shape Cylinder(double z, double x, double radius, double height, gp_Pnt at) =>
                Keep(Keep(new BRepPrimAPI_MakeCylinder(Keep(new gp_Ax2(at, Keep(new gp_Dir(x, 0, z), made)), made), radius, height), made).Shape(), made);
            TopoDS_Shape first = kind == "cylinders" ? Cylinder(1, 0, 5, 20, P(0, 0, -10, made)) : Box(0, 0, 0, 10);
            TopoDS_Shape second = kind switch
            {
                "corner" => Box(5, 5, 5, 10),
                "stacked" => Box(5, 5, 10, 10),
                "aligned" => Box(5, 0, 0, 10),
                "drilled" => Cylinder(1, 0, 3, 20, P(5, 5, -5, made)),
                "cylinders" => Cylinder(0, 1, 3, 20, P(-10, 0, 0, made)),
                "roof" => Roof(made),
                _ => Keep(Keep(new BRepPrimAPI_MakeSphere(P(10, 10, 10, made), 4), made).Shape(), made),
            };
            var data = Keep(Handle_TopOpeBRepDS_HDataStructure.Create(), made);
            var filler = Keep(new TopOpeBRep_DSFiller(), made);
            filler.Insert(first, second, data);
            return new Operation(first, second, filler, data);
        }, made);

        // A box on one of its edges, which lies in the face z = 10 of the first box.
        private static TopoDS_Shape Roof(List<IDisposable> made)
        {
            var turn = Keep(new gp_Trsf(), made);
            turn.SetRotation(Keep(new gp_Ax1(P(5, 2, 10, made), Keep(new gp_Dir(0, 1, 0), made)), made), -Math.PI / 4);
            TopoDS_Shape box = Keep(Keep(new BRepPrimAPI_MakeBox(P(5, 2, 10, made), 4, 4, 4), made).Shape(), made);
            return Keep(Keep(new BRepBuilderAPI_Transform(box, turn, true), made).Shape(), made);
        }

        private static Handle_TopOpeBRepBuild_HBuilder OldBuild(string kind, List<IDisposable> made) => Shared("old build " + kind, () =>
        {
            Operation operation = OldOperation(kind, made);
            var build = Keep(Handle_TopOpeBRepBuild_HBuilder.Create(Keep(new TopOpeBRepDS_BuildTool(), made)), made);
            build.Perform(operation.Data, operation.First, operation.Second);
            build.MergeSolids(operation.First, TopAbs_State.TopAbs_OUT, operation.Second, TopAbs_State.TopAbs_OUT);
            return build;
        }, made);

        // The calls in turn, until one returns.
        private static void Until(IEnumerable<Action> calls)
        {
            var reasons = new Dictionary<string, int>();
            foreach (Action call in calls)
            {
                try { call(); return; }
                catch (Exception failure) when (failure is not OutOfMemoryException)
                {
                    string reason = $"{failure.GetType().Name} {failure.Message}";
                    reasons[reason] = reasons.GetValueOrDefault(reason) + 1;
                }
            }
            throw new InvalidOperationException($"None of {reasons.Values.Sum()} calls returned: {string.Join("; ", reasons.OrderByDescending(reason => reason.Value).Take(4).Select(reason => $"{reason.Value} x {reason.Key}"))}");
        }

        private static IEnumerable<(Operation Operation, int Index)> Shapes(TopAbs_ShapeEnum type, List<IDisposable> made)
        {
            foreach (string kind in OperationKinds)
            {
                Operation operation;
                try { operation = OldOperation(kind, made); } catch (Exception) { continue; }
                for (int i = 1, count = operation.Structure.NbShapes(); i <= count; i++)
                    if (Keep(operation.Structure.Shape(i), made).ShapeType() == type) yield return (operation, i);
            }
        }

        private static IEnumerable<(Operation Operation, int Index, Handle_TopOpeBRepDS_Interference Interference)> Found(TopAbs_ShapeEnum type, List<IDisposable> made)
        {
            foreach ((Operation operation, int index) in Shapes(type, made))
            {
                var list = Keep(new NCollection_List_opencascade__handle_TopOpeBRepDS_Interference(Keep(operation.Structure.ShapeInterferences(index), made)), made);
                while (list.Size() > 0)
                {
                    yield return (operation, index, Keep(list.First(), made));
                    list.RemoveFirst();
                }
            }
        }

        private static TopoDS_Shape At(Operation operation, int index, List<IDisposable> made) => Keep(operation.Structure.Shape(index), made);
        private static TopoDS_Edge EdgeAt(Operation operation, int index, List<IDisposable> made) => Keep(TopoDSFunctions.Edge(At(operation, index, made)), made);
        private static TopoDS_Face FaceAt(Operation operation, int index, List<IDisposable> made) => Keep(TopoDSFunctions.Face(At(operation, index, made)), made);

        private static NCollection_List_opencascade__handle_TopOpeBRepDS_Interference NoInterferences(List<IDisposable> made) =>
            Keep(new NCollection_List_opencascade__handle_TopOpeBRepDS_Interference(), made);

        private static NCollection_List_opencascade__handle_TopOpeBRepDS_Interference Copies(Operation operation, int index, List<IDisposable> made) =>
            Keep(new NCollection_List_opencascade__handle_TopOpeBRepDS_Interference(Keep(operation.Structure.ShapeInterferences(index), made)), made);

        // ---- The data structure

        public static void SectionEdgesOfAnOperation(List<IDisposable> made) =>
            Until(OperationKinds.Select(kind => (Action)(() =>
            {
                TopOpeBRepDS_DataStructure data = OldOperation(kind, made).Structure;
                Keep(data.SectionEdge(1), made);
                Keep(data.SectionEdge(1, false), made);
            })));

        public static void ParameterOfAnInterference(List<IDisposable> made) => OCCTModelingFunctions.FDS_Parameter(Interference("point", made));

        public static void FacesOfOneDomain(List<IDisposable> made)
        {
            Operation operation = OldOperation("stacked", made);
            (Operation _, int index) = Shapes(TopAbs_ShapeEnum.TopAbs_FACE, made).First(face => ReferenceEquals(face.Operation, operation));
            TopoDS_Face face = FaceAt(operation, index, made);
            (Operation _, int edge) = Shapes(TopAbs_ShapeEnum.TopAbs_EDGE, made).First(found => ReferenceEquals(found.Operation, operation));
            OCCTModelingFunctions.FDS_aresamdom(operation.Structure, edge, index, index);
            OCCTModelingFunctions.FDS_aresamdom(operation.Structure, EdgeOf(face, made), face, face);
            OCCTModelingFunctions.FDS_EdgeIsConnexToSameDomainFaces(EdgeOf(face, made), operation.Data);
        }

        public static void StateOfAPointOnAnEdge(List<IDisposable> made)
        {
            var classifier = Keep(new TopOpeBRepTool_ShapeClassifier(), made);
            Until(new[] { -10.0, 0.0 }.SelectMany(corner => Enumerable.Range(0, 4).Select(i => (Action)(() =>
                OCCTModelingFunctions.FSC_StateEonFace(EdgeOf(SquareFace(corner, made), made, i), 0.5, SquareFace(-10, made), classifier)))));
        }

        public static void ParametersAroundAPoint(List<IDisposable> made) =>
            Until(Shapes(TopAbs_ShapeEnum.TopAbs_EDGE, made).Select(edge => (Action)(() =>
            {
                double lower = 0, upper = 0;
                OCCTModelingFunctions.FDS_getupperlower(edge.Operation.Data, edge.Index, 5, ref lower, ref upper);
            })));

        public static void InterferencesOfAnEdge(List<IDisposable> made) =>
            Until(Shapes(TopAbs_ShapeEnum.TopAbs_EDGE, made).Select(edge => (Action)(() =>
            {
                OCCTModelingFunctions.FDS_repvg2(edge.Operation.Structure, edge.Index, TopOpeBRepDS_Kind.TopOpeBRepDS_POINT, Copies(edge.Operation, edge.Index, made), NoInterferences(made));
                OCCTModelingFunctions.FUN_select3dinterference(edge.Index, edge.Operation.Structure, NoInterferences(made), NoInterferences(made),
                    Copies(edge.Operation, edge.Index, made), NoInterferences(made), NoInterferences(made), NoInterferences(made), NoInterferences(made));
            })));

        public static void FilteredEdge(List<IDisposable> made) =>
            Until(Shapes(TopAbs_ShapeEnum.TopAbs_EDGE, made).Select(edge => (Action)(() => Keep(new TopOpeBRepDS_Filter(edge.Operation.Data), made).ProcessEdgeInterferences(edge.Index))));

        public static void ReducedEdge(List<IDisposable> made) =>
            Until(Shapes(TopAbs_ShapeEnum.TopAbs_EDGE, made).Select(edge => (Action)(() => Keep(new TopOpeBRepDS_EIR(edge.Operation.Data), made).ProcessEdgeInterferences(edge.Index))));

        public static void FilteredFace(List<IDisposable> made) =>
            Until(Shapes(TopAbs_ShapeEnum.TopAbs_FACE, made).Select(face => (Action)(() =>
            {
                var splits = Keep(new NCollection_DataMap_TopoDS_Shape_TopOpeBRepDS_ListOfShapeOn1State_TopTools_ShapeMapHasher(), made);
                Keep(new TopOpeBRepDS_Filter(face.Operation.Data), made).ProcessFaceInterferences(face.Index, splits);
            })));

        public static void ReducedFace(List<IDisposable> made) =>
            Until(Shapes(TopAbs_ShapeEnum.TopAbs_FACE, made).Select(face => (Action)(() =>
            {
                var splits = Keep(new NCollection_DataMap_TopoDS_Shape_TopOpeBRepDS_ListOfShapeOn1State_TopTools_ShapeMapHasher(), made);
                Keep(new TopOpeBRepDS_FIR(face.Operation.Data), made).ProcessFaceInterferences(face.Index, splits);
            })));

        public static void PointOnAnEdge(List<IDisposable> made)
        {
            var tool = Keep(TopOpeBRepDS_FaceInterferenceTool.Create(OldOperation("corner", made).Structure), made);
            tool.SetEdgePntPar(P(1, 0, 0, made), 0.5);
            double parameter = 0;
            tool.GetEdgePntPar(P(0, 0, 0, made), ref parameter);
        }

        public static void GapsOfAnOperation(List<IDisposable> made)
        {
            // Points of an edge, and the edges and faces that are said to carry them.
            Until(Found(TopAbs_ShapeEnum.TopAbs_EDGE, made).Select(found => (Action)(() =>
            {
                TopoDS_Edge edge = EdgeAt(found.Operation, found.Index, made);
                var tool = Keep(Handle_TopOpeBRepDS_GapTool.Create(found.Operation.Data), made);
                tool.SetParameterOnEdge(found.Interference, edge, 0.5);
                var filler = Keep(new TopOpeBRepDS_GapFiller(found.Operation.Data), made);
                filler.IsOnEdge(found.Interference, edge);
            })));
        }

        public static void PointsOfAGap(List<IDisposable> made) =>
            Until(Curves(made).Select(curve => (Action)(() =>
            {
                var filler = Keep(new TopOpeBRepDS_GapFiller(curve.Operation.Data), made);
                var associated = NoInterferences(made);
                filler.FindAssociatedPoints(curve.Interference, associated);
            })));

        public static void FacesOfAGap(List<IDisposable> made) =>
            Until(Curves(made).SelectMany(curve => Enumerable.Range(0, 6).Select(i => (Action)(() =>
            {
                var filler = Keep(new TopOpeBRepDS_GapFiller(curve.Operation.Data), made);
                TopoDS_Face face = TopoDSFunctions.Face(Part(curve.Operation.First, TopAbs_ShapeEnum.TopAbs_FACE, i, made));
                filler.IsOnFace(curve.Interference, face);
            }))));

        public static void DistancesOfAGap(List<IDisposable> made) =>
            Until(Curves(made).SelectMany(curve => Enumerable.Range(0, 6).Select(i => (Action)(() =>
            {
                var filler = Keep(new TopOpeBRepDS_GapFiller(curve.Operation.Data), made);
                TopoDS_Face face = TopoDSFunctions.Face(Part(curve.Operation.First, TopAbs_ShapeEnum.TopAbs_FACE, i, made));
                var list = NoInterferences(made);
                Keep(list.Append(curve.Interference), made);
                filler.FilterByIncidentDistance(face, curve.Interference, list);
            }))));

        private static IEnumerable<(Operation Operation, Handle_TopOpeBRepDS_Interference Interference)> Curves(List<IDisposable> made)
        {
            foreach (string kind in OperationKinds)
            {
                Operation operation;
                try { operation = OldOperation(kind, made); } catch (Exception) { continue; }
                for (int i = 1, count = operation.Structure.NbCurves(); i <= count; i++)
                {
                    var list = Keep(new NCollection_List_opencascade__handle_TopOpeBRepDS_Interference(Keep(operation.Structure.CurveInterferences(i), made)), made);
                    while (list.Size() > 0)
                    {
                        yield return (operation, Keep(list.First(), made));
                        list.RemoveFirst();
                    }
                }
            }
        }

        // ---- The builder

        public static void ReversedTopology(List<IDisposable> made)
        {
            var topology = Keep(new TopOpeBRepBuild_GTopo(Fusion(made)), made);
            topology.SetReverse(true);
            topology.Reverse();
        }

        public static void SectionOfABuild(List<IDisposable> made) =>
            Until(OperationKinds.Select(kind => (Action)(() =>
            {
                Handle_TopOpeBRepBuild_HBuilder build = OldBuild(kind, made);
                build.InitSection();
                Require.True(build.MoreSection(), "The section has an edge.");
                Keep(build.CurrentSection(), made);
            })));

        public static void NewFacesOfABuild(List<IDisposable> made) // The operation makes no new surfaces: only the list of index 0 exists.
        {
            Handle_TopOpeBRepBuild_HBuilder build = OldBuild("corner", made);
            Until(new Action[] { () => Keep(build.ChangeBuilder().NewFaces(0), made), () => Keep(build.ChangeBuilder().NewFaces(1), made) });
            Until(new Action[] { () => Keep(build.NewFaces(0), made), () => Keep(build.NewFaces(1), made) });
        }

        private static IEnumerable<(TopOpeBRepBuild_Builder Builder, Operation Operation)> Builders(List<IDisposable> made)
        {
            foreach (string kind in OperationKinds)
            {
                TopOpeBRepBuild_Builder builder;
                try { builder = OldBuild(kind, made).ChangeBuilder(); } catch (Exception) { continue; }
                yield return (builder, OldOperation(kind, made));
            }
        }

        private static TopOpeBRepBuild_GTopo Merge(TopAbs_ShapeEnum type, List<IDisposable> made) => Keep(TopOpeBRepBuild_GTool.GFusUnsh(type, type), made);

        public static void WiresOfABuild(List<IDisposable> made) =>
            Until(Builders(made).SelectMany(build => Enumerable.Range(0, 6).Select(i => (Action)(() =>
            {
                TopoDS_Shape face = Part(build.Operation.First, TopAbs_ShapeEnum.TopAbs_FACE, i, made);
                TopoDS_Shape other = Part(build.Operation.Second, TopAbs_ShapeEnum.TopAbs_FACE, 0, made);
                TopOpeBRepBuild_WireEdgeSet Set() => Keep(new TopOpeBRepBuild_WireEdgeSet(face), made);
                Keep(new TopOpeBRepBuild_WireEdgeSet(face, 0), made);
                TopOpeBRepBuild_GTopo topology = Merge(TopAbs_ShapeEnum.TopAbs_FACE, made);
                build.Builder.GFillFaceWES(face, ShapeList(made, other), topology, Set());
                build.Builder.GFillWireWES(Part(face, TopAbs_ShapeEnum.TopAbs_WIRE, 0, made), ShapeList(made, other), topology, Set());
                build.Builder.GFillEdgeWES(EdgeOf(face, made), ShapeList(made, other), topology, Set());
            }))));

        public static void MergedEdgeOfABuild(List<IDisposable> made) =>
            Until(Builders(made).SelectMany(build => Enumerable.Range(0, 6).Select(i => (Action)(() =>
            {
                TopoDS_Shape face = Part(build.Operation.First, TopAbs_ShapeEnum.TopAbs_FACE, i, made);
                build.Builder.GMergeEdgeWES(EdgeOf(face, made), Merge(TopAbs_ShapeEnum.TopAbs_FACE, made), Keep(new TopOpeBRepBuild_WireEdgeSet(face), made));
            }))));

        public static void EdgesOfABuild(List<IDisposable> made) =>
            Until(Builders(made).SelectMany(build => Enumerable.Range(0, 12).Select(i => (Action)(() =>
            {
                TopoDS_Edge edge = EdgeOf(build.Operation.First, made, i);
                build.Builder.GFillEdgesPVS(ShapeList(made, edge), ShapeList(made, EdgeOf(build.Operation.Second, made)), Merge(TopAbs_ShapeEnum.TopAbs_EDGE, made), Keep(new TopOpeBRepBuild_PaveSet(edge), made));
            }))));

        public static void PointsOfABuild(List<IDisposable> made) =>
            Until(Builders(made).SelectMany(build => Enumerable.Range(0, 12).Select(i => (Action)(() =>
            {
                TopoDS_Edge edge = EdgeOf(build.Operation.First, made, i);
                var points = Keep(build.Operation.Data.EdgePoints(edge), made);
                Require.True(points.More(), "The edge has a point.");
                build.Builder.GFillPointTopologyPVS(edge, points, Merge(TopAbs_ShapeEnum.TopAbs_EDGE, made), Keep(new TopOpeBRepBuild_PaveSet(edge), made));
            }))));

        public static void SurfacesOfABuild(List<IDisposable> made) // The operation makes no new surfaces: only the list of index 0 exists.
        {
            TopOpeBRepBuild_Builder builder = OldBuild("corner", made).ChangeBuilder();
            var enters = Keep(new TopOpeBRepDS_Transition(TopAbs_State.TopAbs_OUT, TopAbs_State.TopAbs_IN), made);
            var surface = Keep(Handle_TopOpeBRepDS_SolidSurfaceInterference.Create(enters, TopOpeBRepDS_Kind.TopOpeBRepDS_SOLID, 1, TopOpeBRepDS_Kind.TopOpeBRepDS_SURFACE, 0), made);
            var list = NoInterferences(made);
            Keep(list.Append(Keep(surface.AsTopOpeBRepDS_Interference(), made)), made);
            builder.GFillSurfaceTopologySFS(Keep(TopOpeBRepDS_SurfaceIterator.Create(list), made), Merge(TopAbs_ShapeEnum.TopAbs_SOLID, made), Keep(new TopOpeBRepBuild_ShellFaceSet(), made));
        }

        public static void ListedFacesOfABuild(List<IDisposable> made) // Only for shapes that the data structure knows.
        {
            nint title = System.Runtime.InteropServices.Marshal.StringToHGlobalAnsi("faces : ");
            try
            {
                TopOpeBRepBuild_Builder builder = OldBuild("stacked", made).ChangeBuilder();
                Operation operation = OldOperation("stacked", made);
                TopoDS_Shape known = Enumerable.Range(0, 6).Select(i => Part(operation.First, TopAbs_ShapeEnum.TopAbs_FACE, i, made)).First(face => operation.Structure.Shape(face) > 0);
                builder.GdumpSAMDOM(ShapeList(made, known), title);
            }
            finally { System.Runtime.InteropServices.Marshal.FreeHGlobal(title); }
        }

        public static void FaceMadeByABuild(List<IDisposable> made) =>
            Until(Builders(made).SelectMany(build => Enumerable.Range(0, 6).Select(i => (Action)(() =>
            {
                build.Builder.GMapShapes(build.Operation.First, build.Operation.Second); // Which solid a face belongs to.
                Keep(build.Builder.KPmakeface(Part(build.Operation.First, TopAbs_ShapeEnum.TopAbs_FACE, i, made), ShapeList(made, Part(build.Operation.Second, TopAbs_ShapeEnum.TopAbs_FACE, 0, made)),
                    TopAbs_State.TopAbs_OUT, TopAbs_State.TopAbs_OUT, false, false), made);
            }))));

        public static void ParameterOnAReference(List<IDisposable> made) =>
            Until(Builders(made).SelectMany(build => Enumerable.Range(0, 12).Select(i => (Action)(() =>
            {
                TopoDS_Edge edge = EdgeOf(build.Operation.First, made, i);
                double parameter = 0;
                build.Builder.GParamOnReference(TopoDSFunctions.Vertex(Part(edge, TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made)), edge, ref parameter);
            }))));

        public static void FaceAgainstAShell(List<IDisposable> made)
        {
            var classifier = Keep(TopOpeBRepBuild_ShellFaceClassifier.Create(Keep(new TopOpeBRepBuild_BlockBuilder(SolidFaces(true, made)), made)), made);
            classifier.CompareElementToShape(Part(OperationBox(true, made), TopAbs_ShapeEnum.TopAbs_FACE, 0, made), Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_SHELL, 0, made));
        }

        public static void BlockOfEdgesAsAFace(List<IDisposable> made)
        {
            TopOpeBRepBuild_WireEdgeSet set = FaceEdges(true, made);
            set.InitShapes();
            set.InitStartElements();
            var blocks = Keep(new TopOpeBRepBuild_BlockBuilder(set), made);
            blocks.InitBlock();
            Require.True(blocks.MoreBlock(), "The edges make a block.");
            var classifier = Keep(TopOpeBRepBuild_WireEdgeClassifier.Create(OperationPart("F", made)!, blocks), made);
            Keep(classifier.LoopToShape(Keep(Handle_TopOpeBRepBuild_Loop.Create(Keep(blocks.BlockIterator(), made)), made)), made);
        }

        public static void StatesOfNeighbours(List<IDisposable> made)
        {
            var faces = Keep(new NCollection_IndexedDataMap_TopoDS_Shape_NCollection_List_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
            TopExp.MapShapesAndAncestors(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_EDGE, TopAbs_ShapeEnum.TopAbs_FACE, faces);
            var edges = Keep(new NCollection_IndexedDataMap_TopoDS_Shape_NCollection_List_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
            TopExp.MapShapesAndAncestors(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_VERTEX, TopAbs_ShapeEnum.TopAbs_EDGE, edges);
            Until(new[] { edges, faces }.Select(map => (Action)(() => TopOpeBRepBuild_Tools.FindState2(
                ReferenceEquals(map, edges) ? Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made) : EdgeOf(OperationBox(false, made), made), TopAbs_State.TopAbs_IN, map,
                Keep(new NCollection_Map_TopoDS_Shape_TopTools_ShapeMapHasher(), made), Keep(new NCollection_DataMap_TopoDS_Shape_TopAbs_State_TopTools_ShapeMapHasher(), made)))));
        }

        // Faces in one plane: their common parts.
        private static void OnOneFace(bool flat, List<IDisposable> made, Action<TopOpeBRepBuild_BuilderON, Handle_TopOpeBRepDS_Interference, Operation, TopOpeBRepBuild_Builder> call) =>
            Until(Builders(made).SelectMany(build => Enumerable.Range(0, 6).SelectMany(i => new[] { build.Operation.First, build.Operation.Second }.Select(solid => (Action)(() =>
            {
                TopoDS_Shape face = Part(solid, TopAbs_ShapeEnum.TopAbs_FACE, i, made);
                var common = Keep(new TopOpeBRepBuild_BuilderON(), made);
                TopOpeBRepBuild_GTopo topology = Merge(TopAbs_ShapeEnum.TopAbs_FACE, made);
                TopOpeBRepBuild_WireEdgeSet edges = Keep(new TopOpeBRepBuild_WireEdgeSet(face), made);
                NCollection_List_TopoDS_Shape others = Keep(new NCollection_List_TopoDS_Shape(), made);
                build.Builder.GMapShapes(build.Operation.First, build.Operation.Second);
                if (flat) common.Perform2d(build.Builder, face, topology, others, edges);
                else common.Perform(build.Builder, face, topology, others, edges);
                int number = build.Operation.Structure.Shape(face);
                NCollection_List_opencascade__handle_TopOpeBRepDS_Interference list = Copies(build.Operation, number, made);
                for (; list.Size() > 0; list.RemoveFirst())
                {
                    Handle_TopOpeBRepDS_Interference interference = Keep(list.First(), made);
                    if (!common.GFillONCheckI(interference)) continue;
                    call(common, interference, build.Operation, build.Builder);
                    return;
                }
                throw new InvalidOperationException($"No common part of {face.ShapeType()} {number}.");
            })))));

        public static void CommonPartOfFaces(List<IDisposable> made) => OnOneFace(false, made, (common, interference, _, _) => common.GFillONPartsWES1(interference));

        public static void CommonPieceOfFaces(List<IDisposable> made) => OnOneFace(false, made, (common, interference, operation, builder) =>
        {
            TopOpeBRepDS_Kind geometry = default, support = default;
            int edge = 0, face = 0;
            OCCTModelingFunctions.FDS_data(interference, ref geometry, ref edge, ref support, ref face);
            common.GFillONPartsWES2(interference, Keep(Keep(builder.Splits(At(operation, edge, made), TopAbs_State.TopAbs_ON), made).First(), made));
        });

        public static void CommonPieceOfFlatFaces(List<IDisposable> made) => OnOneFace(true, made, (common, interference, operation, builder) =>
        {
            TopOpeBRepDS_Kind geometry = default, support = default;
            int edge = 0, face = 0;
            OCCTModelingFunctions.FDS_data(interference, ref geometry, ref edge, ref support, ref face);
            common.GFillONParts2dWES2(interference, Keep(Keep(builder.Splits(At(operation, edge, made), TopAbs_State.TopAbs_ON), made).First(), made));
        });

        // ---- The meeting of two faces

        private static TopoDS_Face FaceOn(gp_Pln plane, double u1, double u2, double v1, double v2, List<IDisposable> made) =>
            Keep(Keep(new BRepBuilderAPI_MakeFace(plane, u1, u2, v1, v2), made).Face(), made);

        private static (TopoDS_Face First, TopoDS_Face Second) FacePair(string kind, List<IDisposable> made)
        {
            gp_Ax3 Frame(gp_Pnt at, double nx, double nz, double x, double y, double z) => Keep(new gp_Ax3(at, Keep(new gp_Dir(nx, 0, nz), made), Keep(new gp_Dir(x, y, z), made)), made);
            TopoDS_Face floor = FaceOn(Keep(new gp_Pln(Frame(P(0, 0, 0, made), 0, 1, 1, 0, 0)), made), -10, 10, -10, 10, made);
            TopoDS_Face Round(double radius, double angle1, double angle2, gp_Ax3 frame) =>
                Keep(Keep(new BRepBuilderAPI_MakeFace(Keep(new gp_Cylinder(frame, radius), made), angle1, angle2, -10, 10), made).Face(), made);
            return kind switch
            {
                // The second face stands on the border x = 10 of the first: same length, or shorter.
                "border" => (floor, FaceOn(Keep(new gp_Pln(Frame(P(10, 0, 0, made), 1, 0, 0, 1, 0)), made), -10, 10, -10, 10, made)),
                "inside" => (floor, FaceOn(Keep(new gp_Pln(Frame(P(0, 0, 0, made), 1, 0, 0, 1, 0)), made), -5, 5, 0, 10, made)),
                "crossing" => (floor, FaceOn(Keep(new gp_Pln(Frame(P(0, 0, 0, made), 1, 0, 0, 1, 0)), made), -5, 5, -10, 10, made)),
                "tangent" => (floor, Round(5, 0, 2 * Math.PI, Frame(P(0, 0, 5, made), 1, 0, 0, 1, 0))),
                "half tangent" => (floor, Round(5, Math.PI / 2, 2 * Math.PI, Frame(P(0, 0, 5, made), 1, 0, 0, 1, 0))),
                _ => (Round(5, 0, 2 * Math.PI, Frame(P(0, 0, 0, made), 0, 1, 1, 0, 0)), Round(3, 0, 2 * Math.PI, Frame(P(0, 0, 0, made), 1, 0, 0, 1, 0))),
            };
        }

        private static readonly string[] MeetingKinds = ["border", "inside", "crossing", "tangent", "half tangent", "cylinders"];

        private static TopOpeBRep_FacesIntersector Meeting(string kind, List<IDisposable> made) => Shared("meeting " + kind, () =>
        {
            (TopoDS_Face first, TopoDS_Face second) = FacePair(kind, made);
            var meeting = new TopOpeBRep_FacesIntersector();
            meeting.Perform(first, second);
            return meeting;
        }, made);

        private static IEnumerable<(string Kind, TopOpeBRep_LineInter Line)> Lines(List<IDisposable> made)
        {
            foreach (string kind in MeetingKinds)
            {
                TopOpeBRep_FacesIntersector meeting;
                try { meeting = Meeting(kind, made); meeting.PrepareLines(); } catch (Exception) { continue; }
                for (int i = 1, count = meeting.IsEmpty() ? 0 : meeting.NbLines(); i <= count; i++) yield return (kind, Keep(meeting.ChangeLine(i), made));
            }
        }

        private static IEnumerable<(string Kind, TopOpeBRep_LineInter Line, TopOpeBRep_VPointInter Point)> Ends(List<IDisposable> made)
        {
            foreach ((string kind, TopOpeBRep_LineInter line) in Lines(made))
                for (int i = 1, count = line.NbVPoint(); i <= count; i++) yield return (kind, line, Keep(line.ChangeVPoint(i), made));
        }

        public static void CurrentLineOfAMeeting(List<IDisposable> made)
        {
            TopOpeBRep_FacesIntersector meeting = Meeting("crossing", made);
            meeting.InitLine();
            Require.True(meeting.MoreLine(), "The faces meet in a line.");
            Keep(meeting.CurrentLine(), made);
        }

        public static void WalkedLine(List<IDisposable> made) =>
            Until(Lines(made).Where(line => line.Line.TypeLineCurve() == TopOpeBRep_TypeLineCurve.TopOpeBRep_WALKING).Select(line => (Action)(() =>
            {
                (TopoDS_Face first, TopoDS_Face second) = FacePair(line.Kind, made);
                Handle_Geom_Curve space = Keep(TopOpeBRep_GeomTool.MakeBSpline1fromWALKING3d(line.Line), made);
                Handle_Geom2d_Curve one = Keep(TopOpeBRep_GeomTool.MakeBSpline1fromWALKING2d(line.Line, 1), made), two = Keep(TopOpeBRep_GeomTool.MakeBSpline1fromWALKING2d(line.Line, 2), made);
                var points = Keep(TopOpeBRep_WPointInterIterator.Create(line.Line), made);
                points.Init();
                Keep(points.CurrentWP(), made);
                var tool = Keep(new TopOpeBRepTool_CurveTool(Keep(new TopOpeBRepTool_GeomTool(TopOpeBRepTool_OutCurveType.TopOpeBRepTool_APPROX, true, true, true), made)), made);
                double space3 = 0, plane2 = 0;
                tool.MakeCurves(space.FirstParameter(), space.LastParameter(), space, one, two, first, second, Keep(new Handle_Geom_Curve(), made), Keep(new Handle_Geom2d_Curve(), made),
                    Keep(new Handle_Geom2d_Curve(), made), ref space3, ref plane2);
            })));

        public static void PartOfALine(List<IDisposable> made) =>
            Until(Lines(made).Select(line => (Action)(() => Keep(line.Line.Curve(1, 2), made))));

        public static void SituationOfALine(List<IDisposable> made) =>
            Until(Lines(made).Select(line => (Action)(() => { line.Line.SituationS1(); line.Line.SituationS2(); })));

        public static void CornersOfALine(List<IDisposable> made)
        {
            Until(Ends(made).Select(end => (Action)(() => Keep(end.Point.VertexOnS1(), made))));
            Until(Ends(made).Select(end => (Action)(() => Keep(end.Point.VertexOnS2(), made))));
        }

        public static void PositionOfACorner(List<IDisposable> made) =>
            Until(Ends(made).SelectMany(end => Enumerable.Range(1, 2).Select(i => (Action)(() =>
            {
                Require.True(i == 1 ? end.Point.IsOnDomS1() : end.Point.IsOnDomS2(), "The point lies on a border.");
                (TopoDS_Face first, TopoDS_Face second) = FacePair(end.Kind, made);
                Keep(new TopOpeBRep_VPointInterClassifier(), made).VPointPosition(i == 1 ? first : second, end.Point, i, Keep(new TopOpeBRep_PointClassifier(), made), true, 1e-5);
            }))));

        public static void CornersOfARestriction(List<IDisposable> made) =>
            Until(Lines(made).Where(line => line.Line.TypeLineCurve() == TopOpeBRep_TypeLineCurve.TopOpeBRep_RESTRICTION && line.Line.NbVPoint() > 0).Select(line => (Action)(() =>
            {
                TopOpeBRep_VPointInter one = Keep(line.Line.VPoint(1), made), two = Keep(line.Line.VPoint(line.Line.NbVPoint()), made);
                TopOpeBRep_FacesFiller.VPParamOnER(one, line.Line);
                TopOpeBRep_FacesFiller.EqualpPonR(line.Line, one, two);
            })));

        // The filler of a pair of faces that meet, with the line it works on.
        private static void OnALine(List<IDisposable> made, bool restriction, Action<TopOpeBRep_FacesFiller, TopOpeBRep_LineInter, TopoDS_Face> call) =>
            Until(MeetingKinds.Select(kind => (Action)(() =>
            {
                (TopoDS_Face first, TopoDS_Face second) = FacePair(kind, made);
                var data = Keep(Handle_TopOpeBRepDS_HDataStructure.Create(), made);
                data.ChangeDS().AddShape(first, 1);
                data.ChangeDS().AddShape(second, 2);
                var meeting = Keep(new TopOpeBRep_FacesIntersector(), made);
                meeting.Perform(first, second);
                var filler = Keep(new TopOpeBRep_FacesFiller(), made);
                filler.Insert(first, second, meeting, data);
                for (meeting.InitLine(); meeting.MoreLine(); meeting.NextLine())
                {
                    TopOpeBRep_LineInter line = Keep(meeting.CurrentLine(), made);
                    if (restriction != (line.TypeLineCurve() == TopOpeBRep_TypeLineCurve.TopOpeBRep_RESTRICTION) || line.NbVPoint() == 0) continue;
                    filler.LoadLine(line);
                    call(filler, line, first);
                    return;
                }
                throw new InvalidOperationException("No such line.");
            })));

        public static void PositionOnARestriction(List<IDisposable> made) => OnALine(made, true, (filler, line, _) => filler.VP_PositionOnR(line));

        public static void PointOffARestriction(List<IDisposable> made) => OnALine(made, false, (filler, line, _) =>
        {
            var points = Keep(TopOpeBRep_VPointInterIterator.Create(line), made);
            points.Init();
            Require.True(points.More(), "The line has a point.");
            filler.ProcessVPInotonR(points);
        });

        public static void PointOnARestriction(List<IDisposable> made) => OnALine(made, false, (filler, line, face) =>
        {
            var points = Keep(TopOpeBRep_VPointInterIterator.Create(line), made);
            for (points.Init(); points.More(); points.Next())
            {
                int side = Keep(points.CurrentVP(), made).ShapeIndex();
                if (side is not (1 or 2)) continue;
                filler.ProcessVPIonR(points, Keep(filler.FaceFaceTransition(line, side), made), face, side);
                return;
            }
            throw new InvalidOperationException("No point lies on a border.");
        });

        public static void TransitionOfABorder(List<IDisposable> made) =>
            Until(Ends(made).SelectMany(end => Enumerable.Range(1, 2).Select(i => (Action)(() =>
            {
                Require.True(i == 1 ? end.Point.IsOnDomS1() : end.Point.IsOnDomS2(), "The point lies on a border.");
                (TopoDS_Face first, TopoDS_Face second) = FacePair(end.Kind, made);
                TopoDS_Shape own = Keep(i == 1 ? end.Point.ArcOnS1() : end.Point.ArcOnS2(), made);
                Keep(TopOpeBRep_FFTransitionTool.ProcessEdgeONTransition(end.Point, i, EdgeOf(i == 1 ? second : first, made), own, i == 1 ? first : second), made);
            }))));

        public static void EdgeThroughAFace(List<IDisposable> made)
        {
            var pierced = (TopOpeBRep_FaceEdgeIntersector)OperationReceiver("TopOpeBRep_FaceEdgeIntersector", "", made)!;
            Keep(TopOpeBRep_PointGeomTool.MakePoint(pierced), made);
            Keep(new TopOpeBRep_FaceEdgeFiller(), made).Insert(SquareFace(-10, made), PiercingEdge(made), pierced, Keep(Handle_TopOpeBRepDS_HDataStructure.Create(), made));
        }

        public static void EdgesOfTwoFaces(List<IDisposable> made)
        {
            Operation operation = OldOperation("stacked", made);
            var shapes = Keep(new TopOpeBRep_ShapeIntersector(), made);
            shapes.InitIntersection(operation.First, operation.Second);
            while (shapes.MoreIntersection()) shapes.NextIntersection();
            Until(Enumerable.Range(0, 36).Select(i => (Action)(() =>
            {
                TopoDS_Face first = TopoDSFunctions.Face(Part(operation.First, TopAbs_ShapeEnum.TopAbs_FACE, i / 6, made)), second = TopoDSFunctions.Face(Part(operation.Second, TopAbs_ShapeEnum.TopAbs_FACE, i % 6, made));
                shapes.InitIntersection(first, second, first, second);
            })));
        }

        public static void MeetingOfFlatFaces(List<IDisposable> made)
        {
            var shapes = Keep(new TopOpeBRep_ShapeIntersector2d(), made);
            shapes.InitIntersection(SquareFace(-10, made), SquareFace(0, made));
            Require.True(shapes.MoreIntersection(), "The faces overlap.");
            Keep(shapes.CurrentGeomShape(1), made);
        }

        // ---- The curves of an operation

        private static IEnumerable<(Operation Operation, TopOpeBRepDS_Curve Curve)> MeetingCurves(List<IDisposable> made)
        {
            foreach (string kind in OperationKinds)
            {
                Operation operation;
                try { operation = OldOperation(kind, made); } catch (Exception) { continue; }
                for (int i = 1, count = operation.Structure.NbCurves(); i <= count; i++) yield return (operation, Keep(operation.Structure.Curve(i), made));
            }
        }

        private static TopoDS_Edge EdgeFrom(TopOpeBRepDS_Curve curve, List<IDisposable> made)
        {
            double first = 0, last = 0;
            Require.True(curve.Range(ref first, ref last), "The curve has ends.");
            return Keep(Keep(new BRepBuilderAPI_MakeEdge(Keep(curve.Curve(), made), first, last), made).Edge(), made);
        }

        private static TopOpeBRepDS_BuildTool CurveTool(TopOpeBRepTool_OutCurveType type, List<IDisposable> made) => Keep(new TopOpeBRepDS_BuildTool(type), made);

        public static void EdgeOnACurve(List<IDisposable> made) =>
            Until(MeetingCurves(made).Select(curve => (Action)(() =>
            {
                TopOpeBRepDS_BuildTool tool = CurveTool(TopOpeBRepTool_OutCurveType.TopOpeBRepTool_APPROX, made);
                var edge = Keep(new TopoDS_Edge(), made);
                tool.MakeEdge(edge, curve.Curve, curve.Operation.Structure);
            })));

        public static void ParameterOnACurve(List<IDisposable> made) =>
            Until(MeetingCurves(made).Select(curve => (Action)(() =>
            {
                TopoDS_Edge edge = EdgeFrom(curve.Curve, made);
                CurveTool(TopOpeBRepTool_OutCurveType.TopOpeBRepTool_APPROX, made).Parameter(curve.Curve, edge, Part(edge, TopAbs_ShapeEnum.TopAbs_VERTEX, 0, made));
            })));

        public static void PlaneCurvesOfACurve(List<IDisposable> made) =>
            Until(MeetingCurves(made).Select(curve => (Action)(() =>
            {
                var copy = Keep(new TopOpeBRepDS_Curve(curve.Curve), made);
                CurveTool(TopOpeBRepTool_OutCurveType.TopOpeBRepTool_APPROX, made).ComputePCurves(curve.Curve, EdgeFrom(curve.Curve, made), copy, true, true, true);
            })));

        public static void RecomputedCurves(List<IDisposable> made) =>
            Until(MeetingCurves(made).Select(curve => (Action)(() =>
            {
                int number = -1;
                TopoDS_Edge edge = EdgeFrom(curve.Curve, made);
                CurveTool(TopOpeBRepTool_OutCurveType.TopOpeBRepTool_APPROX, made).RecomputeCurves(curve.Curve, edge, edge, ref number, curve.Operation.Data);
            })));

        public static void ApproximatedCurves(List<IDisposable> made) =>
            Until(MeetingCurves(made).Where(curve => curve.Curve.IsWalk()).Select(curve => (Action)(() =>
            {
                int number = -1;
                CurveTool(TopOpeBRepTool_OutCurveType.TopOpeBRepTool_APPROX, made).ApproxCurves(curve.Curve, EdgeFrom(curve.Curve, made), ref number, curve.Operation.Data);
            })));

        public static void NearestFaceAtAnEdge(List<IDisposable> made) // InitBlock chooses the face that the others are compared with.
        {
            TopoDS_Shape shell = Part(OperationBox(false, made), TopAbs_ShapeEnum.TopAbs_SHELL, 0, made);
            var parts = Keep(new TopOpeBRepTool_REGUS(), made);
            parts.Init(shell);
            Require.True(parts.MapS() && parts.InitBlock(), "The shell has a first face.");
            var edges = Keep(new NCollection_IndexedDataMap_TopoDS_Shape_NCollection_List_TopoDS_Shape_TopTools_ShapeMapHasher(), made);
            TopExp.MapShapesAndAncestors(shell, TopAbs_ShapeEnum.TopAbs_EDGE, TopAbs_ShapeEnum.TopAbs_FACE, edges);
            int found = 0;
            for (int i = 1; i <= edges.Extent(); i++)
            {
                var face = Keep(new TopoDS_Face(), made);
                if (parts.NearestF(TopoDSFunctions.Edge(Keep(edges.FindKey(i), made)), Keep(edges.FindFromIndex(i), made), face)) found++;
            }
            Require.True(found > 0, "An edge of the first face has a nearest one.");
        }
    }
}

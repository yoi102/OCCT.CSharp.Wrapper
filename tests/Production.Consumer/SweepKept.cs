// Step 13 of the sweep: members that need the object of an earlier batch (SweepWorkflows.cs, SweepReceivers.cs, SweepObjects.cs, SweepStates.cs).
// The seventh and eighth batch (SweepRemainders.cs) prepare other objects of the same classes, for other members. With those, the members below threw
// or ended the process, although they had run in the matrix cp103-01 (complete run of step 13 on 2026-12-16, wf-smoke-13). A smoke that only
// selects members without evidence does not show such a loss: run all of step 13 again after a change of its objects.
internal static partial class SweepCases
{
    private static readonly Dictionary<string, HashSet<string>> KeptMembers = new(StringComparer.Ordinal)
    {
        ["BRepExtrema_DistShapeShape"] = ["ParOnEdgeS1(Int32,Double&)", "ParOnEdgeS2(Int32,Double&)", "ParOnFaceS1(Int32,Double&,Double&)"],
        ["BRepSweep_Translation"] = ["DirectSolid(TopoDS_Shape,Sweep_NumShape)",
            "SetDirectingPCurve(TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,Sweep_NumShape,TopAbs_Orientation)",
            "SetDirectingParameter(TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,Sweep_NumShape,Sweep_NumShape)",
            "SetGeneratingPCurve(TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,Sweep_NumShape,Sweep_NumShape,TopAbs_Orientation)",
            "SetGeneratingParameter(TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,Sweep_NumShape)",
            "SetPCurve(TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,Sweep_NumShape,TopAbs_Orientation)",
            "SetParameters(TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,TopoDS_Shape,Sweep_NumShape)"],
        ["BiTgte_Blend"] = ["Face(TopoDS_Shape)", "Surface(TopoDS_Shape)"],
        ["Bnd_Tools"] = ["Bnd2BVH(Bnd_Box)"],
        ["Geom2dHatch_Hatcher"] = ["ComputeDomains(Int32)", "Domain(Int32,Int32)", "ElementCurve(Int32)", "HatchingCurve(Int32)", "IsDone(Int32)", "NbDomains(Int32)",
            "NbPoints(Int32)", "Point(Int32,Int32)", "RemHatching(Int32)", "Status(Int32)", "Trim(Int32)", "TrimDone(Int32)", "TrimFailed(Int32)"],
        ["GeomInt_IntSS"] = ["MakeBSpline(Handle_IntPatch_WLine,Int32,Int32)", "MakeBSpline2d(Handle_IntPatch_WLine,Int32,Int32,Boolean)"],
        ["HLRBRep_Curve"] = ["Poles(Handle_Geom_BSplineCurve,NCollection_Array1_gp_Pnt2d)",
            "PolesAndWeights(Handle_Geom_BSplineCurve,NCollection_Array1_gp_Pnt2d,NCollection_Array1_double)"],
        ["HLRBRep_Surface"] = ["Cone()", "Cylinder()", "NbUKnots()", "NbUPoles()", "NbVKnots()", "NbVPoles()", "Sphere()", "Torus()", "UDegree()", "UPeriod()", "VDegree()",
            "VPeriod()"],
        ["Handle_Adaptor3d_CurveOnSurface"] = ["BSpline()", "Bezier()", "Circle()", "Degree()", "Ellipse()", "Hyperbola()", "NbKnots()", "NbPoles()", "Parabola()"],
        ["Handle_FSD_BinaryFile"] = ["BeginWriteInfoSection()", "EndWriteDataSection()", "OperatorShiftLeft(Boolean)", "OperatorShiftLeft(Char)", "OperatorShiftLeft(Double)",
            "OperatorShiftLeft(Int32)", "OperatorShiftLeft(Single)", "OperatorShiftLeftMutable(Char)", "PutBoolean(Boolean)", "PutCharacter(Char)", "PutExtCharacter(Char)",
            "PutInteger(Int32)", "PutReal(Double)", "PutReference(Int32)", "PutShortReal(Single)",
            "ReadInfo(Int32&,TCollection_AsciiString,TCollection_AsciiString,TCollection_AsciiString,TCollection_AsciiString,TCollection_ExtendedString,TCollection_AsciiString,TCollection_ExtendedString,NCollection_Sequence_TCollection_AsciiString)",
            "SetRefSectionSize(Int32)", "SetTypeSectionSize(Int32)", "WriteComment(NCollection_Sequence_TCollection_ExtendedString)",
            "WriteInfo(Int32,TCollection_AsciiString,TCollection_AsciiString,TCollection_AsciiString,TCollection_AsciiString,TCollection_ExtendedString,TCollection_AsciiString,TCollection_ExtendedString,NCollection_Sequence_TCollection_AsciiString)",
            "WritePersistentObjectHeader(Int32,Int32)", "WriteReferenceType(Int32,Int32)", "WriteTypeInformations(Int32,TCollection_AsciiString)"],
        ["Handle_GeomAdaptor_SurfaceOfRevolution"] = ["Cone()", "Cylinder()", "Plane()", "Sphere()", "Torus()"],
        ["Handle_IGESGeom_BSplineCurve"] = ["Knot(Int32)", "Pole(Int32)", "TransformedPole(Int32)", "Weight(Int32)"],
        ["Handle_IGESGeom_BSplineSurface"] = ["IsPolynomial()", "KnotU(Int32)", "KnotV(Int32)", "NbKnotsU()", "NbKnotsV()", "Pole(Int32,Int32)",
            "TransformedPole(Int32,Int32)", "Weight(Int32,Int32)"],
        ["Handle_STEPCAFControl_ActorWrite"] = [
            "TransferSubShape(Handle_Transfer_Finder,Handle_StepShape_ShapeDefinitionRepresentation,Handle_StepGeom_GeometricRepresentationItem,Handle_Transfer_FinderProcess)",
            "TransferSubShape(Handle_Transfer_Finder,Handle_StepShape_ShapeDefinitionRepresentation,Handle_StepGeom_GeometricRepresentationItem,Handle_Transfer_FinderProcess,StepData_Factors)",
            "TransferSubShape(Handle_Transfer_Finder,Handle_StepShape_ShapeDefinitionRepresentation,Handle_StepGeom_GeometricRepresentationItem,Handle_Transfer_FinderProcess,StepData_Factors,Handle_NCollection_HSequence_TopoDS_Shape)",
            "TransferSubShape(Handle_Transfer_Finder,Handle_StepShape_ShapeDefinitionRepresentation,Handle_StepGeom_GeometricRepresentationItem,Handle_Transfer_FinderProcess,StepData_Factors,Handle_NCollection_HSequence_TopoDS_Shape,Boolean)",
            "TransferSubShape(Handle_Transfer_Finder,Handle_StepShape_ShapeDefinitionRepresentation,Handle_StepGeom_GeometricRepresentationItem,Handle_Transfer_FinderProcess,StepData_Factors,Handle_NCollection_HSequence_TopoDS_Shape,Boolean,Message_ProgressRange)"],
        ["Handle_SelectMgr_BaseFrustum"] = ["ScaleAndTransform(Int32,gp_GTrsf,Handle_SelectMgr_FrustumBuilder)"],
        ["Handle_SelectMgr_BaseIntersector"] = ["ScaleAndTransform(Int32,gp_GTrsf,Handle_SelectMgr_FrustumBuilder)"],
        ["Handle_SelectMgr_Frustum_4_"] = ["ScaleAndTransform(Int32,gp_GTrsf,Handle_SelectMgr_FrustumBuilder)"],
        ["IntPatch_PrmPrmIntersection"] = ["Line(Int32)", "NewLine(Handle_Adaptor3d_Surface,Handle_Adaptor3d_Surface,Int32,Int32,Int32,Int32)"],
        ["Standard_Dump"] = ["InitRealValues(TCollection_AsciiString,Int32&,NCollection_Array1_double)"],
        ["math_FunctionSetWithDerivatives"] = ["Derivatives(math_VectorBase_double_,math_Matrix)"],
        ["math_Powell"] = ["Minimum()"],
    };

    // The key of a target of step 13 is "workflow|OCCT.<type>|<member> from workflow".
    private static bool IsKept(Target target) =>
        target.Key.Split('|') is [_, _, { } member] && KeptMembers.TryGetValue(target.Type.Name, out HashSet<string>? members) && members.Contains(member.Replace(" from workflow", "", StringComparison.Ordinal));
}

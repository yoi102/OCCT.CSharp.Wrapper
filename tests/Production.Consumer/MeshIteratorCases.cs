using OCCT;

internal static class MeshIteratorCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("owning-mesh-face-iterator-copies-and-guards", Faces);
        yield return ("owning-vertex-and-empty-edge-iterators", VerticesAndEmptyEdges);
        yield return ("shared-triangulation-normal-removal-rejects-uninitialized-adaptor", RemovedNormals);
        yield return ("copied-style-retains-material-document", StyleMaterial);
    }

    private static void Faces()
    {
        using var box = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = box.Shape();
        using var mesh = Handle_BRepMesh_IncrementalMesh.Create(shape, 0.1);
        using var iterator = new RWMesh_FaceIterator(shape);
        box.Dispose(); shape.Dispose(); mesh.Dispose();
        int faces = 0;
        while (iterator.More())
        {
            Require.True(++faces <= 6, "Native box face iteration did not terminate.");
            Require.True(iterator.NbNodes() > 0 && iterator.NbTriangles() > 0, "Meshed face became empty.");
            using var point = iterator.NodeTransformed(iterator.NodeLower());
            using var face = iterator.Face();
            using var triangulation = iterator.Triangulation();
            Require.True(!face.IsNull() && !triangulation.IsNull(), "Current mesh results lost their native owners.");
            Require.Throws<ArgumentOutOfRangeException>(() => { using var p = iterator.node(iterator.NodeLower() - 1); });
            Require.Throws<ArgumentOutOfRangeException>(() => { using var t = iterator.triangle(iterator.ElemUpper() + 1); });
            iterator.Next();
            Require.True(!face.IsNull() && triangulation.NbNodes() > 0, "Returned values depended on the advanced cursor.");
        }
        Require.True(faces == 6, "Box iterator did not visit all six faces.");
        iterator.Next(); // Exhausted Next is explicitly safe in the native mesh family.
        Require.Throws<ArgumentException>(() => iterator.NbTriangles());
        RWMesh_ShapeIterator baseView = iterator;
        iterator.Dispose(); iterator.Dispose();
        Require.Throws<ObjectDisposedException>(() => baseView.More());
    }

    private static void VerticesAndEmptyEdges()
    {
        using var point = new gp_Pnt(3, 4, 5);
        using var builder = new BRepBuilderAPI_MakeVertex(point);
        using var vertex = builder.Vertex();
        using var iterator = new RWMesh_VertexIterator(vertex);
        builder.Dispose(); vertex.Dispose(); point.Dispose();
        Require.True(iterator.More(), "Owning iterator lost its native vertex.");
        using var result = iterator.Point();
        Require.Near(3, result.X()); Require.Near(4, result.Y()); Require.Near(5, result.Z());
        Require.Throws<ArgumentOutOfRangeException>(() => { using var p = iterator.NodeTransformed(-1); });
        iterator.Next(); iterator.Next();
        Require.True(!iterator.More(), "Single vertex iterator remained nonempty.");
        using var empty = new TopoDS_Shape();
        using var edge = new RWMesh_EdgeIterator(empty);
        Require.True(!edge.More(), "Null shape unexpectedly produced mesh edges.");
        edge.Next();
        Require.Throws<ArgumentException>(() => edge.NodeUpper());
    }

    private static void RemovedNormals()
    {
        using var box = new BRepPrimAPI_MakeBox(10, 20, 30);
        using var shape = box.Shape();
        using var mesh = Handle_BRepMesh_IncrementalMesh.Create(shape, 0.1);
        using var first = new RWMesh_FaceIterator(shape);
        using var triangulation = first.Triangulation();
        Require.True(triangulation.HasUVNodes(), "Fixture needs UV nodes for the native normal fallback.");
        triangulation.AddNormals();
        using var fromStoredNormals = new RWMesh_FaceIterator(shape);
        Require.True(fromStoredNormals.HasNormals(), "Fixture did not take the existing-normal constructor branch.");
        triangulation.RemoveNormals();
        Require.Throws<ArgumentException>(() => { using var n = fromStoredNormals.normal(fromStoredNormals.NodeLower()); });
        Require.Throws<ArgumentException>(() => { using var n = fromStoredNormals.NormalTransformed(fromStoredNormals.NodeLower()); });
    }

    private static void StyleMaterial()
    {
        using var format = TCollection_ExtendedString.FromUtf8("BinXCAF");
        using var document = Handle_TDocStd_Document.Create(format);
        using var main = document.Main();
        using var label = main.FindChild(126);
        using var material = Handle_XCAFDoc_VisMaterial.Create();
        using var attribute = material.AsTDF_Attribute();
        label.AddAttribute(attribute);
        using var style = new XCAFPrs_Style();
        style.SetMaterial(material);
        using var point = new gp_Pnt(3, 4, 5);
        using var builder = new BRepBuilderAPI_MakeVertex(point);
        using var vertex = builder.Vertex();
        using var iterator = new RWMesh_VertexIterator(vertex, style);
        point.Dispose(); builder.Dispose(); vertex.Dispose();
        style.Dispose(); attribute.Dispose(); material.Dispose(); label.Dispose(); main.Dispose(); document.Dispose();
        using var returnedStyle = iterator.Style();
        iterator.Dispose();
        using var copy = new XCAFPrs_Style(returnedStyle);
        returnedStyle.Dispose();
        using var retained = copy.Material();
        copy.Dispose();
        using var retainedLabel = retained.Label();
        Require.True(retainedLabel.Tag() == 126, "Material snapshot lost its original document.");
    }
}

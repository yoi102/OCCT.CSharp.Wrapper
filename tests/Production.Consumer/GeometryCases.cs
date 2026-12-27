using OCCT;

internal static class GeometryCases
{
    internal static IEnumerable<(string, Action)> All()
    {
        yield return ("circle-point-derivative-and-shared-curve-lifetime", Circle);
        yield return ("plane-point-partials-and-independent-values", Plane);
    }

    private static void Point(gp_Pnt point, double x, double y, double z)
    {
        Require.Near(x, point.X(), 1e-10);
        Require.Near(y, point.Y(), 1e-10);
        Require.Near(z, point.Z(), 1e-10);
    }

    private static void Vector(gp_Vec vector, double x, double y, double z)
    {
        Require.Near(x, vector.X(), 1e-10);
        Require.Near(y, vector.Y(), 1e-10);
        Require.Near(z, vector.Z(), 1e-10);
    }

    private static void Circle()
    {
        using var center = new gp_Pnt(1, 2, 3);
        using var normal = new gp_Dir(0, 0, 1);
        using var xDirection = new gp_Dir(1, 0, 0);
        using var axes = new gp_Ax2(center, normal, xDirection);
        using var circle = Handle_Geom_Circle.Create(axes, 5);
        using var curve = circle.AsGeom_Curve();
        circle.Dispose(); axes.Dispose(); center.Dispose();
        using var first = curve.Value(0);
        using var quarter = curve.Value(Math.PI / 2);
        Point(first, 6, 2, 3); Point(quarter, 1, 7, 3);
        using var position = new gp_Pnt();
        using var tangent = new gp_Vec();
        curve.D1(Math.PI / 2, position, tangent);
        Point(position, 1, 7, 3); Vector(tangent, -5, 0, 0);
        curve.Dispose();
        Point(quarter, 1, 7, 3);
        Require.Throws<ObjectDisposedException>(() => { using var point = curve.Value(0); });
    }

    private static void Plane()
    {
        using var origin = new gp_Pnt(1, 2, 3);
        using var normal = new gp_Dir(0, 0, 1);
        using var xDirection = new gp_Dir(1, 0, 0);
        using var axes = new gp_Ax3(origin, normal, xDirection);
        using var plane = Handle_Geom_Plane.Create(axes);
        using var surface = plane.AsGeom_Surface();
        plane.Dispose(); axes.Dispose(); origin.Dispose();
        using var position = surface.Value(2, -4);
        Point(position, 3, -2, 3);
        using var evaluated = new gp_Pnt();
        using var du = new gp_Vec();
        using var dv = new gp_Vec();
        surface.D1(2, -4, evaluated, du, dv);
        Point(evaluated, 3, -2, 3); Vector(du, 1, 0, 0); Vector(dv, 0, 1, 0);
        surface.Dispose();
        Point(position, 3, -2, 3); Vector(du, 1, 0, 0);
    }
}

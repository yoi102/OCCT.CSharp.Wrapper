using OCCT;
using var point = new gp_Pnt(1, 2, 3);
using var offset = new gp_Vec(10, 20, 30);
using var moved = point.Translated(offset);
Console.WriteLine($"OCCT point: ({point.X()}, {point.Y()}, {point.Z()}); moved: ({moved.X()}, {moved.Y()}, {moved.Z()})");

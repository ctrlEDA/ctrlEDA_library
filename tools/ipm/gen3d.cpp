// Writes a simple STEP model of a module: a body box and pins as boxes, coloured.
// Input lines:  body cx cy w h z0 z1  |  pin x y wx wy z0 z1  |  mark x y r z  |  rod/wire x y z r length (lying along x)  |  tube x y r z0 z1  (standing; all mm, KiCad top view: y down;
// the model is written with y up, so it needs no turning in the footprint)
// More exact shapes:
//   black                                                 the colours of a moulded case and of tinned leads
//   mould w h z0 zp z1 draft corner others bevel           a moulded body: widest at the parting line zp, one corner (upper left) cut more than the others, the upper edge of its upper side bevelled
//   jlead x y turn wide narrow t r zs zn reach             a lead that turns under the body: it touches the board at x y and looks to turn (degrees, 0 = +x); wide above zn, narrow under it,
//                                                         t thick, r the outer radius of the J, zs the height of the shoulder, reach how far inside the point of contact it starts
//   colour r g b                                          another colour of the body (linear, 0 to 1)
//   solid x y w h z0 z1 corner others                     a block with cut corners (upper left: corner), from which these are taken away:
//   hollow x y w h z0 z1 turn                             a block, turned by degrees
//   well x y r z0 z1                                      a cylinder
//   dimple x y r depth                                    a round hollow in the top of the body
#include <BRepPrimAPI_MakeBox.hxx>
#include <BRepPrimAPI_MakeCylinder.hxx>
#include <BRepPrimAPI_MakePrism.hxx>
#include <TopTools_ListOfShape.hxx>
#include <BRepAlgoAPI_Cut.hxx>
#include <BRepBuilderAPI_MakeEdge.hxx>
#include <BRepBuilderAPI_MakeFace.hxx>
#include <BRepBuilderAPI_MakePolygon.hxx>
#include <BRepBuilderAPI_MakeWire.hxx>
#include <BRepBuilderAPI_Transform.hxx>
#include <BRepOffsetAPI_ThruSections.hxx>
#include <GC_MakeArcOfCircle.hxx>
#include <gp_Trsf.hxx>
#include <STEPCAFControl_Writer.hxx>
#include <TDocStd_Document.hxx>
#include <XCAFDoc_DocumentTool.hxx>
#include <XCAFDoc_ShapeTool.hxx>
#include <XCAFDoc_ColorTool.hxx>
#include <TDataStd_Name.hxx>
#include <TopoDS_Compound.hxx>
#include <BRep_Builder.hxx>
#include <Quantity_Color.hxx>
#include <gp_Ax2.hxx>
#include <fstream>
#include <sstream>
#include <string>
#include <cmath>
// One half of a moulded body: two outlines with cut corners, one above the other.
static TopoDS_Wire outline(double w, double h, double z, double big, double small) {
    const double x = w / 2, y = h / 2;
    BRepBuilderAPI_MakePolygon p;
    p.Add(gp_Pnt(-x + big, y, z)); p.Add(gp_Pnt(x - small, y, z)); p.Add(gp_Pnt(x, y - small, z)); p.Add(gp_Pnt(x, -y + small, z));
    p.Add(gp_Pnt(x - small, -y, z)); p.Add(gp_Pnt(-x + small, -y, z)); p.Add(gp_Pnt(-x, -y + small, z)); p.Add(gp_Pnt(-x, y - big, z));
    p.Close();
    return p.Wire();
}
static TopoDS_Shape between(const TopoDS_Wire& a, const TopoDS_Wire& b) {
    BRepOffsetAPI_ThruSections s(true, true);
    s.AddWire(a); s.AddWire(b); s.Build();
    return s.Shape();
}
static TopoDS_Edge line(const gp_Pnt& a, const gp_Pnt& b) { return BRepBuilderAPI_MakeEdge(a, b).Edge(); }
static TopoDS_Edge arc(const gp_Pnt& a, const gp_Pnt& middle, const gp_Pnt& b) { return BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(a, middle, b).Value()).Edge(); }
int main(int argc, char** argv) {
    std::ifstream in(argv[1]);
    BRep_Builder b;
    TopoDS_Compound body, pins, marks;
    b.MakeCompound(body); b.MakeCompound(pins); b.MakeCompound(marks);
    std::string text;
    bool black = false;
    TopoDS_Shape lower, upper;      // the two halves of a moulded body
    double roof = 0, red = -1, green = 0, blue = 0;
    TopTools_ListOfShape blocks, taken;
    while (std::getline(in, text)) {
        std::istringstream s(text);
        std::string kind; s >> kind;
        if (kind == "body" || kind == "pin") {
            double x, y, w, h, z0, z1; s >> x >> y >> w >> h >> z0 >> z1;
            y = -y;
            TopoDS_Shape box = BRepPrimAPI_MakeBox(gp_Pnt(x - w / 2, y - h / 2, z0), gp_Pnt(x + w / 2, y + h / 2, z1)).Shape();
            b.Add(kind == "body" ? body : pins, box);
        } else if (kind == "rod" || kind == "wire") {
            // A round body or a round lead, lying: its middle, its radius, its length along x.
            double x, y, z, r, length; s >> x >> y >> z >> r >> length; y = -y;
            b.Add(kind == "rod" ? body : pins, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x - length / 2, y, z), gp_Dir(1, 0, 0)), r, length).Shape());
        } else if (kind == "tube") {
            // A round body, standing.
            double x, y, r, z0, z1; s >> x >> y >> r >> z0 >> z1; y = -y;
            b.Add(body, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z0), gp_Dir(0, 0, 1)), r, z1 - z0).Shape());
        } else if (kind == "black") {
            black = true;
        } else if (kind == "colour") {
            s >> red >> green >> blue;
        } else if (kind == "solid") {
            double x, y, w, h, z0, z1, big, small; s >> x >> y >> w >> h >> z0 >> z1 >> big >> small; y = -y;
            gp_Trsf place; place.SetTranslation(gp_Vec(x, y, 0));
            blocks.Append(BRepBuilderAPI_Transform(BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(outline(w, h, z0, big, small)).Face(), gp_Vec(0, 0, z1 - z0)).Shape(), place).Shape());
        } else if (kind == "hollow") {
            double x, y, w, h, z0, z1, turn = 0; s >> x >> y >> w >> h >> z0 >> z1 >> turn; y = -y;
            gp_Trsf out, place; out.SetRotation(gp::OZ(), turn * M_PI / 180); place.SetTranslation(gp_Vec(x, y, 0));
            taken.Append(BRepBuilderAPI_Transform(BRepPrimAPI_MakeBox(gp_Pnt(-w / 2, -h / 2, z0), gp_Pnt(w / 2, h / 2, z1)).Shape(), place * out).Shape());
        } else if (kind == "well") {
            double x, y, r, z0, z1; s >> x >> y >> r >> z0 >> z1; y = -y;
            taken.Append(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z0), gp_Dir(0, 0, 1)), r, z1 - z0).Shape());
        } else if (kind == "mould") {
            double w, h, z0, zp, z1, draft, big, small, bevel; s >> w >> h >> z0 >> zp >> z1 >> draft >> big >> small >> bevel;
            const double k = 2 * std::tan(draft * M_PI / 180), a = k * (zp - z0), c = k * (z1 - zp);
            lower = between(outline(w - a, h - a, z0, big, small), outline(w, h, zp, big, small));
            upper = between(outline(w, h, zp, big, small), outline(w - c, h - c, z1, big, small));
            if (bevel > 0) {
                const double y = (h - c) / 2;
                BRepBuilderAPI_MakePolygon p(gp_Pnt(-w, y - bevel, z1), gp_Pnt(-w, y + bevel, z1 - 2 * bevel), gp_Pnt(-w, y + bevel, z1 + 1), gp_Pnt(-w, y - bevel, z1 + 1), true);
                upper = BRepAlgoAPI_Cut(upper, BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(p.Wire()).Face(), gp_Vec(2 * w, 0, 0)).Shape()).Shape();
            }
            roof = z1;
        } else if (kind == "dimple") {
            double x, y, r, depth; s >> x >> y >> r >> depth; y = -y;
            upper = BRepAlgoAPI_Cut(upper, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, roof - depth), gp_Dir(0, 0, 1)), r, depth + 1).Shape()).Shape();
        } else if (kind == "jlead") {
            double x, y, turn, wide, narrow, t, r, zs, zn, reach; s >> x >> y >> turn >> wide >> narrow >> t >> r >> zs >> zn >> reach; y = -y;
            // Drawn in the plane u z: u looks out of the case, 0 is the point that touches the board. reach: how far inside the body it starts.
            const double ri = r - t, bo = 2 * t, bi = t, half = std::sqrt(0.5);
            const auto P = [](double u, double z) { return gp_Pnt(u, 0, z); };
            const auto solid = [&](std::initializer_list<TopoDS_Edge> edges, double width) {
                BRepBuilderAPI_MakeWire w;
                for (const auto& e : edges) w.Add(e);
                gp_Trsf across, out, place;
                across.SetTranslation(gp_Vec(0, -width / 2, 0));
                out.SetRotation(gp::OZ(), turn * M_PI / 180);
                place.SetTranslation(gp_Vec(x, y, 0));
                return BRepBuilderAPI_Transform(BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(w.Wire()).Face(), gp_Vec(0, width, 0)).Shape(), place * out * across).Shape();
            };
            b.Add(pins, solid({arc(P(-r * half, r - r * half), P(r * std::sin(0.4), r - r * std::cos(0.4)), P(r, r)), line(P(r, r), P(r, zn)), line(P(r, zn), P(ri, zn)), line(P(ri, zn), P(ri, r)),
                               arc(P(ri, r), P(ri * std::sin(0.4), r - ri * std::cos(0.4)), P(-ri * half, r - ri * half)), line(P(-ri * half, r - ri * half), P(-r * half, r - r * half))}, narrow));
            b.Add(pins, solid({line(P(r, zn), P(r, zs - bo)), arc(P(r, zs - bo), P(r - bo + bo * half, zs - bo + bo * half), P(r - bo, zs)), line(P(r - bo, zs), P(-reach, zs)), line(P(-reach, zs), P(-reach, zs - t)),
                               line(P(-reach, zs - t), P(r - bo, zs - t)), arc(P(r - bo, zs - t), P(r - bo + bi * half, zs - bo + bi * half), P(ri, zs - bo)), line(P(ri, zs - bo), P(ri, zn)), line(P(ri, zn), P(r, zn))}, wide));
        } else if (kind == "prism") {
            // prism x|y from to a z a z ...: a flat shape in the plane across x (or y), drawn out along that axis; a is y (or x). It is a lead.
            std::string axis; double from, to, a, z; s >> axis >> from >> to;
            const bool x = axis == "x";
            if (!x) { std::swap(from, to); from = -from; to = -to; }
            BRepBuilderAPI_MakePolygon p;
            while (s >> a >> z) p.Add(x ? gp_Pnt(from, -a, z) : gp_Pnt(a, from, z));
            p.Close();
            b.Add(pins, BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(p.Wire()).Face(), x ? gp_Vec(to - from, 0, 0) : gp_Vec(0, to - from, 0)).Shape());
        } else if (kind == "mark") {
            double x, y, r, z; s >> x >> y >> r >> z; y = -y;
            b.Add(marks, BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 0, 1)), r, 0.05).Shape());
        }
    }
    if (!blocks.IsEmpty()) {
        BRepAlgoAPI_Cut cut;
        cut.SetArguments(blocks); cut.SetTools(taken); cut.SetRunParallel(true);
        if (!taken.IsEmpty()) cut.Build();
        if (!taken.IsEmpty() && cut.IsDone()) b.Add(body, cut.Shape());
        else for (const auto& block : blocks) b.Add(body, block);
    }
    if (!lower.IsNull()) { b.Add(body, lower); b.Add(body, upper); }
    Handle(TDocStd_Document) doc = new TDocStd_Document("XmlXCAF");
    Handle(XCAFDoc_ShapeTool) shapes = XCAFDoc_DocumentTool::ShapeTool(doc->Main());
    Handle(XCAFDoc_ColorTool) colours = XCAFDoc_DocumentTool::ColorTool(doc->Main());
    TopoDS_Compound all; b.MakeCompound(all);
    TDF_Label top = shapes->NewShape();
    TDataStd_Name::Set(top, TCollection_ExtendedString(argc > 3 ? argv[3] : "module"));
    const auto part = [&](const TopoDS_Compound& c, const char* name, double r, double g, double bl) {
        TDF_Label l = shapes->AddShape(c, false);
        TDataStd_Name::Set(l, TCollection_ExtendedString(name));
        colours->SetColor(l, Quantity_Color(r, g, bl, Quantity_TOC_RGB), XCAFDoc_ColorSurf);
        shapes->AddComponent(top, l, TopLoc_Location());
    };
    const double dark = black ? 0.018 : 0.12;
    if (red >= 0) part(body, "body", red, green, blue);
    else part(body, "body", dark, dark, black ? dark : 0.13);
    part(pins, "pins", 0.80, 0.80, 0.78);
    part(marks, "marks", 0.95, 0.95, 0.95);
    shapes->UpdateAssemblies();
    STEPCAFControl_Writer w;
    w.SetColorMode(true); w.SetNameMode(true);
    w.Transfer(doc, STEPControl_AsIs);
    return w.Write(argv[2]) == IFSelect_RetDone ? 0 : 1;
}

"""ORFIS 60 decorative inserts. Both relief layers share one B-frame projection."""

import json

from common import *
import numpy as np
from shapely.geometry import Polygon
from lower_glyphs import lower_letters


# The bundled contours use pixel-centre coordinates on the reference grid.
# Mirror both axes and convert to B-frame millimetres.
def read_contours():
    raw = json.loads((ROOT / "src/signature_curves.json").read_text())
    origin = np.array([1757.75 - 1260, 3849.25 - 1.87135 * BOTTOM_SCALE - 3575])
    return {
        label: (origin - np.asarray(pts)) / BOTTOM_SCALE for label, pts in raw.items()
    }


paths = read_contours()
sig = Polygon(paths["outside"], [paths["island"]])
ink = Polygon(paths["gloss"], [paths["loop"], paths["crescent"]])
dot = Polygon(paths["dot"])
assert sig.is_valid and ink.is_valid and dot.is_valid
assert sig.contains(ink) and sig.contains(dot) and ink.disjoint(dot)


def sectioned(edge):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

    geom = edge._geomAdaptor().Curve().Curve()
    ts = np.linspace(
        geom.FirstParameter(),
        geom.LastParameter(),
        max(5, math.ceil(edge.Length() / 6.0) + 1),
    )
    seg = []
    for a, b in zip(ts, ts[1:]):
        portion = geom.Copy()
        portion.Segment(float(a), float(b))
        seg.append(cq.Edge(BRepBuilderAPI_MakeEdge(portion).Edge()))
    return cq.Wire.assembleEdges(seg)


def poly_to_solid(p, z0, z1, step=0.36):
    def ring(curve):
        n = max(24, math.ceil(curve.length / step))
        raw = [
            curve.interpolate(float(t), normalized=True)
            for t in np.linspace(0.0, 1.0, n, endpoint=False)
        ]
        pts = []
        for k in raw:
            if not pts or math.hypot(k.x - pts[-1].x, k.y - pts[-1].y) > 0.12:
                pts.append(k)
        while (
            len(pts) > 3
            and math.hypot(pts[0].x - pts[-1].x, pts[0].y - pts[-1].y) < 0.12
        ):
            pts.pop()
        return sectioned(
            cq.Edge.makeSpline([V(k.x, k.y, z0) for k in pts], periodic=True)
        )

    return cq.Solid.extrudeLinear(
        ring(p.exterior),
        [ring(v) for v in p.interiors if Polygon(v).area > 0.25],
        V(0, 0, z1 - z0),
    )


def signature(g, z0, z1):
    return poly_to_solid(sig.buffer(g), z0, z1)


def signature_core():
    # One continuous variable-width stroke, two enclosed reveals in the
    # capital O, and a detached tilted dot. Only the stone island goes through.
    return [poly_to_solid(q, -0.42, -0.14, step=0.29) for q in (ink, dot)]


def top_glyph(ch, cx, cy, z0, z1):
    w, h = BADGE_W, BADGE_H
    u, v = w / 60, h / 64
    sx = 1

    def hole(l, t, r, b, rad):
        return box(
            (r - l) * u,
            (b - t) * v,
            z0 - 0.1,
            z1 + 0.1,
            cx + sx * ((l + r) / 2 - 30) * u,
            cy + (32 - (t + b) / 2) * v,
            min(rad * min(u, v), (r - l) * u * 0.498, (b - t) * v * 0.498),
        )

    outer = box(w, h, z0, z1, cx, cy, 7 * min(u, v))
    # These counters are intentionally off-centre on the original badges.
    shapes = {
        "O": [(34, 15, 43, 49, 4.5)],
        "R": [(34, 15, 53, 24, 4.5), (34, 39, 43, 69, 4.5), (53, 39, 66, 47, 4)],
        "F": [(37, 15, 66, 24, 4.5), (37, 41, 66, 70, 2)],
        "I": [(-6, 19, 19, 45, 2.3), (52, 19, 66, 45, 2.3)],
        "S": [(20, 15, 66, 24, 4.5), (-6, 40, 34, 49, 4.5)],
    }
    return cut(outer, *[hole(*v) for v in shapes[ch]])


def artwork():
    letters = [
        top_glyph(ch, BADGE_X + (i - 2) * BADGE_PITCH, BADGE_Y, -0.26, 0.45)
        for i, ch in enumerate("ORFIS")
    ]
    top = badge_base(-1.08, -0.24).fuse(*letters).clean()
    out("11_TopMark", top)
    bottom = lower_letters()
    label = long_plate(0.0, BACK_T).fuse(*bottom).clean()
    out("08_LowerMark", pilots(label, "08_LowerMark"))


def bands():
    # Fit from the unobstructed portions of the front PVD strip.
    return [
        box(BAND_WIDTH / math.sqrt(2), 84.0, -0.15, BAND_DEPTH)
        .rotate((0, 0, 0), (0, 0, 1), 45)
        .translate((BAND_PHASE + k * BAND_PITCH, 0, 0))
        for k in range(-23, 6)
    ]


def make():
    def picked(body, x, y):
        candidates = [part for part in body.Solids() if part.isInside(V(x, y, 1.4))]
        assert len(candidates) == 1, (x, y, len(candidates))
        return candidates[0]

    q = signature(0.12, -1.0, 4.0)
    o = picked(cut(box(48, 42, 0.0, BACK_T, 34, 4.0), q), 32.5, 3.95)
    out("04b_Stone_O", pilots(o, "04b_Stone_O"))

    a = picked(cut(stone(0.0, BACK_T), q), -95, 13)
    a = cut(a, strip(-1, -1.0, 4.0, 0.45))

    mask = picked(cut(stone(-1.0, 4.0, 0.095), signature(0.025, -2.0, 5.0)), -95, 13)
    b = picked(cut(shiny(0.0, BACK_T), mask, q, long_plate(-2.0, 4.0, 0.105)), 82, -16)
    b = cut(b, strip(1, -1.0, 4.0, 0.45), strip(-1, -1.0, 4.0, 0.45))

    word = signature(0.0, -0.18, BACK_T)
    word = word.fuse(*signature_core()).clean()
    out("09_Signature", pilots(word, "09_Signature"))
    out("04_Stone", pilots(a, "04_Stone"))

    b = cut(b, *bands())
    out("05_PVD", pilots(b, "05_PVD"))

    for s, n in [(-1, "06_Rail_L"), (1, "07_Rail_R")]:
        out(n, pilots(strip(s, -0.12, BACK_T), n))


if __name__ == "__main__":
    make()
    artwork()

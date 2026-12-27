"""ORFIS 60 lower badge. Analytic contours on the bottom-view grid.

The 3520 px overview supplies the layout and the two different A counters.
The oblique detail resolves the round-ended E cuts and the narrow X neck.
Cross-hatched reflections on the raised surfaces are omitted.
"""

import math
from common import BOTTOM_SCALE, LABEL_Y, V, cq, cut

# Cell edges in the 3520 px image. Artwork coordinates are fractions of a
# pixel within each cell, left to right / top to bottom, prior to projection.
_CELLS = (
    1177.5,
    1271.5,
    1366.5,
    1461.5,
    1615.5,
    1709.5,
    1804.5,
    1898.5,
    1992.5,
    2086.5,
    2181.5,
    2275.5,
)

# Outer envelopes, with corner radii in visual order TL, TR, BR, BL.
# D has a nearly square left stem and a more rounded bowl than O.
_SHELLS = {
    "A": (0, 0.25, 60.7, 64, (7.5, 6, 6, 8)),
    "P": (0.9, 0.6, 60.5, 63.9, (7, 6, 4, 6)),
    "E": (0.55, 1, 60.15, 63.85, (6, 6, 6.5, 6)),
    "X": (0.8, 2.4, 59.55, 63.6, (5, 5, 6, 6)),
    "R": (1.25, 1.45, 60.05, 63.8, (6, 6, 6.5, 6)),
    "D": (1.1, 1.45, 59.8, 63.7, (1.2, 7.5, 9, 1.2)),
    "a": (1.05, 1.65, 59.8, 63.6, (6.5, 6, 6, 6.5)),
    "T": (2, 1.6, 60, 63.5, (4.3, 4.3, 4, 4)),
    "O": (1.2, 1.5, 60.1, 63.8, (6, 6, 6.5, 6.5)),
}
# 'a' denotes the solid-crown variant of the second A. An omitted radius
# gives an exact semicircular slot end, without a tiny flat between arcs.
_CUTS = {
    "A": [(28, 15.8, 52.1, 24.65), (36.1, 31.35, 44.8, 70)],
    "P": [(36.2, 15.9, 58.05, 24.85), (36, 40.05, 67, 70, 3.1)],
    "E": [(35.9, 15.75, 68, 25.05), (35.65, 39.75, 68, 48.85)],
    "X": [
        (34.7, -6, 44.2, 25.8),
        (34.7, 39.7, 44.2, 70),
        (-6, 26.55, 34.15, 36.85),
        (42.75, 26.55, 68, 36.85),
    ],
    "R": [
        (35.35, 15.55, 58.05, 24.95),
        (35.25, 40.25, 44.95, 70),
        (54, 40.0, 68, 48.5),
    ],
    "D": [(34.9, 11.55, 44.2, 52.95)],
    "a": [(35.05, 30.85, 44.4, 70)],
    "T": [(-6, 14.9, 24, 70, 3.5), (51, 14.9, 68, 70, 3.5)],
    "O": [(35.1, 11.4, 44.7, 52.65)],
}


def _round_block(u, z0, z1, left, top, right, bottom, radii=None):
    """Build a rounded rectangle or a capsule from exact lines and arcs."""
    if radii is None:
        radii = min(right - left, bottom - top) / 2
    if isinstance(radii, (int, float)):
        radii = (radii,) * 4
    tl, tr, br, bl = radii

    def point(x, y):
        # Bottom view is mirrored in X. B +Y points towards the USB side.
        return V(
            (1757.75 - u - x) / BOTTOM_SCALE,
            LABEL_Y + 0.10 + (32.5 - y) / BOTTOM_SCALE,
            z0,
        )

    edges = []
    start = prev = point(left + tl, top)
    for x, y, r, angle in (
        (right - tr, top + tr, tr, -90),
        (right - br, bottom - br, br, 0),
        (left + bl, bottom - bl, bl, 90),
        (left + tl, top + tl, tl, 180),
    ):

        def at(a):
            t = math.radians(a)
            return point(x + r * math.cos(t), y + r * math.sin(t))

        p, m, q = at(angle), at(angle + 45), at(angle + 90)
        if (p - prev).Length > 1e-8:
            edges.append(cq.Edge.makeLine(prev, p))
        edges.append(cq.Edge.makeThreePointArc(p, m, q))
        prev = q
    assert (prev - start).Length < 1e-8
    return cq.Solid.extrudeLinear(
        cq.Wire.assembleEdges(edges), [], V(0, 0, z1 - z0)
    ).clean()


def lower_letters():
    """Return twelve raised solids, ready to join the unmodified B-frame plate."""
    letters = []
    for ch, u in zip("APEXPREDaTOR", _CELLS, strict=True):
        body = _round_block(u, -0.34, 0.06, *_SHELLS[ch])
        tools = [_round_block(u, -0.45, 0.16, *spec) for spec in _CUTS[ch]]
        letter = cut(body, *tools)
        assert letter.isValid() and len(letter.Solids()) == 1, ch
        letters.append(letter.Solids()[0])
    return letters

"""Upper shells for WK, WKL and HHKB layouts."""

from common import *


def outer():
    """Reconstruct the two waist boundaries and the changing draft of the sidewalls.

    The width, depth and height use the project datums. The 1.53 mm separation
    along T Z corresponds to about 1.51 mm normal to the lines in side view.
    The Bezier variation in X and blend radii are estimates from photographs.
    """
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet

    p, x0, x1 = D / 2, 146.07, W / 2
    strip, end = 1.53, 0.08

    def profile(y, u):
        # The small end lands are trimmed by the diagonal 45-degree chamfers.
        z = -end - (S - strip - 2 * end) * (1 - u)
        upper, lower = (x1, x0 + 0.06) if u == 0 else (x0 + 0.06, x1)
        right = [(x0, 0.0), (upper, z), (lower, z - strip), (x0, -S)]
        return [V(x, y, h) for x, h in right + [(-x, h) for x, h in right[::-1]]]

    front = profile(-p, 0.0)
    rear = profile(p, 1.0)
    faces = []
    for pts in (front, rear):
        faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True)))

    def rail(i):
        if i in (0, 3, 4, 7):
            return cq.Edge.makeLine(front[i], rear[i])
        # Collinear YZ control points keep both boundaries straight in side view.
        # The X control polygon stays within W. Its opposed end offsets turn the
        # ribbon into the front-bottom and rear-top chamfers without a centre kink.
        poles = []
        for j in range(9):
            u = j / 8
            v = front[i] * (1 - u) + rear[i] * u
            x = (
                front[i].x
                if j == 0
                else (rear[i].x if j == 8 else math.copysign(x1, v.x))
            )
            poles.append(V(x, v.y, v.z))
        return cq.Edge.makeBezier(poles)

    edges = [rail(i) for i in range(8)]
    for i in range(8):
        j = (i + 1) % 8
        if i in (3, 7):
            pts = [front[i], front[j], rear[j], rear[i]]
            faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True)))
        else:
            faces.append(cq.Face.makeRuledSurface(edges[i], edges[j]))
    a = cq.Solid.makeSolid(cq.Shell.makeShell(faces))
    if a.Volume() < 0:
        a = a.reverse()
    ch = 1.55
    mask = yz([(-p, 0), (p - ch, 0), (p, -ch), (p, -S), (-p + ch, -S), (-p, -S + ch)])
    a = a.intersect(mask).clean()

    # Apply all radii together before any tangential chains have been created.
    # This prevents the vertical radius from propagating down the long side.
    builder = BRepFilletAPI_MakeFillet(a.wrapped)
    specs = [
        (3.80, 1, lambda v, n: v.y < -p + 0.01 and abs(v.z) < 0.01 and n > 200),
        (1.00, 1, lambda v, n: v.y > p - 0.01 and abs(v.z + S) < 0.01 and n > 200),
        (1.35, 4, lambda v, n: abs(v.y) > p - 0.01 and abs(v.x) > 145 and 9 < n < 20),
        (0.50, 2, lambda v, n: abs(v.x) > 145 and abs(v.z) < 0.001 and n > 80),
        (0.50, 2, lambda v, n: abs(v.x) > 145 and abs(v.z + S) < 0.001 and n > 80),
    ]
    for radius, count, match in specs:
        selected = [e for e in a.Edges() if match(e.Center(), e.Length())]
        assert len(selected) == count, (radius, len(selected), count)
        for e in selected:
            builder.Add(radius, e.wrapped)
    a = cq.Shape.cast(builder.Shape()).clean()
    assert a.isValid() and len(a.Solids()) == 1
    assert abs(a.BoundingBox().xlen - W) < 0.001

    # Turn each side ribbon into the corresponding diagonal chamfer. A flat
    # trim alone leaves a sharp mitre at the two surfaces' intersection.
    # At each Z, solve X on the actual ruled ribbon at distance t from front.
    def ribbon_x(t, z):
        u = t / D
        delta = x1 - x0 - 0.06
        high = x1 - delta * u**8
        low = x1 - delta * (1 - u) ** 8
        z_high = -S + strip + end + (S - strip - 2 * end) * u
        return high + (low - high) * (z_high - z) / strip

    def blending_section(z):
        # Roll a quarter arc in the two local distances, with a short
        # outward continuation beyond the parent ribbon. The tiny clearance
        # keeps the Boolean from creating coincident sheets.
        span, eps = 1.40, 0.0001
        t0 = -S + ch - z
        pts = []
        for j in range(41):
            angle = math.pi * 0.5 * j / 24
            t = t0 + span * (1 - math.cos(angle)) - eps
            x = (
                ribbon_x(t, z)
                - span * (1 - math.sin(angle)) * (1 if j <= 24 else -1)
                + eps
            )
            pts.append(V(x, -p + t, z))
        path = [
            pts[-1],
            V(155, pts[-1].y, z),
            V(155, -65, z),
            V(pts[0].x, -65, z),
            pts[0],
        ]
        return cq.Wire.assembleEdges(
            [cq.Edge.makeSpline(pts)]
            + [cq.Edge.makeLine(v, w) for v, w in zip(path, path[1:])]
        )

    q = cq.Solid.makeLoft(
        [blending_section(-19.0 + 0.9 * i) for i in range(6)], ruled=False
    )
    assert q.isValid()
    left = q.mirror("YZ")

    def opposed(piece):
        return piece.rotate((0, 0, -S / 2), (1, 0, -S / 2), 180)

    a = cut(a, q, left, opposed(q), opposed(left))
    # Retain a flat 45 degree land between two eased shoulders in side view.
    shoulders = [
        e
        for e in mask.Edges()
        if e.Length() > 300 and e.Center().y * (e.Center().z + S / 2) > 0
    ]
    assert len(shoulders) == 4
    a = a.intersect(mask.fillet(0.50, shoulders)).clean()
    assert a.isValid() and len(a.Solids()) == 1
    assert abs(a.BoundingBox().xlen - W) < 0.001
    return a


def opening_pts(k):
    hx = 287.05 / 2.0
    y_rear = YO + 96.45 / 2.0
    y_front = YO - 96.45 / 2.0
    if k == "WK":
        return [(-hx, y_front), (hx, y_front), (hx, y_rear), (-hx, y_rear)]
    if k == "HHKB":
        xb = 114.85
        yb = -28.35
        return [
            (-hx, yb),
            (-xb, yb),
            (-xb, y_front),
            (xb, y_front),
            (xb, yb),
            (hx, yb),
            (hx, y_rear),
            (-hx, y_rear),
        ]
    x1 = 113.90
    x2 = 95.65
    yb = -28.35
    return [
        (-hx, y_front),
        (-x1, y_front),
        (-x1, yb),
        (-x2, yb),
        (-x2, y_front),
        (x2, y_front),
        (x2, yb),
        (x1, yb),
        (x1, y_front),
        (hx, y_front),
        (hx, y_rear),
        (-hx, y_rear),
    ]


def opening(k):
    # Generate both sections from the same tangent-continuous perimeter. The
    # offset automatically shrinks concave blocker radii, unlike a square loft.
    r = 1.25 if k == "WK" else 1.05
    main = prism(opening_pts(k), -4.20, -0.60, r)
    lower = max(main.Faces(), key=lambda f: f.Center().z).outerWire()
    (upper,) = lower.offset2D(0.62)
    tool = cq.Solid.makeLoft([lower, upper.translate((0, 0, 0.62))], ruled=True)
    return main.fuse(tool).clean()


def frames():
    a = outer()
    print(
        "max",
        round(a.BoundingBox().xlen, 3),
        round(a.BoundingBox().ylen, 3),
        flush=True,
    )
    a = cut(a, box(289.66, 110.70, -22.0, -7.60, r=1.42))
    a = cut(a, box(287.45, 97.10, -8.0, -4.15, 0, YO, 1.10))
    slots = [
        box(38.0, 6.7, -8.0, -3.8, x, ey(s) - s * 0.55, 1.55)
        for s in ears
        for x in ears[s]
    ]
    slots += [
        box(7.5, 6.35, -8.0, -3.8, x, y - math.copysign(0.55, y), 1.08)
        for x, y in stops
    ]
    a = cut(a, *slots)
    a = cut(a, *[shoulder(s, x, 0.13) for s in locks for x in locks[s]])
    # 12 periodic lines at the rear edge of the key opening. They run from
    # the edge of the badge recess across the inner chamfer to the aperture.
    grooves = [
        box(0.46, 3.90, -0.58, 0.30, 0, 0, 0.18)
        .rotate((0, 0, 0), (0, 0, 1), -30.0)
        .translate(
            (SLOT_X0 + i * SLOT_PITCH + (50.10 - 49.475) / math.sqrt(3), 50.10, 0)
        )
        for i in range(SLOT_COUNT)
    ]
    a = cut(a, *grooves)
    a = cut(a, badge_base(-1.10, 1.0, 0.10))
    a = cut(a, *[tilted(x, s, 1.80, -11.0, 11.0) for s in locks for x in locks[s]])
    a = cut(a, *[tilted(x, s, 0.94, -0.05, 5.10) for s in locks for x in locks[s]])
    for k in ["WK", "WKL", "HHKB"]:
        b = cut(a, opening(k))
        out("01_Top_" + k, b)


if __name__ == "__main__":
    frames()

"""ORFIS 60 enclosure geometry and reference planes (millimetres).
T: centre of switch plane, +x right, +y to USB, top z=0.
B: bottom flat plane (excluding feet) z=0, +y to USB, +x right (screen-left in bottom view).
"""

import math
import pathlib

import cadquery as cq
from cadquery import Vector as V

ROOT = pathlib.Path(__file__).resolve().parent.parent
A = 7.0
sn = math.sin(math.radians(A))
cs = math.cos(math.radians(A))

W, D = 295.57, 114.19
H = 18.44 + D / 2 * sn
S = 18.12
YO = 0.65

# Assumed elevations for the flat-floor lower case
CAVITY_Z = -16.65  # Main lower-case interior floor & brass top surface
BRASS_T = 1.60  # Brass thickness is a modelling assumption
BRASS_BOT = CAVITY_Z - BRASS_T  # -18.25
BACK_T = 2.50  # Backplate inset thickness (B z=0..2.50)
BACK_LAND = 4.30  # Lower-case internal screw seat (B z=4.30 -> 1.80 mm land)
USB_BOARD_Z = -26.25  # 4-hole daughterboard bottom face (T frame)
USB_PORT_Z = -23.65  # USB-C port centre height (T frame)


def bt(s):
    return s.rotate((0, 0, 0), (1, 0, 0), -A).translate((0, 0, -H / cs))


def tb(s):
    return s.translate((0, 0, H / cs)).rotate((0, 0, 0), (1, 0, 0), A)


def box(w, d, z1, z2, x=0, y=0, r=0):
    q = cq.Workplane("XY", origin=(x, y, z1)).box(
        w, d, z2 - z1, centered=(True, True, False)
    )
    if r:
        q = q.edges("|Z").fillet(r)
    return q.val()


def prism(points, z1, z2, r=0):
    q = cq.Workplane("XY", origin=(0, 0, z1)).polyline(points).close().extrude(z2 - z1)
    if r:
        q = q.edges("|Z").fillet(r)
    return q.val()


def yz(points):
    return (
        cq.Workplane("YZ", origin=(-180, 0, 0))
        .polyline(points)
        .close()
        .extrude(360)
        .val()
    )


def xz(points):
    return (
        cq.Workplane("XZ", origin=(0, 90, 0))
        .polyline(points)
        .close()
        .extrude(180)
        .val()
    )


def cyl(x, y, z, r, h):
    return cq.Solid.makeCylinder(r, h, V(x, y, z))


def seat(x, y, z, r, h):
    return cq.Solid.makeCylinder(r, h, V(x, y, z), V(0, 0, -1))


def cut(s, *tools):
    if not tools:
        return s
    return s.cut(*tools).clean()


def step_header(path):
    """Use stable, generic interchange metadata while preserving the STEP schema."""
    data = path.read_bytes()
    start = data.index(b"FILE_NAME(")
    end = data.index(b"FILE_SCHEMA(", start)
    header = (
        f"FILE_NAME('{path.name}','2000-01-01T00:00:00',(''),(''),"
        "'Open CASCADE','STEP','');\n"
    ).encode("ascii")
    path.write_bytes(data[:start] + header + data[end:])


def out(name, s, folder="parts", multi=False):
    assert s.isValid() and (multi or len(s.Solids()) == 1), (
        name,
        s.isValid(),
        len(s.Solids()),
    )
    print(name, len(s.Solids()), round(s.Volume()), flush=True)
    target = ROOT / folder / (name + ".step")
    target.parent.mkdir(parents=True, exist_ok=True)
    s.exportStep(str(target))
    step_header(target)


def load(name):
    return cq.importers.importStep(str(ROOT / "parts" / (name + ".step"))).val()


# Angled top-to-bottom lock screws (8x), Gasket ears (8x: 4 front + 4 rear), Limiters (4x corners)
locks = {1: [-66.7, -9.52, 9.52, 66.7], -1: [-94.9, -26.6, 26.6, 94.9]}
ears = {1: [-97.5, -32.5, 32.5, 97.5], -1: [-117.0, -65.0, 65.0, 117.0]}


def ey(s):
    return s * 51.05 + YO


def ly(s):
    return s * 49.9 + YO


def bolt(s):
    return V(0, s * math.sin(math.radians(35)), -math.cos(math.radians(35)))


def tilted(x, s, r, start, length):
    v = bolt(s)
    return cq.Solid.makeCylinder(r, length, V(x, ly(s), -5.72) + v * start, v)


stops = [(s * x, ey(d)) for s in [-1, 1] for d, x in [(1, 134.25), (-1, 139.3)]]

# Internal brass weight (eight M2 counterbores)
brass_pts = [(x, y) for x in [-131.3, -43.8, 43.8, 131.3] for y in [1.65, 44.1]]


def brass(gap=0):
    w = 135.1 + gap
    return prism(
        [
            (-w, -2.1 - gap),
            (w, -2.1 - gap),
            (w, 48.0 + gap),
            (-116.7 - gap, 48.0 + gap),
            (-116.7 - gap, 37.8 + gap),
            (-128.2 + gap, 37.8 + gap),
            (-128.2 + gap, 48.0 + gap),
            (-w, 48.0 + gap),
        ],
        BRASS_BOT,
        CAVITY_Z + (0.20 if gap else 0.0),
        1.55,
    )


# 4-hole USB daughterboard mounting holes (T coordinates: 14.0 x 9.2 mm bolt pattern)
usb_pts = [(sx * 7.0, 39.60 + sy * 4.60) for sx in (-1, 1) for sy in (-1, 1)]

# B coordinates. The source is a render with mild projection distortion.
BOTTOM_SCALE = 2800.5 / W
LABEL_Y = -26.75
BAND_PITCH, BAND_PHASE, BAND_WIDTH, BAND_DEPTH = 10.16, 85.15, 2.10, 0.08


def long_plate(z0, z1, dx=0):
    return box(130.30 + 2 * dx, 10.2 + 2 * dx, z0, z1, 0.0, LABEL_Y, 1.55 + dx)


def pad(x, y, s, sy, gap, z1, z2):
    # L-shaped feet estimated from the bottom view.
    # 17.6 x 11.5 mm, horizontal arm 4.40 mm, vertical arm 2.75 mm
    path = [
        (-gap, -gap),
        (17.6 + gap, -gap),
        (17.6 + gap, 4.40 + gap),
        (2.75 + gap, 4.40 + gap),
        (2.75 + gap, 11.5 + gap),
        (-gap, 11.5 + gap),
    ]
    return prism([(x + s * xx, y + sy * yy) for xx, yy in path], z1, z2, 0.72)


feet = [
    (s * x, y, -s, sy)
    for s in [-1, 1]
    for x, y, sy in [(134.05, 36.55, -1), (139.00, -50.30, 1)]
]


def strip(s, z1, z2, gap=0):
    # Visible lengths from the two end caps in the underside view.
    yc = 8.65 if s > 0 else -7.45
    return box(3.80 + 2 * gap, 38.60 + 2 * gap, z1, z2, s * 115.25, yc, 1.85 + gap)


def stone(z1, z2, g=0):
    # x in [-123.5, +107.0], y in [-6.72, +27.93]
    return box(230.5 + 2 * g, 34.65 + 2 * g, z1, z2, -8.25, 10.605, 1.25 + g)


def shiny(z1, z2, g=0):
    # x in [-107.0, +123.5], y in [-26.96, +7.69]
    return box(230.5 + 2 * g, 34.65 + 2 * g, z1, z2, 8.25, -9.635, 1.25 + g)


# Backplate mounting holes in B coordinates (tapped from concealed face, M1.6 x 0.35 L3.5)
backs = {
    "04_Stone": [(-117.6, 20.1), (92.0, 20.1)],
    "05_PVD": [(-95.1, -17.20), (0.0, -12.45), (112.7, -15.40)],
    "06_Rail_L": [(-115.25, -17.30)],
    "07_Rail_R": [(115.25, 6.05)],
    "08_LowerMark": [(-61.0, -26.75), (0.0, -26.75), (61.0, -26.75)],
    "09_Signature": [(43.25, -12.90), (-12.0, -8.30), (2.0, 3.25)],
    "04b_Stone_O": [(32.5, 3.95)],
}


def pilots(shape, n):
    # Retain 0.40 mm nominal skin even below PVD recesses. Axial tip gap
    # is 0.32 mm on PVD (modelled flat bottoms), 0.40 on the other inserts.
    return cut(
        shape,
        *[
            seat(x, y, BACK_T + 0.10, 0.63, BACK_T + 0.10 - pilot_floor(n))
            for x, y in backs[n]
        ],
    )


def pilot_floor(name):
    return 0.40 + (BAND_DEPTH if name == "05_PVD" else 0)


def shoulder(s, x, allowance):
    return box(
        4.86 + 2 * allowance,
        4.64 + 2 * allowance,
        -7.94,
        -6.99 + allowance,
        x,
        ly(s) + s * 1.44,
        0.93 + allowance,
    )


# T frame: use the two rear aperture edges as local datums in the top view.
BADGE_X, BADGE_Y = -128.50, 53.05
BADGE_PITCH, BADGE_W, BADGE_H = 4.90, 3.44, 3.52
SLOT_X0, SLOT_PITCH, SLOT_COUNT = -140.98, 2.0, 12


def badge_base(z0, z1, gap=0.0):
    # A common foot joins five lobes, separated by four open-ended U cuts.
    s = box(23.52 + 2 * gap, 3.94 + 2 * gap, z0, z1, BADGE_X, BADGE_Y, 0.51 + gap)
    u = [
        box(
            1.00 - 2 * gap,
            3.1,
            z0 - 1,
            z1 + 1,
            BADGE_X + j * BADGE_PITCH,
            BADGE_Y + 1.49 + gap,
            0.49 - gap,
        )
        for j in (-1.5, -0.5, 0.5, 1.5)
    ]
    s = cut(s, *u)
    edges = [
        e
        for e in cq.Workplane(obj=s).edges("|Z").vals()
        if abs(e.Center().y - BADGE_Y - 1.97 - gap) < 1e-4
        and abs(e.Center().x - BADGE_X) < 9
    ]
    assert len(edges) == 8
    return s.fillet(0.36 + gap, edges).clean()

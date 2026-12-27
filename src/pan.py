"""ORFIS 60 lower case with flat floor, brass weight, USB and insert pockets.
Teardown images constrain the layout. Depths, fasteners and fits are estimates.
"""

import os

from common import *


def floor_form():
    # Section in B, rear tangent arc into flat base; meets T-frame skirt 0.66 below top rim
    th = math.radians(62.0)
    rad = 8.50
    yk = 55.07 * cs + (18.78 - H / cs) * sn
    zk = H + 55.07 * sn - 18.78 * cs
    t = yk - rad * math.sin(th) - (zk - rad * (1.0 - math.cos(th))) / math.tan(th)

    def arc(u):
        return (t + rad * math.sin(u), rad * (1.0 - math.cos(u)))

    shell = (
        cq.Workplane("YZ", origin=(-170, 0, 0))
        .moveTo(-70, 0)
        .lineTo(t, 0)
        .threePointArc(arc(th / 2.0), arc(th))
        .lineTo(64, zk + (64 - yk) * math.tan(th))
        .lineTo(64, 40)
        .lineTo(-70, 40)
        .close()
        .extrude(340)
        .val()
    )
    a = box(289.20, 110.14, -40.0, -7.62, r=1.75).intersect(bt(shell))
    # Side draft toward underside (narrowing from 289.2 toward ~268 at bottom, as seen in the rear view)
    a = a.intersect(
        xz(
            [
                (-145, 1),
                (145, 1),
                (145, -17.3),
                (144.6, -17.85),
                (134.5, -42),
                (-134.5, -42),
                (-144.6, -17.85),
                (-145, -17.3),
            ]
        )
    )
    # Ease front-bottom exposed edge cleanly into flat underside
    a = cut(
        a, bt(yz([(-65, -2), (-65, 1.0), (-55.65, 0.42), (-54.56, 0), (-54.56, -2)]))
    )
    return a.clean()


def build():
    a = floor_form()
    # Main flat cavity down to CAVITY_Z (-16.65)
    a = cut(a, box(286.7, 97.5, CAVITY_Z, 0.0, 0, YO, 2.0))
    # Open U-notch Gasket bays (8x) along front & rear walls + 4 corner limiter pin sockets
    a = cut(
        a,
        *[
            box(38.0, 6.7, -8.15, -5.0, x, ey(s) - s * 0.55, 1.55)
            for s in ears
            for x in ears[s]
        ],
    )
    a = cut(a, *[seat(x, y, -6.0, 1.48, 4.9) for x, y in stops])
    # Raised angled-screw lock bosses (8x) & M1.6x0.35 tap minor diameters
    a = a.fuse(*[shoulder(s, x, 0.0) for s in locks for x in locks[s]]).clean()
    a = cut(a, *[tilted(x, s, 0.635, 0.8, 4.95) for s in locks for x in locks[s]])
    # Brass weight pocket & 8x M2 tap minor diameters (down to -21.75)
    a = cut(a, brass(0.14))
    a = cut(a, *[seat(x, y, BRASS_BOT + 0.20, 0.80, 3.70) for x, y in brass_pts])
    # Proposed left-C adapter recessed well under the brass left-rear notch
    a = cut(a, box(12.2, 10.6, -21.50, CAVITY_Z + 1.0, -122.45, 43.0, 1.40))
    # 4-hole USB daughterboard well (contained fully inside rear cavity wall y<=47.65), narrow FPC channel, and 4x M1.4 tap holes
    a = cut(a, box(21.0, 17.25, USB_BOARD_Z, 0.0, 0.0, 39.00, 1.15))
    a = cut(a, box(7.0, 18.0, -22.2, 0.0, 0.0, 25.0, 1.40))
    a = cut(a, *[seat(x, y, USB_BOARD_Z + 0.30, 0.55, 2.75) for x, y in usb_pts])

    # USB-C rear cutout & plug recess centered at USB_PORT_Z (-23.65)
    def usbc(w, h, r, y0, y1):
        return (
            cq.Workplane("XY", origin=(0, (y0 + y1) / 2.0, USB_PORT_Z))
            .box(w, y1 - y0, h)
            .edges("|Y")
            .fillet(r)
            .val()
        )

    a = cut(
        a, usbc(10.05, 4.55, 1.85, 45.0, 60.0), usbc(15.20, 6.90, 1.95, 48.58, 61.0)
    )

    # Backplate pockets in B coordinates (common floor B z=BACK_T=2.50)
    # Stone & PVD & LowerMark & two rails (rails sit centered in overhangs sharing pockets with the plates where they cross)
    pocket = (
        stone(-1.0, BACK_T, 0.135)
        .fuse(
            shiny(-1.0, BACK_T, 0.135),
            long_plate(-1.0, BACK_T, 0.14),
            *[strip(s, -1.0, BACK_T, 0.13) for s in (-1, 1)],
        )
        .clean()
    )
    edges = [
        e for e in cq.Workplane(obj=pocket).edges("|Z").vals() if abs(e.Center().x) > 0
    ]
    overs = []
    tools_chk = [
        stone(0, 3, 0.135),
        shiny(0, 3, 0.135),
        long_plate(0, 3, 0.14),
        strip(1, 0, 3, 0.13),
        strip(-1, 0, 3, 0.13),
    ]
    for e in edges:
        x, y = e.Center().x, e.Center().y
        if sum(q.isInside(V(x, y, 1.0)) for q in tools_chk) > 1:
            overs.append(e)
    if overs:
        pocket = pocket.fillet(0.65, overs)
    a = cut(a, bt(pocket))
    # Four unequal-arm L-shaped foot pockets (0.60 mm deep)
    a = cut(a, *[bt(pad(*params, 0.10, -1.0, 0.60)) for params in feet])
    # Rear screw clearance & counterbores from inside, land at B z=BACK_LAND (4.30)
    a = cut(
        a,
        *[
            bt(cyl(x, y, BACK_T - 0.35, 0.905, 18.0))
            for pts in backs.values()
            for x, y in pts
        ],
    )
    a = cut(
        a,
        *[
            bt(cyl(x, y, BACK_LAND, 1.895, 18.0))
            for pts in backs.values()
            for x, y in pts
        ],
    )
    out("02_Lower", a)

    # Brass internal weight (1.60 mm thick, narrow FPC window, 8x M2 counterbored)
    b = cut(brass(), box(7.8, 7.6, BRASS_BOT - 1.0, CAVITY_Z + 1.0, 0.0, 19.5, 0.90))
    b = cut(b, *[seat(x, y, CAVITY_Z + 0.15, 1.10, 3.0) for x, y in brass_pts])
    b = cut(b, *[seat(x, y, CAVITY_Z + 0.15, 1.925, 1.10) for x, y in brass_pts])
    # Set ORFIS_BRASS_FONT to a local Arial Narrow Bold Italic file for the engraving.
    font = os.environ.get("ORFIS_BRASS_FONT")
    if font:
        if not pathlib.Path(font).is_file():
            raise FileNotFoundError("ORFIS_BRASS_FONT must point to a font file")
        letters = (
            cq.Workplane("XY")
            .text("Striving for Perfect.", 3.82, 0.16, fontPath=font, combine=False)
            .vals()
        )
        for letter in letters:
            for glyph in letter.Solids():
                b = b.cut(glyph.translate((104.0, 2.5, CAVITY_Z - 0.075)))
    out("03_Brass", b)
    out("10_Foot", pad(0, 0, 1, 1, 0.0, -1.05, 0.60))


if __name__ == "__main__":
    build()

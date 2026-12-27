"""Build only the enclosure, its weight, trim and feet. All dimensions are mm."""

import argparse
from functools import lru_cache
from common import ROOT, cq, V, H, A, bt, load, pad, feet, step_header

LAYOUTS = ("WK", "WKL", "HHKB")
BACK = {
    "04_Stone": "#5d6272",
    "04b_Stone_O": "#5d6272",
    "05_PVD": "#b6b9bf",
    "06_Rail_L": "#b6b9bf",
    "07_Rail_R": "#5d6272",
    "08_LowerMark": "#333642",
    "09_Signature": "#7d7f89",
}
PARTS = (
    {"01_Top_" + k for k in LAYOUTS}
    | {"02_Lower", "03_Brass", "10_Foot", "11_TopMark"}
    | set(BACK)
)


@lru_cache(None)
def part(name):
    body = load(name)
    if len(body.Solids()) != 1 or not body.isValid():
        raise ValueError(f"Invalid part: {name}")
    return body


def group(layout):
    """Use the top datum for the case and rotate the underside pieces into it."""
    lid = "01_Top_" + layout
    case = cq.Assembly(name="Case")
    for name, color in [
        (lid, "#53608d"),
        ("02_Lower", "#424958"),
        ("03_Brass", "#c8a25f"),
        ("11_TopMark", "#363b47"),
    ]:
        case.add(part(name), name=name, color=cq.Color(color))
    trim = cq.Assembly(name="Trim")
    for name, color in BACK.items():
        trim.add(bt(part(name)), name=name, color=cq.Color(color))
    for i, params in enumerate(feet, start=1):
        trim.add(
            bt(pad(*params, 0, -1.05, 0.60)),
            name=f"Foot_{i}",
            color=cq.Color("#1e1f23"),
        )
    assembly = cq.Assembly(name=f"ORFIS60_Case_{layout}")
    placement = cq.Location(V(0, 0, H + 1.05), V(1, 0, 0), A)
    assembly.add(case, loc=placement)
    assembly.add(trim, loc=placement)
    return assembly


def verify(path):
    bodies = cq.importers.importStep(str(path)).solids().vals()
    if len(bodies) != 15 or not all(body.isValid() for body in bodies):
        raise ValueError(f"{path.name}: expected 15 valid solids")
    z = sorted(body.BoundingBox().zmin for body in bodies)
    if max(abs(h) for h in z[:4]) > 0.001 or z[4] < 0.5:
        raise ValueError(f"{path.name}: check the four foot placements")
    print(path.name, "15 valid solids")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--from-parts", action="store_true", help="assemble existing part STEP files"
    )
    modes.add_argument(
        "--check",
        action="store_true",
        help="read the supplied STEP files without rebuilding",
    )
    args = parser.parse_args()
    if not args.check and not args.from_parts:
        from frame import frames
        from pan import build
        from insert import make, artwork

        frames()
        build()
        make()
        artwork()
    for name in sorted(PARTS):
        part(name)
    print(len(PARTS), "valid individual parts")
    for layout in LAYOUTS:
        path = ROOT / "assemblies" / f"ORFIS60_Case_{layout}.step"
        if not args.check:
            path.parent.mkdir(exist_ok=True)
            group(layout).export(str(path))
            step_header(path)
        verify(path)


if __name__ == "__main__":
    main()

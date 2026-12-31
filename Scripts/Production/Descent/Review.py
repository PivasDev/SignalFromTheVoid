"""Run with -B. Check the tracked JSON/SVG by default. --write regenerates both."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

from Checks import collision, HALF_HEIGHTS, require, validate, walk
from Layout import build
from Sheet import sheet

FOLDER = Path(__file__).resolve().parents[3] / "docs/Production/Environment/Descent"


def check_passages(plan):
    """Probe the jambs in both postures. A 34 cm radius leaves 26 cm to either side."""
    solids = collision(plan)
    count = 0
    for wall in plan["walls"]:
        if wall["kind"] != "door":
            continue
        along = 0 if wall["axis"] == "X" else 1
        for offset in (-30, -25, 0, 25, 30):
            a, b = list(wall["center"]), list(wall["center"])
            a[along] += offset
            b[along] += offset
            a[1-along] -= 58
            b[1-along] += 58
            for half in HALF_HEIGHTS:
                count += 1
                if abs(offset) <= 25:
                    walk(a, b, solids, half)
                    continue
                try:
                    walk(a, b, solids, half)
                except ValueError as error:
                    require("Collision" in str(error), f"Unexpected rejection: {error}")
                else:
                    raise ValueError(f"Missed jamb {a} -> {b}")
    print(f"{count} capsule sweeps (R34, half heights 88/56)")


def regression():
    # Mutate the published representation. Check the reason for rejection too.
    def reject(change, reason):
        data = json.loads(json.dumps(build()))
        change(data)
        try:
            validate(data)
        except ValueError as error:
            require(reason in str(error), f"Unexpected rejection: {error}")
        else:
            raise ValueError(f"Bad plan accepted: {reason}")

    def close(data, center):
        next(w for w in data["walls"] if w["center"] == center)["kind"] = "solid"

    reject(lambda d: d["walls"].pop(), "Missing wall")
    for center in ([3200, 0], [3600, 0]):
        reject(lambda d: close(d, center), "Disconnected room")
    for center in ([1300, -300], [1400, -600], [2000, -600]):
        reject(lambda d: close(d, center), "Return loop blocked")
    reject(lambda d: close(d, [2700, -100]), "Comms entry blocked")
    reject(lambda d: close(d, [2800, 100]), "Wrong staff portal")
    reject(lambda d: close(d, [2900, 300]), "Missing sealed service door")
    reject(lambda d: next(w for w in d["walls"] if w["kind"] == "sealed").update(kind="door"),
           "Opening to void")
    reject(lambda d: d["rooms"][-1].update(bounds=[3600, -300, 4200, 300]), "Room bounds")
    reject(lambda d: d.update(door=[120, 219]), "Door clear")
    reject(lambda d: d.update(door=[119, 220]), "Door clear")
    reject(lambda d: d["props"].append(dict(id="case", bounds=[320, 33, 0, 390, 62, 100])),
           "Collision")
    reject(lambda d: d["props"].append(dict(id="crate", bounds=[1650, -630, 0, 1750, -580, 150])),
           "Collision")
    reject(lambda d: d["views"][1].update(eye=[940, 0, 160]), "Occluded")
    reject(lambda d: d["views"][2].update(eye=[1050, -115, 160]), "Tray camera")
    reject(lambda d: d["points"][0].update(yaw=-90), "Wrong face")
    reject(lambda d: d["anchors"][0].update(yaw=90), "Anchor mismatch")
    reject(lambda d: d["routes"][0]["points"].remove([2200, 570]), "Bad order")
    reject(lambda d: d["routes"][1]["points"].pop(1), "Return skips 08")
    reject(lambda d: d["routes"][-1]["points"].pop(), "Staff route incomplete")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="Update generated artifacts after checks")
    args = cli.parse_args()
    plan = build()
    print(*validate(plan), sep="\n")
    check_passages(plan)
    regression()
    diagram = sheet(plan)
    ElementTree.fromstring(diagram)
    encoded = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    validate(json.loads(encoded))
    for name, content in (("Descent.json", encoded), ("Descent.svg", diagram)):
        path = FOLDER / name
        if args.write:
            path.write_text(content, encoding="utf-8", newline="\n")
        require(path.read_text(encoding="utf-8") == content, f"Stale {name}. Run with --write")
    print(f"OK: {len(plan['rooms'])} rooms, {len(plan['walls'])} modules, "
          f"{len(plan['views'])} views, negative regressions, JSON + SVG")


if __name__ == "__main__":
    main()

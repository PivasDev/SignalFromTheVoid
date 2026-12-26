"""Run with -B. Check the tracked JSON/SVG by default. --write regenerates both."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

from Checks import require, validate
from Layout import build
from Sheet import sheet

FOLDER = Path(__file__).resolve().parents[3] / "docs/Production/Environment/Descent"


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
    reject(lambda d: close(d, [3200, 0]), "Disconnected room")
    reject(lambda d: close(d, [1600, 600]), "Bypass blocked")
    reject(lambda d: d.update(door=[120, 179]), "Door clear")
    reject(lambda d: d.update(door=[68, 220]), "Door clear")
    reject(lambda d: d["props"].append(dict(id="case", bounds=[320, 33, 0, 390, 62, 100])),
           "Collision")
    reject(lambda d: d["views"][1].update(eye=[970, 0, 165], look=[970, -430, 135]), "Occluded")
    reject(lambda d: d["props"][3].update(bounds=[935, -500, 80, 1005, -430, 155]), "Occluded")
    reject(lambda d: d["points"][0].update(yaw=90), "Wrong face")
    reject(lambda d: d["routes"][0]["points"].remove([2000, 570]), "Bad order")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="Update generated artifacts after checks")
    args = cli.parse_args()
    plan = build()
    print(*validate(plan), sep="\n")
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

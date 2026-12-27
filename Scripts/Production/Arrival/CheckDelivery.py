"""Read-only checkout verification for the second workstation. Uses Python and Git only."""
import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "ArtSource/Production/Arrival"
DOC = ROOT / "docs/Production/Environment/Arrival"
G02 = "7fa6eeb8b7dac707bca8a490ccc744fd53e2c255"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(value, what):
    if not value:
        raise SystemExit(f"FAIL {what}")


def check_hash(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    require(digest.hexdigest() == expected, f"{path.relative_to(ROOT)} (check Git LFS)")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def verify_socket(items, meshes, owner, name, target):
    part = items[owner]
    x, y, z, yaw = meshes[part["key"]]["sockets"][name]
    angle = math.radians(part["yaw"])
    dx = x * math.cos(angle) - y * math.sin(angle)
    dy = x * math.sin(angle) + y * math.cos(angle)
    position = [a + b for a, b in zip(part["at"], (dx, dy, z))]
    label = owner + "." + name
    require(math.dist(position, target["at"]) < 0.02, label + " position")
    require(abs(math.remainder(part["yaw"] + yaw - target["yaw"], 360)) < 0.01, label + " angle")


def check(revision):
    manifest = read(ART / "Manifest.json")
    for name, expected in manifest["files"].items():
        check_hash(ART / name, expected)
    roots = [ART.parent / group / "Unreal59" for group in ("Arrival", "Transit", "Checkpoint")]
    for package, expected in manifest["packages"].items():
        found = [d / package for d in roots if (d / package).is_file()]
        require(len(found) == 1, package)
        check_hash(found[0], expected)
    print("PASS files", len(manifest["files"]), "packages including dependencies", len(manifest["packages"]))

    core = git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    for name, expected in manifest["contracts"].items():
        body = git("show", core + ":Source/SignalFromTheVoid/Private/" + name)
        require(hashlib.sha256(body.replace(b"\r\n", b"\n")).hexdigest() == expected, name)
    print("PASS interaction files", len(manifest["contracts"]), "core", core)

    layout = read(ART / "Layout.json")
    audit = read(DOC / "Checks/Verified.json")
    modules = read(ART / "Modules.json")["assets"]
    items = {a["id"]: a for a in layout["items"]}
    require(len(layout["items"]) == len(items) == audit["actors"], "actor IDs")
    require(len({p["id"].lower() for p in layout["points"]}) == 4, "unique action IDs")
    require(audit["points"] == layout["points"], "UE action points")
    for owner, socket, child in layout["joints"]:
        verify_socket(items, modules, owner, socket, items[child])
    for p in layout["points"]:
        verify_socket(items, modules, p["owner"], p["socket"], p)
        require(p["reach"] == 200 and p["minCosine"] == 0.97 and not p["twoSided"], p["id"])
        require(p["yaw"] == 180 and p["interface"] == "ISFVAction" and p["hold"] == 0, p["id"])
    print("PASS joints", len(layout["joints"]), "points", len(layout["points"]), "actors", len(items))

    ao = audit["ambient_occlusion"]
    require(ao["radius_in_ws"] and ao["radius"] == 45 and 0 < ao["intensity"] <= 1, "world-space occlusion")
    require(audit["locked_lod0"] == ["Leaf_01", "Wheel_01"], "end door LODs")
    for item in layout["items"]:
        if item["key"] == "Join":
            require(item["at"][:2] not in ([1400, -100], [1400, 300], [600, -620]), "redundant join")
    motion = DOC / "Checks/Stability"
    recording = read(motion / "Motion.json")
    for name, digest in recording["stills"].items():
        check_hash(motion / name, digest)
    check_hash(motion / "Compare.mp4", recording["video"])
    captures = read(DOC / "Checks/Captures.json")
    for group, folder in (("shots", "UE"), ("quick", "Checks/after"), ("before", "Checks/before"),
                          ("ecoshots", "Checks/eco"), ("inspect", "Checks/collision")):
        files = list((DOC / folder).glob("*.png"))
        require(len(files) == {"shots": 32, "ecoshots": 4}.get(group, 3), folder)
        for image in files:
            check_hash(image, captures[group][image.stem]["sha256"])
    for label in ("23_OutCab", "24_OutSill", "25_OutBack"):
        require(captures["shots"][label]["peak"] == 0, label)
    for test in ("route", "ecoroute", "pie", "restore"):
        result = (DOC / "Checks" / (test + ".txt")).read_text(encoding="utf-8")
        require("ARRIVAL route PASS checks=1059 errors=0" in result, test)
        if test == "pie":
            require("Result={Success}" in result, test)
    print("PASS captures and recorded route results. This does not run Unreal.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", default=G02, help="local Git revision to compare (defaults to GTX G02)")
    check(parser.parse_args().core)

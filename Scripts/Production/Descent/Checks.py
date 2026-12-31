"""Offline check of floor topology, horizontal player sweeps and 3D sightlines."""
from collections import defaultdict
from itertools import combinations, pairwise
from math import cos, dist, radians, sin

from CheckAnchors import read_spec
from Layout import edges, EYE, PARTITION, ROOMS

RADIUS, HALF_HEIGHTS, REACH = 34, (88, 56), 185


def require(valid, message):
    if not valid:
        raise ValueError(message)


def overlaps(a, b):
    return all(a[i] < b[i + 2] and b[i] < a[i + 2] for i in range(2))


def check_rooms(data):
    rooms = {r["id"]: tuple(r["bounds"]) for r in data["rooms"]}
    require(rooms == {key: b for key, _, b in ROOMS}, "Room bounds differ from plan")
    require(tuple(data["fork"]) == (2820, -100, 3600, 300), "Wrong fork bounds")
    owners = defaultdict(set)
    for name, bounds in rooms.items():
        for edge in edges(bounds):
            owners[edge].add(name)
    for a, b in combinations(rooms, 2):
        require(not overlaps(rooms[a], rooms[b]), f"Overlapping floors {a} {b}")

    expected = set(owners) | set(PARTITION)
    graph = defaultdict(set)
    sealed = set()
    for wall in data["walls"]:
        p = tuple(wall["center"]), wall["axis"], wall["length"]
        require(p in expected, f"Duplicate or misplaced wall at {p}")
        expected.remove(p)
        kind = wall["kind"]
        require(kind in {"solid", "window", "door", "sealed"}, f"Unknown wall {kind}")
        if p in PARTITION:
            require(kind == ("door" if p[0] == (2800, 100) else "solid"), "Wrong staff portal")
            continue
        if kind in ("door", "window"):
            require(len(owners[p]) == 2, f"Opening to void at {p}")
            if kind == "door":
                a, b = owners[p]
                graph[a].add(b)
                graph[b].add(a)
        if kind == "sealed":
            sealed.add(p[0])
            require(len(owners[p]) == 1, f"External boundary expected at {p}")
    require(sealed == {(1100, 300), (1600, 600), (2900, 300)}, "Missing sealed service door")
    require(not expected, f"Missing wall segments {expected}")

    def reachable(start, closed):
        seen, stack = set(closed), [start]
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(graph[node])
        return seen - closed

    require(reachable("ST", set()) == set(rooms), "Disconnected room")
    require("CP" in reachable("TX", {"TR"}), "Return loop blocked")
    require("TX" in reachable("TR", {"RT"}), "Comms entry blocked")
    require("RM" not in reachable("ST", {"NX"}), "Housing bypass")


def collision(data):
    """Axis-aligned solids for the walk and for optical rays. Glass blocks travel."""
    t = data["thickness"]/2
    width, head = data["door"]
    glass, sill, lintel = data["window"]
    height = data["height"]
    require((width, head) == (120, 220) and 2*max(HALF_HEIGHTS) < head <= height,
            "Door clear opening must be 120 x 220 cm")
    require(0 < glass and 0 < sill < lintel <= height, "Window dimensions")
    solids = []
    for w in data["walls"]:
        x, y = w["center"]
        kind = w["kind"]
        extent = w["length"]/2
        parts = [(-extent, extent, 0, height)]
        if kind in ("window", "door"):
            gap = (glass if kind == "window" else width)/2
            require(gap < extent, f"Opening wider than wall at {x},{y}")
            parts = [(-extent, -gap, 0, height), (gap, extent, 0, height),
                     (-gap, gap, lintel if kind == "window" else head, height)]
            if kind == "window":
                parts.append((-gap, gap, 0, sill))
        for a, b, lo, hi in parts:
            box = ((x+a, y-t, lo, x+b, y+t, hi) if w["axis"] == "X" else
                   (x-t, y+a, lo, x+t, y+b, hi))
            solids.append((f"{kind} {x},{y}", box))
    for prop in data["props"]:
        box = prop["bounds"]
        require(all(box[i] < box[i+3] for i in range(3)) and 0 <= box[2] < box[5] <= height,
                f"Invalid prop {prop['id']}")
        require(any(r["bounds"][0] <= box[0] and r["bounds"][1] <= box[1] and
                    r["bounds"][2] >= box[3] and r["bounds"][3] >= box[4] for r in data["rooms"]),
                f"Prop outside floor {prop['id']}")
        for other, b in solids:
            require(any(box[i+3] <= b[i] or box[i] >= b[i+3] for i in range(3)),
                    f"{prop['id']} overlaps {other}")
        solids.append((prop["id"], box))
    return solids


def ray(a, b, solids, owner=None):
    """Slab test. The selected prop may be hit. Endpoints can touch a wall."""
    for name, box in solids:
        if name == owner:
            continue
        near, far = 0., 1.
        for i in range(3):
            step = b[i] - a[i]
            if not step:
                if not box[i] <= a[i] <= box[i+3]:
                    break
                continue
            d1, d2 = (box[i]-a[i])/step, (box[i+3]-a[i])/step
            near, far = max(near, min(d1, d2)), min(far, max(d1, d2))
            if far < near:
                break
        else:
            require(near >= 1 or far <= 0, f"Occluded {a} -> {b} by {name}")


def walk(a, b, solids, half_height=88):
    # For rectilinear spans the shortest 2D distance to each box is exact.
    # Projecting standing-height obstacles is conservative near the capsule caps.
    require(a[0] == b[0] or a[1] == b[1], f"Non-axial route {a} -> {b}")
    least = float("inf")
    for name, box in solids:
        if box[2] >= 2*half_height:
            continue
        gap = [max(min(a[i], b[i])-box[i+3], box[i]-max(a[i], b[i]), 0) for i in range(2)]
        margin = dist(gap, (0, 0)) - RADIUS
        require(margin > 0, f"Collision {a} -> {b} with {name}")
        least = min(least, margin)
    return least


def validate(data):
    for key in ("rooms", "props", "anchors", "points", "routes", "views"):
        require(len({item["id"] for item in data[key]}) == len(data[key]), f"Duplicate {key}")
    check_rooms(data)
    solids = collision(data)
    props = {p["id"]: p["bounds"] for p in data["props"]}
    routes = {r["id"]: r["points"] for r in data["routes"]}
    stands = {point["id"]: point["stand"] for point in data["points"]}
    anchors = {a["id"]: (*a["target"], a["yaw"]) for a in data["anchors"]}
    require(anchors == read_spec(), "Anchor mismatch with §4.1")
    require(tuple(data["spawn"]) == (0, 0, 94), "Spawn outside lift datum")
    arrival, back, housing = routes["arrival"], routes["return"], routes["housing"]
    require(arrival[0] == data["spawn"][:2] and arrival[-1] == back[0] == stands["P3"]
            and back[-1] == housing[0] == stands["P1"] and housing[-1] == stands["P5"],
            "Discontinuous playthrough")
    sequence = [key for p in arrival + back[1:] + housing[1:] for key, s in stands.items() if s == p]
    require(sequence == ["P1", "P2", "P3", "P1", "P4", "P5"], f"Bad order {sequence}")
    for x in (2000, 1400):
        require(any(a[1] == b[1] == -600 and a[0] >= x > b[0] for a, b in pairwise(back)),
                f"Return skips 08 at {x}")
    staff = [tuple(p) for p in routes["staff"]]
    require(staff[0] == staff[-1] == anchors["Ch01.Staff.Post"][:2] and
            anchors["Ch01.Staff.Listen"][:2] in staff, "Staff route incomplete")
    report = []
    for name, path in routes.items():
        margin = min(walk(a, b, solids, h) for h in HALF_HEIGHTS for a, b in pairwise(path))
        length = sum(dist(a, b) for a, b in pairwise(path))
        report.append(f"{name}: {length/100:.2f} m, min lateral reserve {margin:.1f} cm")
    for point in data["points"]:
        p, eye = point["target"], (*point["stand"], EYE)
        box = props[point["owner"]]
        require(all(box[i] <= p[i] <= box[i+3] for i in range(3)) and
                any(p[i] in (box[i], box[i+3]) for i in range(3)), f"Not on surface {p}")
        yaw = radians(point["yaw"])
        require((eye[0]-p[0])*cos(yaw)+(eye[1]-p[1])*sin(yaw) > 0, f"Wrong face {p}")
        require((*p, point["yaw"]) == anchors[point["anchor"]], f"Wrong anchor {p}")
        require(0 < dist(eye, p) <= REACH, f"Out of reach {p}")
        ray(eye, p, solids, point["owner"])
        report.append(f"{point['id']}: {dist(eye,p):.1f} cm")
    for view in data["views"]:
        require(view["eye"][2] == EYE, "Bad camera height")
        walk(view["eye"], view["eye"], solids)
        ray(view["eye"], view["look"], solids)
    views = {v["id"]: v for v in data["views"]}
    require(tuple(views["seal"]["eye"]) == (*stands["P1"], EYE) and
            tuple(views["seal"]["look"]) == anchors["Ch01.Security.ReturnBox"][:3],
            "Tray camera differs from B03/B08")
    require(tuple(views["post"]["look"]) == anchors["Ch01.Security.Lamp"][:3],
            "Wrong lamp view")
    # The swap at the tray must be out of sight when the report prints.
    try:
        ray((*stands["P3"], EYE), anchors["Ch01.Security.ReturnBox"][:3], solids)
    except ValueError:
        return report
    raise ValueError("Tray visible from communications")

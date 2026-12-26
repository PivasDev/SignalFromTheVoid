"""Offline check of floor topology, horizontal player sweeps and 3D sightlines."""
from collections import defaultdict
from itertools import combinations, pairwise
from math import cos, dist, radians, sin

# ASFVCharacter constructor and USFVUsePoint defaults on f445a34. Standing only.
RADIUS, HALF_HEIGHT, EYE, REACH = 34, 90, 165, 185


def require(valid, message):
    if not valid:
        raise ValueError(message)


def overlaps(a, b):
    return all(a[i] < b[i + 2] and b[i] < a[i + 2] for i in range(2))


def check_rooms(data):
    from Layout import edges

    rooms = {r["id"]: r["bounds"] for r in data["rooms"]}
    owners = defaultdict(set)
    for name, bounds in rooms.items():
        a, b, c, d = bounds
        require(c > a and d > b and not ((c-a) % data["module"] or (d-b) % data["module"]),
                f"Non-modular bounds at {name}")
        for edge in edges(bounds):
            owners[edge].add(name)
    for a, b in combinations(rooms, 2):
        require(not overlaps(rooms[a], rooms[b]), f"Overlapping floors {a} {b}")

    expected = set(owners)
    graph = defaultdict(set)
    for wall in data["walls"]:
        p = tuple(wall["center"]), wall["axis"]
        require(p in expected, f"Duplicate or misplaced wall at {p}")
        expected.remove(p)
        kind = wall["kind"]
        require(kind in {"solid", "window", "door", "sealed"}, f"Unknown wall {kind}")
        if kind in ("door", "window"):
            require(len(owners[p]) == 2, f"Opening to void at {p}")
            if kind == "door":
                a, b = owners[p]
                graph[a].add(b)
                graph[b].add(a)
        if kind == "sealed":
            require(len(owners[p]) == 1, f"External boundary expected at {p}")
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
    require("PW" in reachable("CP", {"TR"}), "Bypass blocked")
    require("EV" in reachable("TX", {"ST", "NX", "PW"}), "No independent egress")


def collision(data):
    """Axis-aligned solids for the walk and for optical rays. Glass blocks travel."""
    extent, t = data["module"]/2, data["thickness"]/2
    width, head = data["door"]
    glass, sill, lintel = data["window"]
    height = data["height"]
    require(2*RADIUS < width < 2*extent and 2*HALF_HEIGHT < head <= height,
            "Door clear opening too small for standing capsule")
    require(0 < glass < 2*extent and 0 < sill < lintel <= height, "Window dimensions")
    solids = []
    for w in data["walls"]:
        x, y = w["center"]
        kind = w["kind"]
        parts = [(-extent, extent, 0, height)]
        if kind in ("window", "door"):
            gap = (glass if kind == "window" else width)/2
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


def walk(a, b, solids):
    # For rectilinear spans the shortest 2D distance to each box is exact.
    # Projecting standing-height obstacles is conservative near the capsule caps.
    require(a[0] == b[0] or a[1] == b[1], f"Non-axial route {a} -> {b}")
    least = float("inf")
    for name, box in solids:
        if box[2] >= 2*HALF_HEIGHT:
            continue
        gap = [max(min(a[i], b[i])-box[i+3], box[i]-max(a[i], b[i]), 0) for i in range(2)]
        margin = dist(gap, (0, 0)) - RADIUS
        require(margin > 0, f"Collision {a} -> {b} with {name}")
        least = min(least, margin)
    return least


def validate(data):
    for key in ("rooms", "props", "points", "routes", "views"):
        require(len({item["id"] for item in data[key]}) == len(data[key]), f"Duplicate {key}")
    check_rooms(data)
    solids = collision(data)
    props = {p["id"]: p["bounds"] for p in data["props"]}
    routes = {r["id"]: r["points"] for r in data["routes"]}
    stands = {point["id"]: point["stand"] for point in data["points"]}
    require(tuple(data["spawn"]) == (0, 0, HALF_HEIGHT), "Spawn outside lift datum")
    arrival, back = routes["arrival"], routes["return"]
    require(arrival[0] == data["spawn"][:2] and arrival[-1] == back[0] == stands["P3"]
            and back[-1] == stands["P4"], "Discontinuous playthrough")
    sequence = [key for p in arrival + back[1:] for key, s in stands.items() if s == p]
    require(sequence == ["P1", "P2", "P3", "P2", "P4"], f"Bad order {sequence}")
    require(routes["service"][-1] == stands["P2"] and routes["egress"][0] == stands["P3"],
            "Service or egress disconnected")
    report = []
    for name, path in routes.items():
        margin = min(walk(a, b, solids) for a, b in pairwise(path))
        length = sum(dist(a, b) for a, b in pairwise(path))
        report.append(f"{name}: {length/100:.2f} m, min lateral reserve {margin:.1f} cm")
    for point in data["points"]:
        p, eye = point["target"], (*point["stand"], EYE)
        box = props[point["owner"]]
        require(all(box[i] <= p[i] <= box[i+3] for i in range(3)) and
                any(p[i] in (box[i], box[i+3]) for i in range(3)), f"Not on surface {p}")
        yaw = radians(point["yaw"])
        require((eye[0]-p[0])*cos(yaw)+(eye[1]-p[1])*sin(yaw) > 0, f"Wrong face {p}")
        require(0 < dist(eye, p) <= REACH, f"Out of reach {p}")
        ray(eye, p, solids, point["owner"])
        report.append(f"{point['id']}: {dist(eye,p):.1f} cm")
    for view in data["views"]:
        require(view["eye"][2] == EYE, "Bad camera height")
        walk(view["eye"], view["eye"], solids)
        ray(view["eye"], view["look"], solids)
    # A clear centre ray can still leave one side of the oscilloscope behind a mullion.
    eye = next(v["eye"] for v in data["views"] if v["id"] == "post")
    x0, y0, _, x1, y1, _ = props["crt"]
    for x in (x0, x1):
        for z in (110, 150):
            ray(eye, (x, y1, z), solids, "crt")
    # The seal must be out of direct view from the confirmation station.
    try:
        ray((*stands["P3"], EYE), next(p["target"] for p in data["points"] if p["id"] == "P2"), solids)
    except ValueError:
        return report
    raise ValueError("Seal visible during confirmation")

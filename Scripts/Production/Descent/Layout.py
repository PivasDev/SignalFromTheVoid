"""First arrival proposal. Bake the two-dimensional room boundaries into 2 m modules."""

MODULE = 200
HEIGHT = 320
THICKNESS = 20
DOOR = (120, 220)
WINDOW = (140, 100, 240)  # width, sill, head

# UE centimetres. Shared edges are wall centrelines.
ROOMS = [
    ("ST", "Лифт", (-200, -300, 200, 300)),
    ("AP", "Приёмная", (200, -300, 800, 300)),
    ("CP", "КПП", (800, -300, 1400, 300)),
    ("OF", "Пост дежурного", (600, -900, 1400, -300)),
    ("LK", "Гардероб", (800, 300, 1600, 900)),
    ("TR", "Техкоридор", (1400, -100, 3200, 300)),
    ("PW", "Щитовая", (1600, 300, 2600, 900)),
    ("TX", "Связь", (2000, -900, 3000, -100)),
    ("EV", "К лестнице", (2600, 300, 3200, 900)),
    ("NX", "Шлюз", (3200, -100, 3600, 300)),
]

OPENINGS = {
    "door": [(200, 0), (800, 0), (1400, 0), (3200, 0), (1300, -300),
             (1100, 300), (1600, 600), (2300, 300), (2700, -100), (2900, 300)],
    "window": [(700, -300), (900, -300), (1100, -300)],
    "sealed": [(3600, 0), (3200, 600)],
}

# Solid envelopes only. No imported mesh geometry or animated doors assumed.
PROPS = [
    ("cart", "trolley", (350, 120, 0, 530, 240, 108)),
    ("sign", "board", (370, -289, 90, 570, -274, 230)),
    ("desk", "desk", (820, -510, 0, 1170, -385, 80)),
    ("crt", "monitor", (935, -500, 80, 1005, -430, 155)),
    ("log", "ledger", (1070, -502, 80, 1130, -450, 84)),
    ("clock", "clock", (1060, -889, 168, 1140, -872, 248)),
    ("files", "cabinet", (620, -840, 0, 710, -550, 202)),
    ("row", "lockers", (880, 805, 0, 1510, 880, 215)),
    ("bench", "bench", (1340, 360, 0, 1510, 415, 48)),
    ("board", "switchgear", (1700, 700, 0, 2160, 875, 230)),
    ("cable", "cabinet", (2430, 490, 0, 2560, 855, 230)),
    ("relay", "rack", (2020, -650, 0, 2150, -225, 226)),
    ("print", "teleprinter", (2200, -860, 0, 2450, -740, 126)),
    ("line", "rack", (2780, -875, 0, 2970, -500, 226)),
    ("reader", "reader", (3490, 145, 90, 3589, 205, 165)),
]

POINTS = [
    # ID, name, prop, surface, standing XY, outward face yaw in degrees
    ("P1", "Журнал", "log", (1100, -476, 84), (1100, -610), -90),
    ("P2", "Пломба", "board", (2000, 700, 145), (2000, 570), -90),
    ("P3", "Телетайп", "print", (2300, -740, 120), (2300, -610), 90),
    ("P4", "Считыватель", "reader", (3490, 175, 138), (3370, 175), 180),
]

SPAWN = (0, 0, 90)
P1, P2, P3, P4 = [point[4] for point in POINTS]
ROUTES = [
    ("arrival", "Путь техника", [
        SPAWN[:2], (1300, 0), (1300, -610), P1, (1300, -610), (1300, 0),
        (2300, 0), (2300, 570), P2, (2300, 570), (2300, 0),
        (2700, 0), (2700, -610), P3,
    ]),
    ("return", "Возврат к щиту", [
        P3, (2700, -610), (2700, 100), (2300, 100), (2300, 570), P2,
        (2300, 570), (2300, 100), (3130, 100), (3130, 0), (3370, 0), P4,
    ]),
    ("service", "Обход через гардероб", [(1100, 0), (1100, 600), (2000, 600), P2]),
    ("egress", "Выход к лестнице", [
        P3, (2700, -610), (2700, 190), (2900, 190), (2900, 600), (3100, 600),
    ]),
]

VIEWS = [
    ("axis", (0, 0, 165), (3590, 0, 165)),
    ("post", (900, 0, 165), (970, -430, 135)),
    ("seal", (2300, 435, 165), (2000, 700, 145)),
    ("proof", (2300, -610, 165), (2300, -740, 120)),
]


def edges(bounds):
    x0, y0, x1, y1 = bounds
    for x in range(x0 + MODULE // 2, x1, MODULE):
        yield (x, y0), "X"
        yield (x, y1), "X"
    for y in range(y0 + MODULE // 2, y1, MODULE):
        yield (x0, y), "Y"
        yield (x1, y), "Y"


def build():
    perimeter = dict(edge for _, _, bounds in ROOMS for edge in edges(bounds))
    kinds = {p: kind for kind, points in OPENINGS.items() for p in points}
    if kinds.keys() - perimeter.keys() or len(kinds) != sum(map(len, OPENINGS.values())):
        raise ValueError("Opening is duplicated or not on a module")
    return {
        "units": "cm", "module": MODULE, "height": HEIGHT, "thickness": THICKNESS,
        "door": DOOR, "window": WINDOW, "spawn": SPAWN,
        "rooms": [dict(id=i, name=n, bounds=b) for i, n, b in ROOMS],
        "walls": [dict(center=p, axis=axis, kind=kinds.get(p, "solid"))
                  for p, axis in sorted(perimeter.items())],
        "props": [dict(id=i, kind=k, bounds=b) for i, k, b in PROPS],
        "points": [dict(id=i, name=n, owner=o, target=t, stand=s, yaw=y)
                   for i, n, o, t, s, y in POINTS],
        "routes": [dict(id=i, name=n, points=p) for i, n, p in ROUTES],
        "views": [dict(id=i, eye=e, look=t) for i, e, t in VIEWS],
    }

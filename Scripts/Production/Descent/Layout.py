"""Chapter 01. UE centimetres, +X towards housing, shared edges on wall axes."""
from CheckAnchors import read_spec

MODULE = 200
HEIGHT = 320
THICKNESS = 20
DOOR = (120, 220)
WINDOW = (140, 100, 240)  # width, sill, head
SPAWN = (0, 0, 94)
EYE = 160  # SFVExplorer: standing half-height 88 + BaseEyeHeight 72

ROOMS = [
    ("ST", "Лифт", (-200, -300, 200, 300)),
    ("AP", "Приёмная", (200, -300, 800, 300)),
    ("CP", "КПП", (800, -300, 1400, 300)),
    ("OF", "Пост 04", (600, -900, 1400, -300)),
    ("TR", "Техкоридор 05", (1400, -100, 3200, 300)),
    ("PW", "Щитовая 06", (1600, 300, 2600, 900)),
    ("TX", "Связь 07", (2000, -900, 3000, -100)),
    ("RT", "Возврат 08", (1400, -750, 2000, -450)),
    ("NX", "Шлюз 10", (3200, -100, 3600, 300)),
    ("RM", "Комната 214", (3600, -300, 4240, 300)),
]

# The fork starts inside TR, after the visual portal. It shares the floor with NX.
FORK = (2820, -100, 3600, 300)
PARTITION = [((2800, -50), "Y", 100), ((2800, 100), "Y", 200), ((2800, 250), "Y", 100)]
OPENINGS = {
    "door": [(200, 0), (800, 0), (1300, -300), (1400, 0), (2300, 300),
             (2700, -100), (2000, -600), (1400, -600), (2800, 100), (3200, 0), (3600, 0)],
    "window": [(700, -300), (900, -300), (1100, -300), (1900, 300), (2100, 300)],
    "sealed": [(1100, 300), (1600, 600), (2900, 300)],
}

# Static envelopes, including the accessible control faces. No animated leaves.
PROPS = [
    ("cart", "trolley", (350, 120, 0, 530, 240, 108)),
    ("sign", "board", (370, -289, 90, 570, -274, 230)),
    ("dock", "cradle", (943, -280, 100, 1047, -223, 162)),
    ("tray", "returnBox", (1085, -280, 105, 1199, -226, 173)),
    ("desk", "desk", (868, -887, 0, 1232, -771, 118)),
    ("crt", "monitor", (896, -848, 121, 1038, -789, 207)),
    ("lamp", "lamp", (1076, -858, 119, 1144, -782, 180)),
    ("speaker", "grille", (1735, -90, 93, 1865, -24, 203)),
    ("board", "switchgear", (1990, 479, 0, 2078, 661, 227)),
    ("print", "teleprinter", (2212, -885, 0, 2388, -751, 224)),
    ("line", "selector", (2821, 239, 10, 3059, 289, 230)),
    ("bed", "bed", (3782, -271, 0, 4018, -149, 79)),
    ("table", "desk", (3797, 175, 0, 3983, 271, 101)),
    ("exit", "confirmation", (4194, -92, 70, 4229, 92, 252)),
]

TRAY, POST, POWER, COMMS, LINE, EXIT = (
    (1050, -117), (1002, -669), (2200, 570), (2300, -600), (3000, 100), (4060, 0))
POINTS = [
    ("P1", "Лоток 214", "tray", "Security.ReturnBox", TRAY),
    ("P2", "Ввод питания", "board", "Power.Feeder", POWER),
    ("P3", "Рапорт", "print", "Comms.Reader", COMMS),
    ("P4", "Линия", "line", "Comms.Socket", LINE),
    ("P5", "Подтверждение", "exit", "Housing.Exit", EXIT),
]
ROUTES = [
    ("arrival", "Лифт → связь", [
        SPAWN[:2], (650, 0), (650, 57), (650, 0), (1050, 0), TRAY, (1050, 0),
        (1300, 0), (1300, -600), (1002, -600), POST, (1110, -669), (1110, -600),
        (1300, -600), (1300, 0), (1550, 0), (1550, 100), (1800, 100),
        (2300, 100), (2300, 570), POWER, (2300, 570), (2300, 100),
        (2700, 100), (2700, -600), COMMS,
    ]),
    ("return", "Петля 08 → лоток", [COMMS, (1300, -600), (1300, -117), TRAY]),
    ("housing", "Лоток → комната 214", [
        TRAY, (1300, -117), (1300, 0), (1550, 0), (1550, 100), (2880, 100),
        LINE, (3120, 100), (3120, 0), EXIT,
    ]),
    ("staff", "Сотрудник ↔ динамик", [
        (2880, 180), (2880, 100), (1800, 100), (1800, 40),
        (1800, 100), (2880, 100), (2880, 180),
    ]),
]

# The same tray camera is visited twice. See §4.1 for the world-space targets.
VIEWS = [
    ("axis", SPAWN[:2], (1550, 0, EYE)),
    ("post", (1040, 0), "Security.Lamp"),
    ("seal", TRAY, "Security.ReturnBox"),
    ("dock", TRAY, "Security.Dock"),
    ("monitor", POST, "Security.CCTV"),
    ("lamp", (1110, -669), "Security.Lamp"),
    ("speaker", (1800, 100), "Transit.Speaker"),
    ("proof", COMMS, "Comms.Reader"),
    ("operator", (2880, 100), "Staff.Operator"),
    ("fork", (2700, 100), "Staff.Post"),
    ("home", (3120, 0), "Housing.Exit"),
]


def spans(start, stop, cuts=()):
    for end in (*cuts, stop):
        if start < end <= stop:
            while start < end:
                length = min(MODULE, end-start)
                yield start + length//2, length
                start += length


def edges(bounds):
    x0, y0, x1, y1 = bounds
    for x, length in spans(x0, x1):
        for y in (y0, y1):
            yield (x, y), "X", length
    for x in (x0, x1):
        # Split both sides of 08 identically, keeping its 200 cm portal centred.
        cuts = (-750, -700, -500, -450, -300) if x in (1400, 2000) else ()
        for y, length in spans(y0, y1, cuts):
            yield (x, y), "Y", length


def build():
    perimeter = {edge for _, _, bounds in ROOMS for edge in edges(bounds)}
    perimeter.update(PARTITION)
    kinds = {p: kind for kind, points in OPENINGS.items() for p in points}
    if kinds.keys() - {p for p, _, _ in perimeter} or len(kinds) != sum(map(len, OPENINGS.values())):
        raise ValueError("Opening is duplicated or not on a module")
    anchors = read_spec()
    return {
        "units": "cm", "module": MODULE, "height": HEIGHT, "thickness": THICKNESS,
        "door": DOOR, "window": WINDOW, "spawn": SPAWN, "fork": FORK,
        "rooms": [dict(id=i, name=n, bounds=b) for i, n, b in ROOMS],
        "walls": [dict(center=p, axis=axis, length=length, kind=kinds.get(p, "solid"))
                  for p, axis, length in sorted(perimeter)],
        "props": [dict(id=i, kind=k, bounds=b) for i, k, b in PROPS],
        "anchors": [dict(id=i, target=a[:3], yaw=a[3]) for i, a in anchors.items()],
        "points": [dict(id=i, name=n, owner=o, anchor="Ch01."+key, stand=s,
                        target=anchors["Ch01."+key][:3], yaw=anchors["Ch01."+key][3])
                   for i, n, o, key, s in POINTS],
        "routes": [dict(id=i, name=n, points=p) for i, n, p in ROUTES],
        "views": [dict(id=i, eye=(*e, EYE), look=anchors["Ch01."+t][:3] if isinstance(t, str) else t)
                  for i, e, t in VIEWS],
    }

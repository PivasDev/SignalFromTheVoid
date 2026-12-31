"""Print sheet. The plan uses the same unrotated XY frame as the collision checks."""
from xml.etree.ElementTree import Element, SubElement, indent, tostring

INK = "#edf1e8"
DIM = "#a0bbc0"
BG = "#101d24"
RULE = "#3a535d"
BRASS = "#ffd187"
ICE = "#8fdcf6"
MINT = "#92dbb6"
ROSE = "#f69a83"
SCALE = .30


def xy(x, y):
    return round(120 + x*SCALE, 2), round(525 + y*SCALE, 2)


def sheet(data):
    svg = Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 1820 1010",
                  width="1820", height="1010", role="img",
                  attrib={"font-family": "Segoe UI, Arial, sans-serif"})
    SubElement(svg, "title").text = "Спуск • Маршрут от лифта до комнаты 214"
    SubElement(svg, "desc").text = (
        "Лифт слева. Пост и связь соединены петлёй 08. Щитовая внизу. "
        "Справа через шлюз 10 игрок попадает в комнату 214.")

    def draw(tag, **attrs):
        return SubElement(svg, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})

    def label(x, y, value, size=17, color=INK, weight=500, anchor="start", **attrs):
        draw("text", x=x, y=y, font_size=size, fill=color, font_weight=weight,
             text_anchor=anchor, **attrs).text = value

    def line(x1, y1, x2, y2, color=RULE, width=1, **attrs):
        draw("line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=width, **attrs)

    def rect(x, y, w, h, fill, **attrs):
        draw("rect", x=x, y=y, width=round(w, 2), height=round(h, 2), fill=fill, **attrs)

    def badge(x, y, value, color):
        rect(x-18, y-13, 36, 26, color, rx=5, stroke=BG, stroke_width=2)
        label(x, y+5, value, 15, BG, 700, "middle")

    rect(0, 0, 1820, 1010, BG)
    rect(44, 40, 6, 71, BRASS)
    label(73, 56, "SIGNAL FROM THE VOID     /     ОКРУЖЕНИЕ", 15, BRASS, 700, letter_spacing=2)
    label(71, 108, "Спуск   /   От лифта до комнаты 214", 43, INK, 650)
    label(1390, 63, "ПЛАН УРОВНЯ     01", 17, DIM, 650, "end", letter_spacing=2)
    label(1390, 102, "Глава 01   /   B01–B11", 20, INK, 500, "end")
    line(44, 143, 1776, 143)
    line(1434, 40, 1434, 966)
    for x in range(-200, 4241, 200):
        line(xy(x, 0)[0], 177, xy(x, 0)[0], 868, "#1b3039")
    for y in range(-900, 901, 200):
        line(54, xy(0, y)[1], 1396, xy(0, y)[1], "#1b3039")
    for r in data["rooms"]:
        a, b, c, d = r["bounds"]
        color = "#223940" if r["id"] in ("ST", "AP", "CP", "TR", "NX") else "#28343b"
        rect(*xy(a, b), (c-a)*SCALE, (d-b)*SCALE, color)
    for p in data["props"]:
        a, b, _, c, d, _ = p["bounds"]
        rect(*xy(a, b), (c-a)*SCALE, (d-b)*SCALE, "#40545b", stroke="#72919a")

    for w in data["walls"]:
        x, y = w["center"]

        def edge(a, b, color=INK, thickness=7):
            if w["axis"] == "X":
                line(*xy(x+a, y), *xy(x+b, y), color, thickness)
            else:
                line(*xy(x, y+a), *xy(x, y+b), color, thickness)

        half = w["length"] / 2
        if w["kind"] == "solid":
            edge(-half, half)
        else:
            gap = data["window" if w["kind"] == "window" else "door"][0] // 2
            edge(-half, -gap)
            edge(gap, half)
            if w["kind"] == "sealed":
                edge(-gap, gap, ROSE, 10)
            elif w["kind"] == "window":
                edge(-gap, gap, ICE, 3)
            else:
                edge(-gap, gap, "#526b70", 1)

    styles = {
        "arrival": (BRASS, "none"), "return": (ICE, "11 7"),
        "housing": (MINT, "12 6"), "staff": (ROSE, "3 6"),
    }
    for r in data["routes"]:
        color, dash = styles[r["id"]]
        path = [xy(*p) for p in r["points"]]
        # Distinguish the staff walk on the shared corridor centreline.
        if r["id"] == "staff":
            path = [(x, y+7 if y == xy(0, 100)[1] else y) for x, y in path]
        # Join retraced spans only once to keep each dash pattern readable.
        seen = set()
        for a, b in zip(path, path[1:]):
            span = frozenset((a, b))
            if span in seen:
                continue
            seen.add(span)
            line(*a, *b, color, 4, stroke_dasharray=dash)
    sx, sy = xy(*data["spawn"][:2])
    draw("circle", cx=sx, cy=sy, r=8, fill=BRASS, stroke=BG, stroke_width=2)
    draw("path", d=f"M{sx+15} {sy-9}l14 9-14 9Z", fill=BRASS)

    # Place labels in the spare floor area. Positions are in sheet pixels.
    labels = {"ST": (120, 487), "AP": (270, 487), "CP": (450, 589),
              "OF": (407, 392), "RT": (630, 333), "TR": (687, 595),
              "PW": (800, 766), "TX": (844, 430), "NX": (1140, 591), "RM": (1296, 500)}
    for room in data["rooms"]:
        label(*labels[room["id"]], room["name"], 17, INK, 600, "middle")
    for point in data["points"]:
        x, y = xy(*point["target"][:2])
        u, v = xy(*point["stand"])
        line(x, y, u, v, INK, 1.5, stroke_dasharray="3 3")
        draw("circle", cx=u, cy=v, r=6, fill=BG, stroke=INK, stroke_width=2)
        badge(x, y, point["id"], INK)

    # Callouts and dimensions away from the traversable area.
    label(60, 249, "ОТМЕТКА ПОЛА", 15, DIM, 650, letter_spacing=1.4)
    label(59, 290, "± 0,00 м", 31, INK, 600)
    label(60, 323, "Капсула R34 см", 17, DIM)
    label(60, 351, "Полувысота 88 / 56 см", 17, INK)
    for x, y, anchor in [(450, 650, "middle"), (570, 711, "end"), (990, 650, "middle")]:
        label(x, y, "Служебная", 15, ROSE, 600, anchor)
    label(1075, 396, "Развилка", 17, ROSE, 600)
    line(1075, 408, 1075, 470, ROSE)
    line(1075, 470, 970, 490, ROSE)
    label(60, 739, "ТИПОВАЯ СЕКЦИЯ", 15, DIM, 650, letter_spacing=1.4)
    label(60, 776, "200 × 20 × 320 см", 23, INK, 600)
    label(60, 813, "Проём   120 × 220 см", 17, DIM)
    line(44, 889, 1396, 889)
    for i in range(5):
        rect(60+60*i, 920, 60, 8, INK if i%2 == 0 else RULE)
    for i in (0, 2, 5):
        label(60+60*i, 956, str(2*i) + (" м" if i == 5 else ""), 16, DIM)
    label(561, 941, "Габарит по осям   44,4 × 18 м", 19, INK, 600)
    label(1389, 941, "UE    /    +X  →       +Y  ↓       Z  вверх", 17, DIM, 600, "end")

    label(1471, 71, "СЦЕНАРИЙ", 15, BRASS, 700, letter_spacing=2)
    label(1471, 109, "1  →  2  →  3  →  1  →  4  →  5", 19, INK, 650)
    notes = {
        "P1": "B03 и B08 · один ракурс", "P2": "B06 · питание связи",
        "P3": "B07 · пропуск уже сдан", "P4": "B09 · рапорт или вызов",
        "P5": "B11 · заявка закрыта",
    }
    for index, p in enumerate(data["points"]):
        y = 176 + 71*index
        badge(1489, y, p["id"], INK)
        label(1525, y+6, p["name"], 19, INK, 650)
        label(1525, y+34, notes[p["id"]], 16, DIM)
    line(1471, 514, 1776, 514)
    label(1471, 554, "МАРШРУТЫ", 15, BRASS, 700, letter_spacing=2)
    for index, r in enumerate(data["routes"]):
        y = 598+42*index
        color, dash = styles[r["id"]]
        line(1471, y, 1532, y, color, 4.5, stroke_dasharray=dash)
        label(1553, y+6, r["name"], 17)
    line(1471, 762, 1776, 762)
    for index, name in enumerate(["Позиция игрока", "Остекление", "Служебная дверь", "Оборудование"]):
        y = 804 + 43*index
        if not index:
            draw("circle", cx=1501, cy=y, r=6, fill=BG, stroke=INK, stroke_width=2)
        elif index == 3:
            rect(1481, y-8, 40, 16, "#40545b", stroke="#72919a")
        else:
            line(1481, y, 1521, y, ICE if index == 1 else ROSE, 3 if index == 1 else 10)
        label(1553, y+6, name, 17)

    indent(svg)
    return tostring(svg, encoding="unicode") + "\n"

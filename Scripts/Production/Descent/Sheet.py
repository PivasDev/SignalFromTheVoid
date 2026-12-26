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
SCALE = .35


def xy(x, y):
    return round(130 + x*SCALE, 2), round(525 + y*SCALE, 2)


def sheet(data):
    svg = Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 1820 1010",
                  width="1820", height="1010", role="img",
                  attrib={"font-family": "Segoe UI, Arial, sans-serif"})
    SubElement(svg, "title").text = "Спуск • План прибытия и возврата к щиту"
    SubElement(svg, "desc").text = (
        "Лифт слева. Пост дежурного и связь сверху, гардероб, щитовая и выход к лестнице "
        "снизу. В шлюзе справа маршрут заканчивается у считывателя.")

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
    label(71, 108, "Спуск   /   Узел прибытия", 43, INK, 650)
    label(1390, 63, "ПЛАН УРОВНЯ     01", 17, DIM, 650, "end", letter_spacing=2)
    label(1390, 102, "Предложение для проверки в UE", 20, INK, 500, "end")
    line(44, 143, 1776, 143)
    line(1434, 40, 1434, 966)
    for x in range(-200, 3601, 200):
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

        half = data["module"] // 2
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
        "service": (MINT, "3 6"), "egress": (ROSE, "12 5 3 5"),
    }
    for r in data["routes"]:
        color, dash = styles[r["id"]]
        # Separate coincident traces by 8 px on the sheet, keeping the control
        # points fixed. The exported centimetre polylines are never offset.
        path = [xy(*p) for p in r["points"]]
        if r["id"] == "return":
            path[1] = path[1][0]+8, path[1][1]
            path[2] = path[2][0]+8, path[2][1]
            for index in (3, 4, 6, 7):
                path[index] = path[index][0]+8, path[index][1]
            for index in (4, 6):
                path[index] = path[index][0], path[index][1]-8
            path.insert(6, (path[5][0], path[5][1]-8))
            path.insert(5, (path[5][0], path[5][1]-8))
        if r["id"] == "egress":
            path[1] = path[1][0]-8, path[1][1]+9
            path[2] = path[2][0]-8, path[2][1]
            path.insert(1, (path[0][0], path[0][1]+9))
        if r["id"] == "arrival":
            path[-2] = path[-2][0], path[-2][1]-9
            path.insert(-1, (path[-1][0], path[-1][1]-9))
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
    labels = {"ST": (130, 478), "AP": (305, 478), "CP": (515, 478),
              "OF": (484, 267), "LK": (561, 781), "TR": (740, 600),
              "PW": (822, 678), "TX": (986, 398), "EV": (1144, 787), "NX": (1320, 614)}
    for room in data["rooms"]:
        label(*labels[room["id"]], room["name"], 18, INK, 600, "middle")
    for point in data["points"]:
        x, y = xy(*point["target"][:2])
        u, v = xy(*point["stand"])
        line(x, y, u, v, INK, 1.5, stroke_dasharray="3 3")
        draw("circle", cx=u, cy=v, r=6, fill=BG, stroke=INK, stroke_width=2)
        badge(x, y, point["id"], INK)

    # Callouts and dimensions away from the traversable area.
    label(60, 249, "ОТМЕТКА ПОЛА", 15, DIM, 650, letter_spacing=1.4)
    label(59, 290, "± 0,00 м", 31, INK, 600)
    label(60, 323, "Ось взгляда от лифта", 17, DIM)
    label(60, 351, "до затвора  35,9 м", 17, INK)
    label(1280, 441, "В сектор", 17, ROSE, 600)
    line(1320, 453, 1390, 453, ROSE)
    line(1390, 453, 1390, 491, ROSE)
    label(60, 739, "МОДУЛЬ СТЕНЫ", 15, DIM, 650, letter_spacing=1.4)
    label(60, 776, "200 × 20 × 320 см", 23, INK, 600)
    label(60, 813, "Проём   120 × 220 см", 17, DIM)
    line(44, 889, 1396, 889)
    for i in range(5):
        rect(60+70*i, 920, 70, 8, INK if i%2 == 0 else RULE)
    for i in (0, 2, 5):
        label(60+70*i, 956, str(2*i) + (" м" if i == 5 else ""), 16, DIM)
    label(561, 941, "Габарит по осям   38 × 18 м", 19, INK, 600)
    label(1389, 941, "UE    /    +X  →       +Y  ↓       Z  вверх", 17, DIM, 600, "end")

    label(1471, 71, "СЦЕНАРИЙ", 15, BRASS, 700, letter_spacing=2)
    label(1471, 109, "1   →   2   →   3   →   2   →   4", 19, INK, 650)
    notes = {
        "P1": "Время начала смены", "P2": "Сверка после передачи",
        "P3": "Ответ раньше записи", "P4": "Граница участка",
    }
    for index, p in enumerate(data["points"]):
        y = 192 + 83*index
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
    for index, name in enumerate(["Позиция игрока", "Стекло поста", "Закрытая дверь", "Оборудование"]):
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

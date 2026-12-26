"""Descent study props. Dimensions in cm, local front -Y, floor Z=0."""
from math import cos, pi, sin
from mathutils import Matrix

from Geometry import Part


def trolley(p, w, d, h):
    # Rubber running surfaces, forks, brakes, two wire ends and a removable crate.
    for x in (-69, 69):
        for y in (16, d-16):
            p.rod((x, y-4, 11), (x, y+4, 11), 11, 'Gasket', 24)
            p.rod((x, y-4.4, 11), (x, y+4.4, 11), 6.5, 'Enamel', 16)
            p.rod((x, y-7, 11), (x, y+7, 11), 2.6, 'Zinc')
            for a in (-5.5, 5.5):
                p.box((x, y+a, 17), (6, 1.5, 17), 'Zinc', .5)
            p.box((x, y, 25), (13, 14, 2), 'Zinc')
    p.box((0, d/2, 29), (w, d, 6), 'Enamel', 1.5)
    p.box((0, d/2, 32), (w-4, d-4, 2), 'Gasket', .9)
    for x in (-84, 84):
        for y in (6, d-6):
            p.rod((x, y, 31), (x, y, h-2), 2, 'Zinc')
        for z in (54, 81, h-2):
            p.rod((x, 5, z), (x, d-5, z), 2, 'Zinc')
        p.rod((x, 27, h-2.5), (x, d-27, h-2.5), 2.5, 'Gasket')
        for y in range(20, 110, 16):
            p.rod((x, y, 32), (x, y, 81), .62, 'Enamel', 8)
    p.box((24, 61, 56), (96, 92, 46), 'Enamel', 2)
    p.box((24, 61, 79), (98, 94, 6), 'Bakelite', 1)
    for x in (-12, 60):
        p.box((x, 61, 82.6), (5, 93, 1.2), 'Zinc')
        p.box((x, 14, 58), (5, 2.5, 50), 'Zinc')
        p.box((x, 12, 73), (8, 2, 12), 'Oxide', .7)
    p.box((24, 14, 59), (32, 2.5, 14), 'Marker', .5)
    for x in (18, 26, 34):
        p.box((x, 12.6, 59), (3, .5, 11), 'Gasket', angle=.32, axis='Y')
    # Cable spool viewed end-on from the landing.
    for y in (24, 87):
        p.rod((-53, y, 58), (-53, y+4, 58), 25, 'Oxide', 24)
    p.rod((-53, 22, 58), (-53, 93, 58), 9, 'Zinc')
    p.rod((-53, 21, 58), (-53, 94, 58), 5, 'Gasket')
    for y in range(28, 86, 5):
        p.rod((-53, y, 58), (-53, y+4.6, 58), 21, 'Gasket', 20)


def arrivals(p, w, d, h):
    p.box((0, 9, h/2), (w, 12, h), 'Enamel', 2)
    p.box((0, 3, 114), (w-10, 3, 39), 'Marker', 1)
    # Large directional chevrons. Small paper slips are intentionally unlettered.
    for x in (-78, -58, -38):
        for side in (-1, 1):
            p.box((x, 1, 114+side*6), (17, 1, 5), 'Bakelite', angle=side*.8, axis='Y')
    for i in range(5):
        x = -76 + 38*i
        p.box((x, 2.6, 51), (33, 1, 70), 'Gasket')
        p.box((x, 1.9, 56), (30, 1, 56), 'Marker', angle=.035 if i == 2 else 0, axis='Y')
        p.box((x, 1, 83), (12, 1, 5), 'Zinc')
        for j in range(5):
            p.box((x, 1.2, 71-8*j), (23, .5, 1), 'Oxide' if j == i else 'Enamel')
    p.box((0, 4, 11), (w-6, 7, 4), 'Zinc')


def desk(p, w, d, h):
    p.box((0, d/2, h-3), (w, d, 6), 'Bakelite', 1.4)
    p.box((0, d/2, h-5), (w, d, 1.2), 'Zinc')
    p.box((0, d-14, 46), (w-18, 5, 56), 'Enamel', .8)
    for side in (-1, 1):
        x = side*(w/2-48)
        p.box((x, 65, 5), (68, 95, 10), 'Gasket', .8)
        p.box((x, 65, 42), (76, 103, 64), 'Enamel', 1)
        for z in (21, 42, 63):
            p.box((x, 12, z), (70, 4, 19), 'Enamel', .6)
            p.box((x, 9, z+2), (23, 2, 5), 'Zinc')
            p.box((x, 8, z+1), (18, 1, 3), 'Gasket')
    for i in range(6):
        p.box((0, d-17, 35+i*5), (100, 1.6, 2.2), 'Gasket')
    p.box((0, 52, 70), (110, 84, 8), 'Enamel', 1)
    p.box((0, 8, 69.5), (38, 5, 3), 'Zinc', .6)


def monitor(p, w, d, h):
    p.box((0, 35, 3), (58, 54, 6), 'Gasket', 1)
    p.box((0, 34, 9), (51, 48, 9), 'Zinc', 1.6)
    p.box((0, 41, 42), (63, 58, 60), 'Enamel', 6)
    p.box((0, 12, 43), (w, 19, 64), 'Enamel', 4)
    p.box((0, 3.5, 49), (59, 6, 44), 'Gasket', 2.5)
    p.box((0, 2, 49), (54, 3, 39), 'Bakelite', 1.4)
    for i in range(11):
        p.box((-23+i*4.6, .42, 49), (.12, .12, 34), 'Enamel')
    for i in range(9):
        p.box((0, .42, 33+i*4), (47, .12, .12), 'Enamel')
    # A single swept trace with asymmetric pulses, repeat marks and cursor.
    trace = [(-24, 48), (-18, 48), (-16, 46), (-14, 61), (-12, 39),
             (-10, 49), (-8, 48), (-2, 48), (1, 57), (4, 45), (8, 48),
             (12, 48), (14, 51), (19, 48), (23, 48)]
    for a, b in zip(trace, trace[1:]):
        p.rod((a[0], .27, a[1]), (b[0], .27, b[1]), .25, 'Screen', 8)
    for x in (-22, -18, -14, 0, 4):
        p.box((x, .2, 64), (2.7, .25, 1.1), 'Screen')
    p.box((23, .2, 48), (.65, .25, 4), 'Screen')
    for x in (-23, -12, 15, 25):
        p.rod((x, 5, 20), (x, 0, 20), 3, 'Bakelite', 16)
        p.box((x, .1, 21.5), (.6, .2, 2), 'Marker')
    p.rod((3, 4, 20), (3, 1, 20), 1.2, 'Amber')
    for i in range(12):
        p.box((0, 29+i*2.8, 72.1), (43, 1.1, .35), 'Gasket')


def ledger(p, w, d, h):
    p.box((0, d/2, .4), (w, d, .8), 'Oxide', .3)
    for side in (-1, 1):
        x = side*14.5
        p.box((x, 26, 2.1), (28, 48, 2.7), 'Marker', .45)
        for y in (4.5, 47.5):
            p.box((x, y, 3.49), (24, .12, .06), 'Oxide')
        for column in (-12, -6, 7, 12):
            p.box((x+column, 26, 3.49), (.09, 43, .06), 'Enamel')
        for i in range(10):
            y = 8.5+i*4
            p.box((x, y, 3.49), (24, .07, .06), 'Enamel')
            if i < 4 and side > 0:
                continue
            for j, length in enumerate((3, 5+i%5, 2.5)):
                p.box((x+(-9, .4, 9)[j], y+1.7, 3.51), (length, .31, .05),
                      'Bakelite', angle=.03*(i%4), axis='Z')
        p.box((x, 45.8, 3.5), (19, 1.4, .1), 'Oxide')
    p.rod((0, 1, 3.4), (0, 51, 3.4), .55, 'Bakelite')
    p.rod((5, 7, 3.65), (21, 13, 3.65), .34, 'Bakelite')
    p.rod((21, 13, 3.65), (23, 13.75, 3.65), .34, 'Zinc', end_radius=.05)
    p.rod((7, 7.75, 3.65), (7.8, 8.05, 3.65), .35, 'Copper')


def clock(p, w, d, h):
    p.rod((0, d, 40), (0, 3, 40), 40, 'Gasket', 64)
    p.rod((0, 3, 40), (0, 2.5, 40), 36, 'Marker', 64)
    for index in range(60):
        a = index*pi/30
        major = not index % 5
        r = 29 if major else 32
        p.box((r*sin(a), 2.2, 40+r*cos(a)), (1.6 if major else .6, .4, 8 if major else 2),
              'Bakelite', angle=a, axis='Y')
    for a, length, y in ((-1.82, 17, 1.55), (-.7, 26, 1), (.53, 29, .5)):
        p.box((length/2*sin(a), y, 40+length/2*cos(a)),
              (.7 if y < 1 else 2.1, .42, length), 'Oxide' if y < 1 else 'Gasket',
              angle=a, axis='Y')
    p.rod((0, 3, 40), (0, 0, 40), 2.5, 'Oxide', 16)


def cabinet(p, w, d, h, *, count=4, rack=False):
    p.box((0, d/2, 6), (w-6, d-16, 12), 'Gasket')
    p.box((0, d/2+4, h/2+5), (w, d-8, h-10), 'Enamel', 1.2)
    width = w / count
    for i in range(count):
        x = (i-(count-1)/2)*width
        p.box((x, 6, h/2+6), (width-2.5, 5, h-16), 'Gasket' if rack else 'Enamel', .8)
        if rack:
            for j in range(7):
                z = 28+j*27
                p.box((x, 3, z), (width-9, 3, 24), 'Enamel')
                if (i+j) % 3:
                    for k in range(8):
                        u = x+(k-3.5)*6
                        p.box((u, 1.25, z), (4, 1, 16), 'Bakelite')
                        p.box((u, .5, z+5), (2, .75, 2),
                              'Amber' if (i+j+k) % 9 == 3 else 'Marker')
                else:
                    p.box((x, 1, z), (width-18, 1.5, 6), 'Gasket')
                    for k in (-1, 1):
                        p.box((x+k*17, .5, z+7), (10, .6, 4), 'Marker')
        else:
            for j in range(5):
                p.box((x, 3, h-18-j*5), (width*.62, 1.4, 2.4), 'Gasket')
            p.box((x, 2.5, h-55), (27, 2.5, 11), 'Zinc')
            p.box((x, 1.1, h-55), (23, 1, 8), 'Marker')
            u = x+.28*width
            p.box((u, 2, 105), (4, 4, 22), 'Bakelite', .7)
            p.rod((u, 4, 83), (u, .5, 83), 2.5, 'Zinc')
            p.box((u, .3, 83), (.85, .45, 3), 'Gasket')
            if i == 2:
                p.rod((u, 1, 82), (u-5, 1, 66), .55, 'Copper')
                p.box((u-5, 1, 63), (6, 1.2, 9), 'Oxide', angle=.21, axis='Y')


def lockers(p, w, d, h):
    cabinet(p, w, d, h, count=10)


def equipment(p, w, d, h):
    cabinet(p, w, d, h, count=5, rack=True)


def bench(p, w, d, h):
    for x in (-64, 64):
        for y in (7, d-7):
            p.box((x, y, 21), (5, 5, 42), 'Enamel', .6)
        p.box((x, d/2, 42), (7, d, 4), 'Zinc')
    p.box((0, d/2, 17), (132, 5, 6), 'Enamel', .6)
    for i in range(4):
        p.box((0, d*(i+.5)/4, 46), (w, d/4-1, 4), 'Bakelite', .8)


def teleprinter(p, w, d, h):
    # The operator faces the rollers. The top sheet reaches P3 at local X=-25.
    for x in (-99, 99):
        p.box((x, 60, 34), (38, 90, 68), 'Enamel', 2)
        p.box((x, 60, 4), (42, 96, 8), 'Gasket')
        for i in range(6):
            p.box((x, 14, 14+i*4), (27, 3, 2), 'Gasket')
    p.box((0, d/2, 70), (w, d, 6), 'Bakelite', 1.6)
    p.box((-25, 50, 80), (121, 94, 14), 'Enamel', 2)
    p.box((-25, 61, 94), (117, 68, 30), 'Enamel', 4)
    p.box((-25, 17, 87), (88, 25, 4), 'Gasket', .8, angle=.16)
    for row in range(4):
        for col in range(13):
            x = -25+(col-6)*6+(row%2)*2
            y, z = 8+row*5, 88+row*.82
            p.rod((x, y, z-2), (x, y, z+1), 2, 'Bakelite', 8)
            p.rod((x, y, z+1), (x, y, z+1.4), 1.65,
                  'Oxide' if col in (0, 12) else 'Marker', 8)
    for x in (-74, 24):
        p.box((x, 26, 107), (18, 46, 35), 'Enamel', 2.4)
        p.box((x, 2.5, 107), (13, 2, 21), 'Gasket', .8)
        for z in (100, 109, 116):
            p.rod((x, 2, z), (x, 0, z), 2.4, 'Amber' if z == 109 else 'Oxide')
        p.rod((x, 9, 118), (x-14 if x < 0 else x+14, 9, 118), 6, 'Bakelite', 20)
    p.rod((-69, 9, 118), (19, 9, 118), 7, 'Gasket', 24)
    p.rod((-69, 9, 100), (19, 9, 100), 4, 'Zinc', 24)
    p.box((-25, 1.2, 110), (62, .55, 31), 'Marker', .19)
    p.box((-25, 1.1, 120), (62, 2.2, 1.7), 'Oxide')
    for side in (-1, 1):
        x = -25+side*28
        for i in range(11):
            p.rod((x, 1, 97+i*2.6), (x, .75, 97+i*2.6), .66, 'Bakelite', 8)
    for i in range(5):
        for j in range(6):
            x = -46 + j*8
            p.box((x, .8, 98+i*4.5), (2+(i+2*j)%5, .35, .86), 'Gasket')
    p.box((-25, 5, 125.5), (62, 9, 1), 'Marker', .3)
    # Take-up reel, spare paper and small selector panel on the right.
    for z in (74, 88):
        p.rod((78, 67, z), (78, 67, z+1.5), 30, 'Enamel', 32)
    p.rod((78, 67, 75), (78, 67, 88), 24, 'Marker', 32)
    p.rod((78, 67, 89), (78, 67, 94), 7, 'Zinc')
    p.box((78, 18, 77), (76, 26, 8), 'Enamel', 1.6)
    for x in (52, 70, 88, 106):
        p.rod((x, 18, 81), (x, 18, 88), 5, 'Bakelite', 16)
        p.box((x+2, 18, 88), (4, 1, .4), 'Marker')


def reader(p, w, d, h):
    p.box((0, d-3, h/2), (w, 6, h), 'Enamel', 1.4)
    p.box((0, d/2, 38), (28, d-17, 35), 'Gasket', 2)
    p.box((0, 11, 38), (51, 21, 59), 'Enamel', 3)
    p.box((0, 2, 48), (39, 3, 12), 'Zinc', 1)
    p.box((0, .5, 48), (32, 1, 6), 'Bakelite')
    p.box((0, .3, 48), (26, .6, 1.5), 'Gasket')
    p.rod((-12, 2, 23), (-12, 0, 23), 4, 'Oxide', 16)
    p.box((8, 1, 23), (16, 2, 7), 'Marker')


# Heading in quarter turns around Blender Z. The reflected UE +Y is Blender -Y.
CATALOG = {
    'cart': (trolley, 2), 'sign': (arrivals, 0), 'desk': (desk, 2),
    'crt': (monitor, 0), 'log': (ledger, 2), 'clock': (clock, 0),
    'files': (cabinet, 1), 'row': (lockers, 2), 'bench': (bench, 2),
    'cable': (cabinet, -1), 'relay': (equipment, 1), 'line': (equipment, -1),
    'print': (teleprinter, 0), 'reader': (reader, -1),
}


def furnish(plan):
    objects = []
    for item in plan['props']:
        key = item['id']
        if key == 'board':
            continue
        x0, y0, z0, x1, y1, z1 = item['bounds']
        builder, turns = CATALOG[key]
        w, d = x1-x0, y1-y0
        if turns % 2:
            w, d = d, w
        part = Part('Study_' + key)
        builder(part, w, d, z1-z0)
        obj = part.finish()
        obj.data.transform(Matrix.Translation(((x0+x1)/2, -(y0+y1)/2, z0)) @
                           Matrix.Rotation(turns*pi/2, 4, 'Z') @
                           Matrix.Translation((0, -d/2, 0)))
        obj.data.update()
        objects.append(obj)
    return objects

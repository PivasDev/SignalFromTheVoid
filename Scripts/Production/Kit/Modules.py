"""Two-metre bays. Posts at every node close corners and T junctions once."""
from math import pi, sin, cos
from Geometry import Part


def paint(p, y, w, lo=0, hi=320, post=False):
    # The two stripes are flush bands, so the surface has no overlapping overlay.
    bands = [(0, 12, 'Gasket'), (12, 105, 'Sage'), (105, 107, 'Marker'),
             (107, 112, 'Sage'), (112, 114, 'Marker'), (114, 115, 'Sage'),
             (115, 320, 'Limewash')]
    for bottom, top, mat in bands:
        a, b = max(bottom, lo), min(top, hi)
        if b > a:
            p.box((0, y, (a+b)/2), (20, w, b-a), mat)
    if not post and lo == 0:
        for side in [-1, 1]:
            p.box((10.18*side, y, 11.8), (.52, w-.08, .85), 'Gasket', .12)


def wall(kind):
    p = Part("SM_" + kind)
    if kind in ('Pier', 'Wall'):
        w = 20 if kind == 'Pier' else 180
        paint(p, 0, w, post=kind == 'Pier')
        p.hull((0, 0, 160), (20, w, 320))
        return p
    glazed = kind == 'Window'
    gap, sill, head = (70, 100, 240) if glazed else (60, 0, 220)
    rail = 5
    for s in (-1, 1):
        span = 90-gap-rail
        paint(p, (90-span/2)*s, span)
        p.box((0, (gap+rail/2)*s, (head+sill)/2), (23, rail, head-sill), 'Enamel', .46)
        p.hull((0, (90+gap)/2*s, 160), (23, 90-gap, 320))
        for t in (-1, 1):
            p.box((11.54*t, (gap+1.6)*s, (head+sill)/2),
                  (.36, .86, head-sill-.65), 'Zinc', .10)
            for z in (sill+12, head-12):
                p.rod((11.4*t, (gap+3.5)*s, z), (11.84*t, (gap+3.5)*s, z), .63, sides=6)
    p.box((0, 0, head+2.5), (23, gap*2+10, 5), 'Enamel', .45)
    paint(p, 0, gap*2+10, head+5)
    p.hull((0, 0, (320+head)/2), (23, gap*2, 320-head))
    if glazed:
        p.box((0, 0, sill-2.5), (30, 2*gap+10, 5), 'Enamel', .6)
        paint(p, 0, 2*gap+10, 0, sill-5)
        p.hull((0, 0, sill/2), (20, gap*2, sill))
        p.box((0, 0, 170), (1.2, 140, 140), 'Glazing')
        for sign in (-1, 1):
            for z in (101, 239):
                p.box((1.15*sign, 0, z), (1.1, 140, 2), 'Gasket', .2)
            for side in (-69, 69):
                p.box((1.15*sign, side, 170), (1.1, 2, 136), 'Gasket', .2)
    return p


def door(heavy):
    # Hinge pin is at the origin, local Y grows from hinge to latch.
    p = Part('SM_Bulkhead' if heavy else 'SM_ServiceDoor')
    d = 4 if heavy else 2.5
    p.box((0, 59.5, 110), (2*d, 119, 218), 'Enamel', .84)
    p.hull((0, 59.5, 110), (2*d, 119, 218))
    for z in (22, 110, 198):
        p.rod((0, 0, z-8), (0, 0, z+8), 2, sides=14)
        p.rod((0, 0, z-6), (0, 0, z+6), 2.5, 'Gasket')
    for t in (-1, 1):
        p.box((t*(d+.35), 59.5, 18), (.9, 111, 26), 'Zinc', .26)
        for y in (8, 111):
            p.rod((d*t, y, 19), ((d+1)*t, y, 19), .73, sides=6)
        if heavy:
            for z in (48, 155, 196):
                p.box((t*(d+1), 59.5, z), (3, 110, 7), 'Zinc', .8)
            p.rod((t*d, 60, 108), (t*(d+9), 60, 108), 6.5, 'Gasket', 16)
            x = t*(d+9)
            for i in range(24):
                a, b = i*pi/12, (i+1)*pi/12
                q = (x, 60+24*cos(a), 108+24*sin(a))
                r = (x, 60+24*cos(b), 108+24*sin(b))
                p.rod(q, r, 1.92, 'Oxide', 8)
                if not i % 6:
                    p.rod((x, 60, 108), q, 1.68, 'Oxide', 8)
            p.rod((x, 60, 108), (x+2*t, 60, 108), 4.5, sides=6)
        else:
            p.box(((d+.45)*t, 107, 105), (1.2, 9, 27), 'Gasket', .45)
            for z in (96, 114):
                p.rod((d*t, 107, z), ((d+8)*t, 107, z), 1.4)
            p.rod(((d+8)*t, 107, 95), ((d+8)*t, 107, 115), 1.8, 'Bakelite')
    return p


def tray():
    p = Part('SM_CableTray')
    for s in (-1, 1):
        p.box((0, s*19.5, 0), (200, 1, 9), 'Zinc', .22)
        p.box((0, s*18.2, 4.6), (200, 3.6, .8), 'Zinc', .22)
    for x in range(-90, 100, 20):
        p.box((x, 0, -4), (4, 38, 1), 'Zinc', .22)
    for i in range(6):
        y = (i-2.5)*5.7
        p.rod((-100, y, -.72), (100, y, -.72), 2.63, 'Gasket' if i else 'Marker')
    for x in (-67, 67):
        p.box((x, 0, -6), (5, 50, 3), 'Zinc', .35)
        for s in (-1, 1):
            p.rod((x, 23*s, -9), (x, 23*s, 30), .82, sides=8)
            p.rod((x, 23*s, -9), (x, 23*s, -7.5), 1.67, sides=6)
            p.box((x, 23*s, 29), (7, 7, 2), 'Zinc', .3)
    p.hull((0, 0, -1), (200, 40, 13))
    return p


def pipe():
    p = Part('SM_FlangedPipe')
    p.rod((-96, 0, 0), (96, 0, 0), 8.2, 'Enamel', 24)
    for s in (-1, 1):
        p.rod((90*s, 0, 0), (96*s, 0, 0), 8.6, 'Zinc', 24, 10.2)
        p.rod((96*s, 0, 0), (99.6*s, 0, 0), 14, 'Zinc', 24)
        p.rod((99.6*s, 0, 0), (100*s, 0, 0), 13.6, 'Gasket', 24)
        for i in range(8):
            y, z = 11.8*cos(i*pi/4), 11.8*sin(i*pi/4)
            p.rod((94*s, y, z), (96*s, y, z), 1.48, 'Zinc', 6)
    # Support the line from a trapeze; anchor plate meets the ceiling at +50.
    p.box((0, 0, 49), (11, 35, 2), 'Zinc', .42)
    p.box((0, 0, -9.4), (6, 33, 2.6), 'Zinc', .26)
    p.rod((-2.6, 0, 0), (2.6, 0, 0), 9.05, 'Gasket', 24)
    for y in (-12, 12):
        p.rod((0, y, -13), (0, y, 48), .85, sides=8)
        for z in (-12, -8, 46):
            p.rod((0, y, z), (0, y, z+1.66), 1.76, 'Zinc', 6)
    p.hull((0, 0, 0), (200, 20, 20))
    return p


def tube():
    p = Part('SM_TwinTube')
    p.box((0, 0, -4), (138, 26, 8), 'Enamel', 1.5)
    p.box((0, 0, -8.35), (132, 24, 1), 'Zinc', .26)
    for v in (-1, 1):
        p.rod((-60, 6*v, -12), (60, 6*v, -12), 2.4, 'Tube', 16)
        p.box((0, 12*v, -12), (133, 1.4, 8), 'Enamel', .37)
        p.box((64*v, 0, -11), (5, 24, 8), 'Gasket', .8)
        for y in (-6, 6):
            p.rod((60*v, y, -12), (62*v, y, -12), 2.9, 'Zinc', 16)
    for x in range(-60, 61, 15):
        p.rod((x, -12, -15.5), (x, 12, -15.5), .45, sides=8)
    p.hull((0, 0, -8), (138, 26, 16))
    return p


def guard():
    p = Part('SM_GuardLight')
    p.box((2, 0, 0), (4, 20, 35), 'Enamel', 1.4)
    for z in (-12, 12):
        p.box((-5, 0, z), (11, 17, 4), 'Gasket', 1.25)
        for s in (-1, 1):
            p.screw(-10.5, s*5, z)
    p.rod((-5, 0, -10), (-5, 0, 10), 5., 'Amber', 20)
    for y in (-6, 0, 6):
        p.rod((-11, y, -12), (-11, y, 12), .63, 'Zinc', 8)
    for z in (-7, 0, 7):
        p.rod((-11, -8, z), (-11, 8, z), .55, sides=8)
        for y in (-8, 8):
            p.rod((-11, y, z), (0, y, z), .55, sides=8)
    p.hull((-4, 0, 0), (16, 20, 35))
    return p


def conduit():
    # Branch fuse box, two porcelain grips and steel pipe, local back plane x=0.
    p = Part('SM_Feed')
    p.box((-4.1, 0, 15), (8.2, 18, 30), 'Enamel', 1.1)
    p.box((-8.25, 0, 15), (1.2, 17, 29), 'Gasket', .55)
    p.box((-9., 0, 15), (.95, 16.4, 28.4), 'Enamel', .4)
    for y in (-6, 6):
        for z in (3.2, 26.8):
            p.screw(-9.5, y, z)
        p.rod((-3, y, 30), (-3, y, 162), 1.45, 'Zinc', 12)
        for z in (31, 34, 156):
            p.rod((-3, y, z-1), (-3, y, z+1), 2.25, 'Gasket', 8)
    for z in (60, 139):
        p.box((-.75, 0, z), (1.5, 20, 3.4), 'Zinc', .3)
        for y in (-6, 6):
            p.rod((-3, y, z-1.7), (-3, y, z+1.7), 1.92, 'Enamel')
            p.screw(-1.5, y*.34, z, .66)
    p.box((-9.5, 0, 19), (.3, 10, 5), 'Marker')
    for y in (-2.2, .3, 2.5):
        p.box((-9.72, y, 19), (.17, .86, 3), 'Gasket')
    p.hull((-5, 0, 15), (10, 18, 30))
    p.hull((-2.5, 0, 96), (5, 18, 132))
    return p


def modules():
    for kind in ('Wall', 'Pier', 'Doorway', 'Window'):
        yield wall(kind)
    for name, material, sign in [('Floor', 'Paving', -1), ('Ceiling', 'Limewash', 1)]:
        p = Part('SM_' + name)
        center, size = (0, 0, 6*sign), (200, 200, 12)
        p.box(center, size, material)
        p.hull(center, size)
        yield p
    yield door(False)
    yield door(True)
    yield tray()
    yield pipe()
    yield tube()
    yield guard()
    yield conduit()

"""Switchgear study. Local centimetres, observer on -X, origin on the seal.

The casing and both seal variants sit at the origin. Place the handle at
PIVOT, with OFF_ANGLE around Blender X for the torn pose. Only one seal
variant is visible at a time. The two broken ends are in casing space.
"""
from math import sin, cos, pi

from Geometry import Part


PIVOT = (4., -10.5, -7.)
OFF_ANGLE = -pi / 2


def meter(p, y, angle):
    """Recessed scale, thirty tick intervals, last sixth marked in red."""
    p.box((7.5, y, 34), (4, 35, 25), 'Gasket', 1.4)
    p.box((5.1, y, 34), (1.5, 34, 24), 'Bakelite', .7)
    p.box((4.28, y, 35), (.36, 29.5, 17), 'Marker', .17)
    for i in range(31):
        a = (15 - i) * .055
        r = 14
        major = i % 5 == 0
        m = 'Oxide' if i > 25 else 'Bakelite'
        p.box((4.03, y+r*sin(a), 27+r*cos(a)),
              (.15, .24 if major else .115, 2 if major else 1), m, angle=-a)
        if i < 30:
            b = a-.0275
            p.box((4.02, y+13*sin(b), 27+13*cos(b)), (.14, .73, .135), m, angle=-b)
    p.rod((3.75, y, 27), (3.75, y+14.7*sin(angle), 27+14.7*cos(angle)),
          .19, 'Bakelite', 8, .09)
    p.rod((4.55, y, 27), (3.5, y, 27), 2.4, 'Gasket', 24)
    p.screw(3.55, y, 27, .83)
    for side in (-1, 1):
        for z in (24, 44):
            p.screw(4.37, y+side*15, z)


def lamp(p, y, z, material):
    for x, x2, r, mat, end in [(9.2, 7.6, 3.8, 'Gasket', 3.8),
                               (7.6, 6.8, 3.45, 'Zinc', 3.22),
                               (6.8, 6.4, 2.93, 'Bakelite', 2.9),
                               (6.4, 5.3, 2.65, material, 2.2),
                               (5.3, 4.9, 2.2, material, 1.25)]:
        p.rod((x, y, z), (x2, y, z), r, mat, 20, end)


def board():
    p = Part('SM_Switchboard')
    p.box((41, 0, -29), (58, 99, 222), 'Enamel', 1.1)
    p.box((39, 0, -142), (60, 98, 6), 'Gasket', .55)
    p.box((39, 0, 83), (62, 100, 4), 'Zinc', .6)
    p.box((11.8, 0, -28), (1.8, 97, 217), 'Gasket', .48)
    # Two pressed inspection doors and one deep plinth.
    for z, height in ((14.5, 130), (-94, 84)):
        p.box((10, 0, z), (2.2, 95, height), 'Enamel', .72)
        for side in (-1, 1):
            for level in (z-height/2+10, z+height/2-10):
                p.screw(8.96, side*44, level, .85)
        for level in (z-height/2+15, z+height/2-15):
            p.box((8.55, -46, level), (.83, 4.5, 9.2), 'Zinc', .22)
            p.rod((8, -48, level-5), (8, -48, level+5), 1.16, 'Zinc')
            p.rod((8, -48, level-.28), (8, -48, level+.28), 1.22, 'Gasket')
        p.rod((9, 42, z-10), (7.2, 42, z-10), 2.6, 'Zinc', 16)
        p.rod((7.25, 42, z-10), (7, 42, z-10), 1.7, 'Bakelite', 16)
        p.box((6.88, 42, z-10), (.33, 1.9, 1.9), 'Zinc')

    for z, rows in ((59, 5), (-123, 6)):
        for side in (-1, 1):
            for i in range(rows):
                p.box((8.85, 21*side, z+2.6*i), (.28, 30, 1.35), 'Gasket')
                p.box((8.21, 21*side, z+.67+2.6*i), (1.6, 31, .43),
                      'Enamel', angle=.44, axis='Y')
    meter(p, 21, .38)
    meter(p, -21, -.23)
    for y, z, m in ((18, 9, 'Oxide'), (31, 9, 'Oxide'), (24.5, -2, 'Amber')):
        lamp(p, y, z, m)

    # Recessed breaker bushing and a cantilever in front of the rotating tab.
    p.box((8.05, -10.5, -7), (2.1, 29, 34), 'Zinc', .75)
    p.box((6.86, -10.5, -7), (.56, 27, 32), 'Gasket', .27)
    for y in (-22, 1):
        for z in (-21, 7):
            p.screw(6.65, y, z, .78)
    p.rod((6.7, -10.5, -7), (5, -10.5, -7), 10.5, 'Zinc', 32, 9.3)
    p.rod((5, -10.5, -7), (4.5, -10.5, -7), 8, 'Bakelite', 32)
    p.box((4.65, 8.8, 0), (8.8, 7, 7), 'Enamel', .22)
    p.box((.17, 6.3, 0), (.1, 12.1, 7), 'Bakelite', .04)
    p.box((.27, 8.8, 0), (.19, 7, 6.9), 'Bakelite', .08)
    p.rod((.2, 10, 0), (.04, 10, 0), .8, 'Zinc', 12)
    p.box((.025, 10, 0), (.05, 1.15, .18), 'Gasket', angle=-.6)

    # Waist lines at 106 / 113 cm. A single dark index spans both rules.
    for z in (-39, -32):
        p.box((8.88, 0, z), (.08, 93.4, 1.35), 'Marker')
    # Only the active cabinet receives SM_InspectionIndex.
    # Recessed service pull and folded steel escutcheon.
    p.box((8.47, 0, -70), (1.05, 31, 9), 'Gasket', .48)
    for y in (-12, 12):
        p.rod((8, y, -70), (3, y, -70), 1.22)
    p.rod((3, -13, -70), (3, 13, -70), 1.45, 'Bakelite', 16)
    p.hull((39.5, 0, -30), (61, 100, 230))
    return p


def breaker():
    p = Part('SM_BreakerHandle')
    p.rod((1, 0, 0), (-9, 0, 0), 4.8, 'Zinc', 24, 4)
    p.rod((-9, 0, 0), (-10, 0, 0), 3.25, 'Bakelite', 24)
    p.screw(-9.99, 0, 0, 1.6)
    # Both end stops must leave the inspection stripe visible from the aisle.
    p.rod((-8, 0, 1.5), (-8, 0, 14), 1.6, 'Zinc', 12, 1.42)
    p.rod((-8, 0, 12.75), (-8, 0, 14), 2.55, 'Zinc', 16)
    p.rod((-8, 0, 14), (-8, 0, 26), 2.72, 'Bakelite', 20, 3.6)
    p.rod((-8, 0, 26), (-8, 0, 27.25), 3.6, 'Bakelite', 20, 2.78)
    # The centre travels from (Y,Z)=(-3.5,0) to (-3.5,-14) in cabinet space.
    p.box((-1.4, 4.5, 4.5), (2.1, 10.6, 4.8), 'Zinc', .4, pi/4)
    p.box((-2.3, 7, 7), (2.9, 6.7, 6.6), 'Bakelite', .22)
    p.hull((-6, 0, 11.25), (12, 9.6, 32))
    return p


def seal(torn):
    p = Part('SM_SealTorn' if torn else 'SM_SealIntact')
    if not torn:
        p.box((.062, 0, 0), (.116, 14, 5), 'Marker', .026)
        p.box((-.018, 0, 0), (.05, .61, 5.68), 'Oxide', angle=-.62)
        p.hull((.062, 0, 0), (.116, 14, 5))
    else:
        p.box((.062, 3.5, 0), (.116, 7, 5), 'Marker', .026)
        p.box((-.018, .89, 1.25), (.05, .61, 2.60), 'Oxide', angle=-.62)
        p.box((.192, -3.5, -14), (.116, 5, 7), 'Marker', .026)
        p.box((.112, -4.75, -16.61), (.05, .61, 2.19), 'Oxide', angle=-.62+OFF_ANGLE)
        p.hull((.062, 3.5, 0), (.116, 7, 5))
    for side in (-1, 1):
        rotated = torn and side < 0
        for offset in (-.59, .59):
            at = (.112, -3.5+offset, -11.75) if rotated else (-.018, side*5.75, offset)
            p.box(at, (.05, 1.58, .51), 'Gasket', angle=OFF_ANGLE if rotated else 0.)
    return p


def cabinet():
    index = Part('SM_InspectionIndex')
    index.box((.48, 0, 0), (.94, 18, 12.5), 'Gasket', .44)
    for y in (-7, 7):
        index.screw(.03, y, 0)
    for z in (-1.7, 1.7):
        index.box((-.06, 0, z), (.18, 7, 1.4), 'Marker')
    index.hull((.48, 0, 0), (.94, 18, 12.5))
    return [board(), breaker(), index, seal(False), seal(True)]

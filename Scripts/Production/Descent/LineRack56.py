"""B07 line termination cabinet. Centimetres, floor pivot, operator on the -Y side."""
from math import cos, pi, sin

from mathutils import Vector

import Counter56
import Geometry


def _cord(a, points, radius, material):
    """Sweep a continuous jacket with transported rings so bends have no open mitres."""
    points = [Vector(p) for p in points]
    if material not in a.slots:
        a.slots.append(material)
    slot = a.slots.index(material)

    def skin(vertices):
        face = a.bm.faces.new(vertices)
        face.material_index = slot
        return face

    normal = Vector((0, 1, 0))
    sides = 8
    for i, p in enumerate(points):
        tangent = (points[min(i+1, len(points)-1)] - points[max(i-1, 0)]).normalized()
        across = tangent.cross(normal).normalized()
        normal = across.cross(tangent)
        ring = []
        for j in range(sides):
            angle = j * 2*pi / sides
            ring.append(a.bm.verts.new(p + radius*(cos(angle)*normal + sin(angle)*across)))
        if not i:
            skin(ring[::-1])
        else:
            for j in range(sides):
                skin((last[j-1], last[j], ring[j], ring[j-1])).smooth = True
        last = ring
    skin(ring)


def _patch(a, wiring):
    # Twin rows of jack sockets, with white write-on strips above each four-line bank.
    for z in (102, 144):
        a.box((0, .8, z), (80, 2.8, 24), 'Olive', .36)
        a.box((0, -.84, z-1), (66, .64, 15.6), 'Bakelite', .22)
        for group in (-22, 0, 22):
            a.box((group, -.8, z+9), (20.8, .53, 3.45), 'Steel')
            a.box((group, -1.08, z+9), (19.8, .19, 2.63), 'Ivory')
        for col in range(12):
            x = (col - 5.5) * 5.5
            for row in (-5, 3):
                h = z + row
                a.rod((x, -1, h), (x, -1.64, h), 1.94, 'Steel', 6)
                a.rod((x, -1.6, h), (x, -2.04, h), 1.34, 'Brass', 10)
                a.rod((x, -2, h), (x, -2.11, h), .91, 'Rubber', 8)
        for side in (-1, 1):
            for h in (z-9, z+9):
                a.rod((36*side, -.5, h), (36*side, -1.17, h), .85, 'Steel', 6)

    def plug(x, z, depth, jacket):
        a.rod((x, -1.9, z), (x, -3.4, z), 1.23, 'Brass', 10)
        a.rod((x, -3.3, z), (x, depth+1, z), 1.53, jacket, 10, 1.02)
        a.rod((x, depth+1.1, z), (x, depth, z), .91, 'Rubber', 8)

    # Offset the crossing leads in depth. End tangents leave both strain reliefs downward.
    runs = {
        'LineRack': ((0,3,-6.5,23,'Rubber'), (3,8,-8.7,37,'Oxblood'),
                     (6,4,-6.1,22,'Rubber'), (11,9,-7,27,'Rubber')),
        'LineCross': ((1,4,-6.4,29,'Rubber'), (8,2,-9.6,42,'Cream'), (10,7,-6.2,32,'Oxblood')),
        'LineSpare': (),
    }
    for left, right, y, sag, mat in runs[wiring]:
        x0, x1 = (left-5.5)*5.5, (right-5.5)*5.5
        plug(x0, 139, y, mat)
        plug(x1, 97, y, mat)
        path = []
        for i in range(25):
            t = i/24
            blend = t*t*(3-2*t)
            path.append((x0+(x1-x0)*blend, y+.48-1.6*sin(pi*t),
                         139-42*blend-4*t*(1-t)*sag))
        _cord(a, path, .52, mat)

    # Coiled exchange test lead parked between the two left-hand terminals.
    for z in (144, 102):
        a.rod((-36, -.5, z), (-36, -2.1, z), 1.9, 'Brass', 12)
        plug(-36, z, -6.8, 'Bakelite')
    coil = [(-36, -6.3, 144), (-36, -6.9, 142), (-35, -7, 140)]
    for i in range(145):
        theta = i*pi/5
        coil.append((-36+1.51*cos(theta), -7+1.51*sin(theta), 139-i*32/144))
    coil += [(-37, -7, 105), (-36, -6.9, 104), (-36, -6.3, 102)]
    _cord(a, coil, .41, 'Rubber')


def _instruments(a, wiring):
    needles, lights = {
        'LineRack': ((-.38,.56), (0,1,7)),
        'LineCross': ((.11,-.17), (2,4,5,8)),
        'LineSpare': ((-.69,-.69), (9,)),
    }[wiring]
    a.box((0, .78, 177), (80, 2.8, 39.5), 'Olive', .47)
    for x, angle in zip((-26,-3), needles):
        a.box((x, -1.35, 182), (20.5, 1.78, 18.5), 'Bakelite', .58)
        a.box((x, -2.26, 183), (17.7, .27, 13.41), 'Steel', .1)
        a.box((x, -2.4, 183), (16.9, .16, 12.7), 'Ivory')
        for k in range(-5, 6):
            t = k*.142
            a.box((x+10*sin(t), -2.5, 177+10*cos(t)),
                  (.23, .09, 1 if k%2 else 1.8), 'Rubber' if k<4 else 'Oxblood', angle=t, axis='Y')
        a.box((x+5*sin(angle), -2.58, 177+5*cos(angle)),
              (.34, .18, 10.37), 'Oxblood', angle=angle, axis='Y')
        a.rod((x, -2.44, 177), (x, -2.83, 177), 1.23, 'Bakelite', 12)
    # Detented range switch and a raised pointer on its moulded paddle.
    x, z = 22, 179
    a.rod((x, -.45, z), (x, -1.24, z), 12, 'Steel', 32)
    a.rod((x, -1.19, z), (x, -1.57, z), 11.24, 'Bakelite', 32)
    for i in range(-4, 5):
        t = i*.53
        a.box((x+9.34*sin(t), -1.61, z+9.34*cos(t)), (.46, .14, 2.04),
              'Ivory', angle=t, axis='Y')
    a.rod((x, -1.52, z), (x, -4.11, z), 6.43, 'Rubber', 20, 5.89)
    a.box((x, -5.24, z), (4.1, 3.28, 12.1), 'Bakelite', .63, -.53, 'Y')
    a.box((x-1.8, -6.91, z+3.06), (.68, .14, 3.88), 'Ivory', angle=-.53, axis='Y')
    for i in range(10):
        x = -34 + 4.27*i
        a.rod((x, -.49, 165), (x, -1.6, 165), 1.78, 'Steel', 10)
        a.rod((x, -1.5, 165), (x, -2.56, 165), 1.27,
              'Pilot' if i in lights else 'Oxblood', 10, 1.01)


def make(wiring='LineRack'):
    a = Geometry.Part('SM_'+wiring)
    a.hull((0, 27, 114), (92, 56, 228))
    a.box((0, 28, 4), (88, 52, 8), 'Iron', .65)
    a.box((0, 28, 116), (90, 53, 217), 'Iron', .88)
    a.box((0, 27.5, 225.5), (92, 55, 5), 'Olive', .72)
    for side in (-1, 1):
        a.box((43*side, 2.3, 115), (5.8, 5.25, 216.4), 'Olive', .63)
        a.box((41*side, -.29, 115), (.78, .43, 214), 'Steel', .12)
        a.box((45*side, 30, 115), (1.69, 48, 211), 'Olive', .54)
        for z in (13, 61, 118, 169, 218):
            a.rod((43.62*side, -.13, z), (43.62*side, -.94, z), .92, 'Steel', 6)
    # Blank enamel index, usable stencil area 54 x 10 cm on the Y=-2.50 face.
    a.box((0, 1, 210), (80, 3, 24), 'Olive', .46)
    a.box((0, -1.12, 210), (65, 1.5, 15), 'Brass', .33)
    a.box((0, -2.1, 210), (63.8, .8, 13.8), 'Iron', .21)
    for side in (-1, 1):
        a.rod((29.7*side, -2.36, 210), (29.7*side, -2.84, 210), .81, 'Steel', 8)
    # Intake shutter and lower maintenance door with two over-centre pulls.
    a.box((0, 1, 48.5), (80, 3, 80.8), 'Olive', .63)
    a.box((0, -.68, 34), (70, .62, 32), 'Iron', .22)
    for bank in (-1, 1):
        for i in range(12):
            x = bank*(3.28+2.6*i)
            a.box((x, -1.07, 34), (1.78, .43, 27), 'Rubber')
            a.box((x+.86, -1.34, 34), (.62, .83, 27.8), 'Olive', angle=.38, axis='Z')
        x = bank*34
        for z in (61, 80):
            a.rod((x, -.27, z), (x, -1.48, z), 2.16, 'Iron', 12)
            a.rod((x, -1.4, z), (x, -6.15, z), 1.12, 'Steel', 10)
        a.rod((x, -5.78, 60), (x, -5.78, 81), 1.15, 'Steel', 10)
        a.rod((x, -5.78, 64), (x, -5.78, 77), 1.44, 'Bakelite', 12)
    # Slotted lacing strip between the two jack fields.
    a.box((0, .89, 123), (80, 2.62, 16.8), 'Iron', .32)
    for i in range(18):
        x = (i-8.5)*4.1
        a.box((x, -.59, 123), (2.31, .45, 10), 'Rubber')
    _instruments(a,wiring)
    _patch(a,wiring)
    return Counter56.finish(a, (0, 0, 0))

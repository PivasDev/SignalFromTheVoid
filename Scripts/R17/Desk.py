"""R-17 operator's desk and fire station, modelled in centimetres.

blender -b --factory-startup -t 3 --python-exit-code 1 -P Scripts/R17/Desk.py
Add -- preview to render five detail views to Saved/R17 with Cycles.
Pivot at the plane of support, X forward for the seated operator, Y mirrored on import.
"""
from math import cos, sin, pi, tau, exp, radians
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector as V, Matrix

OUT = Path(__file__).resolve().parents[2] / "Saved/R17"
EXPORT = OUT / "Export"
EXPORT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = "CENTIMETERS"
rng = Random(17)
X, Y, Z = (V(v) for v in [(1, 0, 0), (0, 1, 0), (0, 0, 1)])
I = Matrix.Identity(3)


def rotate(degrees, axis='Z'):
    return Matrix.Rotation(radians(degrees), 3, axis)


# Local clay preview. UE replaces all slots by name with the shared R17 materials.
swatches = {
    "Steel": (154, 163, 165), "Iron": (78, 80, 76), "Black": (15, 17, 19),
    "Rubber": (41, 38, 38), "Leather": (90, 51, 33), "Rust": (155, 90, 52),
    "Ivory": (227, 217, 190), "Yellow": (196, 143, 46), "Red": (162, 42, 25),
    "Glass": (26, 43, 51), "Green": (51, 83, 56),
}
materials = {}
for name, rgb in swatches.items():
    material = bpy.data.materials.new(name)
    material.diffuse_color = [(x/255)**2.2 for x in rgb] + [1]
    material.roughness = dict(Steel=.26, Leather=.39, Glass=.14, Ivory=.28).get(name, .48)
    material.metallic = .78 if name in ('Steel', 'Iron') else .05
    bsdf = material.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = material.diffuse_color
    bsdf.inputs['Metallic'].default_value = material.metallic
    bsdf.inputs['Roughness'].default_value = material.roughness
    materials[name] = material


class Prop:
    """One batched mesh per prop, UVs at 1 metre per repeat with a seam at each ring."""
    def __init__(self, name):
        self.name = 'SM_' + name
        self.points, self.faces, self.indices, self.smooth, self.slots, self.uvs = [], [], [], [], [], []

    def add(self, ids, mat, uv, smooth=True):
        if mat not in self.slots:
            self.slots.append(mat)
        self.indices.append(self.slots.index(mat))
        self.faces.append(ids)
        self.smooth.append(smooth)
        self.uvs.extend((u*.01, v*.01) for u, v in uv)

    def surface(self, rings, mat, smooth=True, caps=True, close=True):
        n, start = len(rings[0]), len(self.points)
        self.points.extend(p for row in rings for p in row)
        u = [0.]
        for i in range(n if close else n-1):
            u.append(u[-1]+sum((row[i]-row[(i+1) % n]).length for row in rings)/len(rings))
        v = 0.
        for k, (r, s) in enumerate(zip(rings, rings[1:])):
            w = v+sum((a-b).length for a, b in zip(r, s))/n
            for i in range(len(u)-1):
                a, b = start+k*n+i, start+k*n+(i+1) % n
                self.add((a, b, b+n, a+n), mat,
                         [(u[i], v), (u[i+1], v), (u[i+1], w), (u[i], w)], smooth)
            v = w
        if caps:
            for k in [0, len(rings)-1]:
                row = rings[k]
                order = list(range(n)) if k else list(reversed(range(n)))
                axis = (row[1]-row[0]).normalized()
                normal = axis.cross(row[n//2]-row[0]).normalized()
                side = normal.cross(axis)
                self.add([start+k*n+i for i in order], mat,
                         [(row[i].dot(axis), row[i].dot(side)) for i in order], False)

    def finish(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.points, [], self.faces)
        for slot in self.slots:
            mesh.materials.append(materials[slot])
        for p, slot, smooth in zip(mesh.polygons, self.indices, self.smooth):
            p.material_index, p.use_smooth = slot, smooth
        layer = mesh.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv', [a for uv in self.uvs for a in uv])
        assert not mesh.validate(verbose=True), self.name
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        mesh.calc_loop_triangles()
        assert min(t.area for t in mesh.loop_triangles) > 1e-7, self.name
        print(self.name, "triangles", len(mesh.loop_triangles), "slots", self.slots,
              "UE bounds (cm)", [(round(min(v[i]*s for v in self.points), 2),
                                   round(max(v[i]*s for v in self.points), 2))
                                  for i, s in enumerate((1, -1, 1))])
        return obj


def angles(n):
    return (tau*i/n for i in range(n))


def profile(c, axis, sections, mat, n=16, smooth=True, caps=True):
    normal = V(axis).normalized()
    u = normal.orthogonal().normalized()
    v = normal.cross(u)
    obj.surface([[V(c) + h*normal + r*(cos(a)*u + sin(a)*v) for a in angles(n)]
                 for h, r in sections], mat, smooth, caps)


def cylinder(c, axis, radius, length, mat, n=12, bevel=0):
    h = length*.5
    sections = [(-h, radius), (h, radius)]
    if bevel:
        sections = [(-h, radius-bevel), (-h+bevel*.32, radius-.16*bevel), (-h+bevel, radius),
                    (h-bevel, radius), (h-.32*bevel, radius-.16*bevel), (h, radius-bevel)]
    profile(c, axis, sections, mat, n, smooth=n>6)


def pipe(points, radius, mat, n=8, hint=Z, aspect=1.):
    points = [V(p) for p in points]
    axis = V(hint)
    radii = radius if isinstance(radius, list) else [radius]*len(points)
    assert len(points) == len(radii)
    rows = []
    for i, (p, r) in enumerate(zip(points, radii)):
        tangent = (points[min(i+1, len(points)-1)] - points[max(i-1, 0)]).normalized()
        if abs(tangent.dot(axis)) > .995:
            axis = tangent.orthogonal().normalized()
        v = tangent.cross(axis).normalized()
        axis = v.cross(tangent)
        rows.append([p + r*(axis*cos(a) + aspect*v*sin(a)) for a in angles(n)])
    obj.surface(rows, mat)


def outline(w, d, r, steps=3):
    for i, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for k in range(steps+1):
            a = (i+k/steps)*pi*.5
            yield sx*(w*.5-r)+r*cos(a), sy*(d*.5-r)+r*sin(a)


def case(c, size, mat, radius=.3, bevel=.12, rot=I, steps=2, slope=0.):
    w, d, h = size
    r = min(radius, .48*w, .48*d)
    b = min(bevel, h*.44, r*.84)
    rows = []
    for z, inset in [(-h/2, b), (-h/2+b, 0), (h/2-b, 0), (h/2, b)]:
        rows.append([V(c)+rot @ V((x, y, z+(slope*x if z > 0 else 0)))
                     for x, y in outline(w-2*inset, d-2*inset, r-inset, steps)])
    obj.surface(rows, mat)


def block(c, size, mat, rot=I):
    x, y, z = (d/2 for d in size)
    obj.surface([[V(c)+rot @ V((i, j, h)) for i, j in [(x, y), (-x, y), (-x, -y), (x, -y)]]
                 for h in (-z, z)], mat, False)


def loop(c, radius, tube, mat, axis=I, n=28):
    points = [V(c)+axis @ V((radius*cos(a), radius*sin(a), 0)) for a in angles(n)]
    pipe(points+[points[0]], tube, mat, hint=axis @ Z, n=6)


def screw(c, axis, size=.45, mat='Steel'):
    cylinder(c, axis, size, size*.36, mat, 10)
    axis = V(axis).normalized()
    u = axis.orthogonal().normalized()
    u = cos(size*17.)*u + sin(size*17.)*axis.cross(u)
    center = V(c)+axis*size*.18
    pipe([center+u*size*.72, center-u*size*.72], size*.12, 'Black', 4)


def chair():
    # Die-cast five-star base with offset twin castors. Each fork has its own yaw.
    profile((0, 0, 0), Z, [(9, 4.), (10, 4.8), (16.8, 4.8), (18, 4.), (19, 3.7)], 'Iron', 20)
    for i in range(5):
        rot = rotate(10+72*i)
        arm = rot @ X
        fork = rotate([13, 121, 234, 269, 13][i])
        center = 28*arm
        axis = fork @ Y
        wheel = center + 1.1*(fork @ X) + 2.7*Z
        for side in [-1, 1]:
            p = wheel + axis*side*1.37
            cylinder(p, axis, 2.7, 1.7, 'Rubber', 16, .22)
            cylinder(p+axis*side*.85, axis, 1.74, .36, 'Iron', 14)
            cylinder(p+axis*side*1.08, axis, .55, .18, 'Steel', 8)
        case(center+Z*4., (4, 1.1, 4.4), 'Iron', .45, .18, fork)
        cylinder(center+Z*7., Z, 1.06, 3., 'Steel')
        cylinder(center+Z*9.6, Z, 1.62, 3.6, 'Iron', 12, .24)
        # Tapered ribs arch down toward the end socket.
        sections = [(2, 13.5, 5.2, 5.8), (8, 13.5, 4.9, 5.7),
                    (18, 12.1, 4.0, 4.8), (28, 10.1, 3., 3.4)]
        obj.surface([[arm*x+(rot @ Y)*y+Z*(z+dz) for y, dz in outline(w, h, .57, 2)]
                     for x, z, w, h in sections], 'Iron')
    cylinder((0, 0, 24), Z, 3.7, 12, 'Rubber', 16, .28)
    cylinder((0, 0, 31), Z, 2.56, 8, 'Steel', 16)
    for z in (20, 22, 24, 26, 28):
        cylinder((0, 0, z), Z, 3.98, 1.45, 'Black', 14)
    case((-2, 0, 35), (23, 21, 6), 'Iron', 3, .9)
    case((0, 0, 38.5), (43, 44, 3), 'Rubber', 6, .78)
    pipe([(0, 5, 35), (2, 16, 35), (5, 19, 33.5), (10, 22, 33.5)], .57, 'Steel')
    case((10, 22, 33.5), (8, 3.5, 2.4), 'Rubber', 1.4, .7, rotate(24))
    for side in [-1, 1]:
        y = 25.5*side
        pipe([(7, y*.6, 37), (10, y*.96, 37), (11.5, y, 38), (12, y, 40),
              (15.3, y, 62), (15, y, 64), (13.5, y, 65), (11.5, y, 65), (-21, y, 65),
              (-23, y, 64), (-24, y, 63), (-24, y*.72, 62)], 1.2, 'Iron', 10)
        case((-3.5, y, 65), (35, 5.4, 2.), 'Iron', 2., .54)
        case((-3.5, y, 66.5), (34.6, 5.3, 2.8), 'Leather', 2.4, .96, steps=4)
        for x in (-18, 10):
            screw((x, y+side*2.67, 65), Y*side, .51)
        pipe([(-7, side*10, 36), (-23, side*10, 36), (-26, side*10, 38),
              (-27, side*10, 40), (-33, side*10, 78)], 2.25, 'Iron', 10, Y, .56)
        for z in (57, 75):
            screw((-31.15-(z-57)*.16, side*10, z), -X, .74)

    # Upholstery is curved across the back. The cushions have piped edges, a
    # slight depression at each button and creases that gather near the cord.
    for back in [False, True]:
        w, d = (39, 45) if back else (46, 48)
        center = V((-25., 0., 71.)) if back else V((1., 0., 43.))
        rot = rotate(81, 'Y') if back else I
        def loc(x, y, z):
            bow = (y/22)**2*3.2 if back else -.76*exp(-.006*(x*x+y*y))
            crease = .12*sin(x*2.1+y*.44) + .09*cos(x*.41+y*1.3)
            return center + rot @ V((x, y, z + bow + crease))
        rows = []
        for inset, z in [(2.8,-4), (1,-3.8), (.12,-2.3), (0,0), (.18,2),
                         (1,3.2), (2.8,4.1), (4,4.3), (7,4.38), (12,4.45), (16,4.4)]:
            rows.append([loc(x,y,z) for x,y in outline(w-2*inset, d-2*inset,
                                                      min(6.5-inset*.25, w*.48-inset), 10)])
        obj.surface(rows, 'Leather')
        for height in [-2.3, 2.1]:
            seam = [loc(x,y,height) for x,y in outline(w-.2, d-.2, 6.5, 7)]
            pipe(seam+[seam[0]], .22, 'Rust' if height>0 else 'Rubber', 6, rot @ Z)
        for side in [-1, 1]:
            for start in (-11, -4, 5, 12):
                # Abraded edge and uneven creasing at the armrest side.
                line = [loc(start+.5*k, side*(d*.5-q), z)
                        for k,(q,z) in enumerate([(.2,2.), (1,3.2), (2.8,4.1), (4,4.31), (6,4.4)])]
                pipe(line, [.062, .15, .12, .07, .018], 'Rubber', 5, rot @ X)
        for x in (-8,8):
            for y in (-10,10):
                c = loc(x, y, 4.46)
                cylinder(c, rot @ Z, 1.14, .29, 'Rubber', 12)
                cylinder(c+.17*(rot @ Z), rot @ Z, .88, .4, 'Leather', 12, .18)
        for side in [-1,1]:
            for j in range(13):
                t = -12+j*1.9
                pipe([loc(t, side*(d*.5-.57), 2.9), loc(t+.86, side*(d*.5-.57), 2.9)],
                     .065, 'Rust', 5)



def phone():
    # Two halves of a moulded phenolic housing and individual rubber feet.
    for sx in [-1, 1]:
        for sy in [-1, 1]:
            cylinder((sx*7.2, sy*6.7, .43), Z, 1.05, .86, 'Rubber', 12, .2)
    case((0, 0, 1.3), (19.7, 18, 1.3), 'Leather', 1.35, .37)
    case((0, 0, 1.93), (19.5, 17.94, .22), 'Black', 1.34, .08)
    # z = 8 + 0.4*x, keypad points towards the seated operator.
    case((0, 0, 5), (20, 18.2, 6.02), 'Leather', 1.41, .39, steps=4, slope=.4)
    angle = rotate(-21.8014, 'Y')
    def loc(x, y, z):
        return V((-3., 0., 6.81)) + angle @ V((x, y, z))
    case(loc(0, 0, .06), (10.5, 9.2, .23), 'Iron', .56, .09, angle)
    case(loc(0, 0, .17), (10, 8.8, .16), 'Black', .49, .055, angle)
    # Seven-segment inlays. No font file, decals or texture sheets needed.
    numbers = ["abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgecd", "abc",
               "abcdefg", "abfgcd", "g", "egc"]
    segments = dict(a=(.37,0), b=(.185,.235), c=(-.185,.235), d=(-.37,0),
                    e=(-.185,-.235), f=(.185,-.235), g=(0,0))
    for i in range(12):
        digit = [1,2,3,4,5,6,7,8,9,10,0,11][i]
        x, y = (1.5-i//3)*2.28, (1-i%3)*2.59
        case(loc(x, y, .565), (1.89, 2.05, .84), 'Iron' if digit<10 else 'Rust',
             .27, .23, angle, steps=2)
        for key in numbers[digit]:
            dx, dy = segments[key]
            size = (.095, .48, .024) if dy == 0 else (.37, .095, .024)
            block(loc(x+dx,y-dy,.991), size, 'Ivory', angle)
    case(loc(-5.96,0,.05), (1., 6.7, .13), 'Ivory', .18,.04,angle)
    for x in [-1.85, .12]:
        block(loc(-5.96,x,.121), (.12, 1.56, .021), 'Iron', angle)
    for side in [-1, 1]:
        for i in range(9):
            block((-6+i*1.24, side*9.1, 2.84), (.6,.04,.73), 'Black')
        for x in [2.4, 8.5]:
            case((x, side*5.25, 11), (1.05, 1.6, 4.45), 'Leather', .42,.34)
        case((5.48, side*5.25, 11), (5.8,1.7,2.48), 'Black', .72,.56)

    rows = []
    for y, z, w, h in [(-10,10.68,5.42,3.8), (-8.3,11.6,5.17,3.7), (-6.5,12.6,4.55,3.1),
                       (-5.2,13.32,4.12,2.84), (-3.2,13.64,3.87,2.68), (0,13.75,3.79,2.6),
                       (3.2,13.64,3.87,2.68), (5.2,13.32,4.12,2.84),
                       (6.5,12.6,4.55,3.1), (8.3,11.6,5.17,3.7), (10,10.68,5.42,3.8)]:
        rows.append([V((x+5.4, y, z-dz)) for x,dz in outline(w,h,1.1,4)])
    obj.surface(rows, 'Leather')
    for side in [-1,1]:
        c = V((5.4,side*10.38,10.54))
        axis = V((0,.38*side, 1)).normalized()
        profile(c,axis,[(-2.85,2.15),(-2.61,2.79),(-2.4,3.08),(-1.85,3.26),
                        (-.75,3.34),(-.55,3.26),(-.46,3.27),(-.4,3.35),(.83,3.3),
                        (1.54,3.08),(2.18,2.7),(2.62,1.92),(2.79,1.04)],'Leather',24)
        cylinder(c-.5*axis,axis,3.31,.12,'Black',24)
        cylinder(c-2.83*axis,axis,2.08,.11,'Iron',20)
        for a in angles(11):
            p = c-2.89*axis+(X*cos(a)+axis.cross(X)*sin(a))*1.53
            cylinder(p,axis,.19,.02,'Black',7)
    # Coiled handset lead, from the left of the cradle to the base.
    phone_end = (3.14, 12.66, 10.4)
    pipe([phone_end, (2.23,13.26,10.4), (1.84,13.49,10.15), (1.4,13.57,9.4)],
         [.42,.37,.28,.22], 'Rubber')
    path = [V((1.4,13.57,9.4)), V((.88,13.57,8.9)), V((.33,13.57,8.8))]
    for i in range(169):
        t = i/168
        a = t*14*tau
        bend = 1.36*t
        path.append(V((-.28-6.3*(1-cos(bend))+.66*sin(a)*cos(bend),
                       12.91+.66*cos(a),
                       8.71-7.8*sin(bend)-.66*sin(a)*sin(bend))))
    path.extend([V((-5.7,13.16,.88)), V((-6.25,12.27,.48)), V((-6.26,11.2,.39)),
                 V((-5.5,10.26,.72)), V((-4.16,10.,1.54)), V((-3.6,9.,2.56))])
    pipe(path, .22, 'Rubber', 7, Y)
    cylinder((-3.6,9.2,2.56),Y,.42,.56,'Black')


def coffee():
    # A chipped enamel mug. The profile returns down the inner wall into the brew.
    center = V((0., 1.4, 0.))
    profile(center, Z, [(0,3.42), (.11,3.7), (.45,3.91), (.95,3.97),
                        (8.8,4.17), (8.92,3.98), (8.7,3.88), (4.3,3.78)], 'Ivory', 32)
    loop(center+8.87*Z, 4.06, .2, 'Glass', n=40)
    profile(center,Z,[(4.32,3.94), (4.75,3.94),(4.89,3.88), (4.73,3.63), (4.72,2.98)],
            'Leather', 32)
    for a in [-1.,.5,2.1]:
        path = [center+V((3.41*cos(t),3.41*sin(t),4.726)) for t in [a+i*.08 for i in range(6)]]
        pipe(path, .041, 'Rust', 5)
    grip = [(0, y+1.4, z) for y, z in [(3.94,7.9), (5.18,7.82), (6.11,7.5), (6.79,6.83),
            (7.05,5.89), (7.04,4.83), (6.78,3.82), (6.27,3.09), (5.41,2.51), (3.91,1.84)]]
    pipe(grip,.45,'Ivory',10, X, .85)
    # Wear at lip and lower rim.
    for a in [2.51,2.64,2.69,3.07,3.1,4.68,5.7]:
        z = rng.choice([8.645, .55])
        radius = 4.164 if z > 6 else 3.92
        p = center+V((radius*cos(a), radius*sin(a),z))
        profile(p,(cos(a),sin(a),0), [(-.022, .165), (.036, rng.uniform(.045,.17))], 'Rust', 8)
    # Interrupted stain of a previously resting cup.
    for a,b in [(.35, 1.9), (1.93, 3.8), (4.17, 5.97)]:
        arc = [a+(b-a)*i/19 for i in range(20)]
        streak = [[V((-2.7+r*cos(t),.67+r*sin(t), .024)) for t in arc] for r in (3.87,3.69)]
        obj.surface(streak,'Leather',False,False,False)
    for x,y,r in [(-5.91,-1.74,.32), (-6.21,-2.11,.11), (-6.54,.23,.18), (-4.3,-2.2,.12)]:
        cylinder((x,y,.012),Z,r,.024,'Leather',9)
    # Stainless teaspoon with a concave bowl and a flattened, radiused handle.
    c=V((-5.23,-5.8,.04))
    rot = rotate(-8)
    rows = []
    for size,z in [(.21,.03),(.49,.141),(.77,.34), (1,.68), (1.02,.79),(.95,.79),(.72,.493),(.42,.25),(.22,.18)]:
        rows.append([c+rot @ V((2.19*size*cos(t),1.48*size*sin(t)*(1-.2*cos(t)),z))
                     for t in angles(20)])
    obj.surface(rows,'Steel')
    pipe([c+rot @ V((x,0,z)) for x,z in [(1.88,.7),(2.6,.72),(3.49,.55),(7.8,.25),
                (10.3,.16),(11.67,.12),(12.04,.13),(12.2,.18)]],
         [.28,.32,.39,.51,.72,.82,.62,.21],'Steel',10,rot @ Y,.14)



def tools():
    # Linesman's combination pliers, pivot flush on the upper jaw.
    center = V((3.12, 3.95, .91))
    rot = rotate(15)
    def p(x,y,z=0):
        return center+rot @ V((x,y,z))
    for s in (-1,1):
        grip = [p(x, s*y) for x,y in [(-.45,.11),(-1.81,1.05),(-3.05,1.28),(-5.2,1.45),
                                        (-9.68,2.25),(-11.6,2.71),(-12.68,2.73)]]
        pipe(grip, .57, 'Iron', 10)
        pipe(grip[2:]+[p(-12.88,s*2.73)], [.94,.86,.88,.84,.71,.42],
             'Red', 12)
        pipe([p(-2.55,s*1.34),p(-2.92,s*1.32),p(-3.19,s*1.34)],
             [.77,.97,.91], 'Rubber', 10)
        pipe([p(-11.84,s*2.76),p(-12.66,s*2.81),p(-13.05,s*2.82)],
             [.83,.71,.31], 'Rubber', 12)
        for j in range(6):
            pipe([p(-4.1-.44*j, s*(.98+.068*j), .72), p(-4.37-.44*j,s*(1.82+.068*j), .79)],
                 .085, 'Rubber', 5, rot @ X)
        # Machined relief, wire cutting notch and serrated nose.
        shape = [(0,.1),(1.51,.18),(1.75,.59),(2.27,.61),(2.62,.21),(5.92,.12),
                 (5.92,.72),(3.08,1.01),(2.31,1.31),(.1,1.42)]
        if s<0:
            shape.reverse()
        obj.surface([[p(x,s*y,z) for x,y in shape] for z in (-.6,.6)],'Steel',False)
        for j in range(7):
            block(p(3.1+.37*j,s*(.214-.009*j),.61), (.08,.52,.025), 'Iron',rot)
    cylinder(center,Z,1.55,1.62,'Iron',20,.13)
    cylinder(center+Z*.82,Z,1.24,.12,'Steel',20)
    screw(center+Z*.97,Z,.53,'Iron')

    # Flat-blade screwdriver with fluted two-shot grip.
    c=V((-1.18,-5.1,1.35))
    axis = rotate(-12) @ X
    profile(c,axis,[(-9.52,.67),(-9.12,1.17),(-8.49,1.33),(-3.1,1.35),
                    (-2.31,1.21),(-1.22,1.0),(-.56,1.31),(.03,1.32),(.38,.84)],
            'Rubber',18)
    for a in angles(6):
        f=cos(a)*Z+sin(a)*axis.cross(Z)
        pipe([c+d*axis+f*r for d,r in [(-9.3,.81), (-8.6,1.21), (-3.1,1.22), (-2.31,1.01)]],
             [.08,.205,.205,.09],'Yellow',7,axis.cross(f))
    cylinder(c-.19*axis,axis,1.338,.45,'Yellow',16)
    cylinder(c+.48*axis,axis,.62,.41,'Iron',14)
    cylinder(c+axis*5.72,axis,.29,10.55,'Steel',10)
    obj.surface([[c+d*axis+axis.cross(Z)*y+Z*z for y,z in outline(w,h,.037,1)]
                 for d,w,h in [(10.74,.52,.52),(11.93,.76,.14),(12.47,.75,.12)]], 'Steel')
    # Coiled solder on a spool, with a loose cut end.
    c=V((6.26,-.83,0))
    for z in [.24,4.17]:
        cylinder(c+z*Z,Z,2.7,.44,'Rubber',24,.14)
    cylinder(c+Z*2.1,Z,2.29,3.85,'Steel',24)
    cylinder(c+Z*4.42,Z,2.16,.11,'Yellow',24)
    cylinder(c+Z*4.49,Z,.64,.08,'Black',16)
    points = [c+V((2.31*cos(t*.49),2.31*sin(t*.49),.51+.0216*t)) for t in range(161)]
    points.extend([c+V(p) for p in [(-2.61,-.8,3.9),(-3.3,-1.6,3.71),
                                     (-4.51,-1.98,3.29),(-5.21,-1.94,2.76)]])
    pipe(points,.137,'Steel',5)


def extinguisher():
    # Pressure vessel, guard ring, retaining collar and shut-off valve.
    cylinder((0,0,.83),Z,7.51,1.66,'Rubber',32,.35)
    profile((0,0,0),Z,[(.5,6.92),(1.4,7.3),(3.4,7.5),(34.2,7.5),(35.8,7.38),
                        (36.8,7.1),(37.9,6.68),(39.1,5.76),(39.85,4.68),
                        (40.38,3.26),(40.61,2.19),(40.88,1.87)],'Red',32)
    for z in [3.31,33.91]:
        loop((0,0,z),7.45,.126,'Red',n=32)
    cylinder((0,0,41.15),Z,2.24,1.21,'Iron',12)
    cylinder((0,0,42.25),Z,2.05,1.46,'Steel',6)
    cylinder((0,0,44.26),Z,1.76,3.52,'Iron',12)
    cylinder((0,0,46.42),Z,.68,2.13,'Steel',10)
    # Arched inspection label with a pictogram of extinguisher, hose and fire.
    def wrap(y,z,r=7.58):
        return V((-r*cos(y/7.5),r*sin(y/7.5),z))
    def panel(y0,y1,z0,z1,mat,r=7.59):
        n = max(2,int(abs(y1-y0)*2))
        obj.surface([[wrap(y0+(y1-y0)*k/n,z,r) for k in range(n+1)]
                     for z in [z0,z1]], mat,True,False,False)
    panel(-5.76,5.76,10,31.3,'Ivory')
    panel(-5.36,5.36,27.1,30.91,'Red',7.62)
    for i in range(3):
        y = 3.42*(1-i)
        panel(y-1.54,y+1.54,22.31,26.64,'Iron',7.62)
        panel(y-.48,y+.49,22.85,25.,'Ivory',7.67)
        panel(y-.17,y+.17,24.8,25.7,'Ivory',7.67)
        panel(y-.63,y+.63,25.53,25.8,'Ivory',7.67)
        pipe([wrap(y+.22,25.25,7.73), wrap(y+.86,25.22,7.73), wrap(y+1.12,24.19+i*.78,7.73)],
             .111,'Yellow',6)
    for j in range(12):
        panel(-rng.uniform(2.18,5.24),4.6,20.91-j*.64,21.09-j*.64,'Iron',7.63)
    panel(-4.89,4.89,10.91,12.08,'Red',7.63)
    # Geometric flame in the red band.
    for i in range(5):
        panel(.46*(i-2)-.19, .46*(i-2)+.19, 27.7, [28.8,29.85,30.26,29.08,29.44][i],'Ivory',7.66)
    # Pressure gauge with a green working band and a brass hub.
    c = V((-3.21,0,44.51))
    axis=rotate(72,'Y')
    n=axis @ -Z
    cylinder(c,n,2.05,2.77,'Iron',24,.26)
    c += n*1.41
    cylinder(c,n,1.81,.07,'Ivory',24)
    loop(c,1.87,.17,'Steel',axis,24)
    for i in range(13):
        a=radians(-120+i*20)
        d=axis @ V((-cos(a),sin(a),0))
        pipe([c+n*.08+d*1.12,c+n*.08+d*1.58],.106,
             'Green' if 4<=i<=8 else 'Red',5,n)
    pipe([c+n*.16,c+n*.16+axis @ V((-1.17,.28,0))],[.13,.05],'Black',6)
    cylinder(c+n*.19,n,.23,.17,'Yellow',10)
    # Double bent metal levers and safety pull ring.
    for s in [-1,1]:
        case((s*.95,0,47),(.29,3.76,2.71),'Iron',.12,.1)
        screw((s*1.16,-.61,47.61),X*s,.48)
    case((0,4.52,46.71),(2.86,12.9,.72),'Iron',1.15,.23,rotate(-13,'X'))
    case((0,4.58,49.06),(2.05,13.6,.81),'Red',.92,.29,rotate(12,'X'))
    cylinder((0,.85,46.32),X,.23,4.43,'Steel',8)
    loop((-3.53,.85,46.32),1.45,.16,'Yellow',rotate(90,'X'),20)
    # Reinforced rubber hose held in a spring clip.
    cylinder((0,-2.41,44.15),Y,.91,3.6,'Steel',6)
    cylinder((0,-4.31,44.15),Y,1.23,2.84,'Iron',12)
    pipe([(0,y,z) for y,z in [(-5.,44.15),(-7.1,44.),(-8.56,43.33),(-9.72,42),
          (-10.36,40.52),(-10.7,36),(-10.46,31),(-9.81,24),(-9.6,16)]],.86,'Rubber',12,X)
    for y in (-3.7,-4.4,-5.1):
        cylinder((0,y,44.15),Y,1.33,.22,'Steel',12)
    profile((0,-9.6,0),Z,[(8,1.49),(8.5,1.54),(14.6,1.17),(16,1.04),(16.9,1.02)],'Black')
    case((0,-7.7,13.21),(3.94,5.45,1.47),'Iron',.62,.21)
    cylinder((0,-9.6,13.21),Z,1.61,1.51,'Iron',16)


assets = []
for name, maker in [('Chair',chair), ('Phone',phone), ('Coffee',coffee),
                    ('Tools',tools), ('Extinguisher',extinguisher)]:
    obj = Prop(name)
    maker()
    assets.append(obj.finish())

for i, asset in enumerate(assets):
    asset.select_set(True)
    bpy.context.view_layer.objects.active = asset
    bpy.context.view_layer.update()
    target = EXPORT / (asset.name+'.fbx')
    result = bpy.ops.export_scene.fbx(filepath=str(target), use_selection=True, object_types={'MESH'},
        axis_forward='-Y', axis_up='Z', add_leaf_bones=False, bake_anim=False, apply_unit_scale=True,
        mesh_smooth_type='FACE', use_triangles=True, use_mesh_modifiers=False)
    assert result == {'FINISHED'} and target.stat().st_size > 10000, target
    asset.select_set(False)
    asset.location = (i*90.-180.,0.,0.)

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'Desk.blend'))


def preview():
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 5
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 720, 560
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new('Paper')
    scene.world.color = (.11,.14,.16)
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.type = 'ORTHO'
    bpy.ops.mesh.primitive_plane_add(size=3000)
    bpy.context.object.data.materials.append(materials['Iron'])
    lamps = []
    for color in [(1., .81, .66), (.61, .81, 1.), (.98, 1., .92)]:
        bpy.ops.object.light_add(type='AREA')
        lamp = bpy.context.object
        lamp.data.color = color
        lamps.append(lamp)
    for i, asset in enumerate(assets):
        for other in assets:
            other.hide_render = other != asset
        width = [139,40,23,31,75][i]
        focus = asset.location + Z*asset.dimensions.z*.5
        cam.location = focus + V([(-1.11,-1.6,.58), (-1.91,1.25,1.48), (-1.56,1.27,1.64),
                                  (-.47,-.75,2.5),(-2.6,-1.17,1.03)][i])*width
        cam.rotation_euler = (focus-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale = width
        for lamp, direction, intensity in zip(lamps, [(-1.1,-.8,1.7),(.52,1.21,.82),(.8,-.83,1.01)],[53,25,32]):
            lamp.location = focus + V(direction)*width
            lamp.rotation_euler = (focus-lamp.location).to_track_quat('-Z','Y').to_euler()
            lamp.data.size = .85*width
            lamp.data.energy = intensity*width**2
        scene.render.filepath = str(OUT / f"{asset.name}.png")
        bpy.ops.render.render(write_still=True)


if 'preview' in sys.argv:
    preview()

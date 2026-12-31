"""B11 furniture in centimetres. The sleeper's head is at +X, drawer fronts at -Y."""
from math import cos, exp, pi, sin, sqrt

import bmesh
import bpy

import Counter56
import Geometry


def _board(a, x, width, bottom, crown, depth, rise, colour, bevel):
    """Steam-bent crown. Bend the long spans of the moulding and panel together."""
    start = len(a.bm.verts)
    a.box((x, 0, (bottom+crown)/2), (depth, width, crown-bottom), colour, bevel)
    a.bm.verts.index_update()
    edges = [e for e in a.bm.edges if e.verts[0].index >= start and
             abs(e.verts[0].co.y-e.verts[1].co.y) > width*.8]
    a.bm.edges.index_update()
    bmesh.ops.subdivide_edges(a.bm, edges=sorted(edges, key=lambda e: e.index),
                              cuts=23, use_grid_fill=True)
    a.bm.verts.index_update()
    for v in a.bm.verts:
        if v.index >= start:
            # Both rails follow the crown. The panel retains a level bottom edge.
            weight = 1 if crown-bottom < 8 else (v.co.z-bottom)/(crown-bottom)
            v.co.z -= rise*(v.co.y/43)**2 * weight


def _frame(a):
    for side in (-1, 1):
        a.box((0, side*43.2, 28), (197, 4.2, 15), 'Oak', .74)
        a.box((0, side*45.22, 24), (193, .58, 1.14), 'Oxblood', .22)
        x = side*99.5
        high = 98 if side > 0 else 69
        rise = 9 if side > 0 else 6
        _board(a, x, 86, 23, high-3, 4.8, rise, 'Oak', .82)
        _board(a, x, 87, high-4, high, 6.8, rise, 'Oak', .96)
        _board(a, x-2.42*side, 85, high-6.5, high-5, .61, rise, 'Oxblood', .22)
        for y in (-44.5, 44.5):
            h = high-rise
            a.box((x, y, (h+16)/2), (7, 7, h-16), 'Oak', 1.16)
            a.box((x, y, h), (6.94, 6.94, 3.8), 'Oak', 1.54)
            # Turned feet, ferrule and a recessed screw retaining each side rail.
            a.rod((x,y,0), (x,y,2.1), 2.46, 'Rubber', 14)
            a.rod((x,y,1.8), (x,y,17), 2.48, 'Oak', 16, 3.41)
            a.rod((x,y,2.1), (x,y,3.8), 2.61, 'Brass', 16, 2.72)
            a.rod((x,y,14.4), (x,y,16.9), 3.48, 'Oak', 16)
            s = 1 if y > 0 else -1
            a.rod((x,y+3.4*s,29), (x,y+3.77*s,29), 1.21, 'Brass', 14)
            a.box((x,y+3.79*s,29), (1.51,.07,.24), 'Iron', angle=.4, axis='Y')
        a.hull((x,0,(high-2)/2), (7,95,high-2))
    a.box((0,0,33), (195,85,4), 'Oak', .66)
    a.box((0,0,43.3), (193,90,17.4), 'ClothIvory', 3.5)
    # Piping sewn around the upper and lower mattress edges.
    for z in (38, 48):
        first = len(a.bm.verts)
        a.box((0,0,z), (193.42,90.51,7.44), 'ClothIvory', 3.64)
        a.bm.verts.index_update()
        for v in a.bm.verts:
            if v.index >= first:
                v.co.z = z+(v.co.z-z)*.096
    a.hull((0,0,27), (192,92,54))


def _fabric(a, uv, nx, ny, position, paint):
    """Two connected skins and a bound perimeter, with a continuous weave over folds."""
    layers = []
    for side in (0, 1):
        grid = []
        for i in range(nx+1):
            row = []
            for j in range(ny+1):
                point, weave = position(i, j, side)
                v = a.bm.verts.new(point)
                uv[v] = weave
                row.append(v)
            grid.append(row)
        layers.append(grid)

    def quad(vertices, colour, smooth=True):
        if colour not in a.slots:
            a.slots.append(colour)
        f = a.bm.faces.new(vertices)
        f.material_index = a.slots.index(colour)
        f.smooth = smooth

    for i in range(nx):
        for j in range(ny):
            cell = ((i,j), (i+1,j), (i+1,j+1), (i,j+1))
            for side, grid in enumerate(layers):
                quad([grid[x][y] for x,y in (cell if side else cell[::-1])], paint(i,j))
            for k, (x,y) in enumerate(cell):
                u,v = cell[(k+1)%4]
                if (x==u and x in (0,nx)) or (y==v and y in (0,ny)):
                    lo, hi = layers
                    quad((lo[x][y],lo[u][v],hi[u][v],hi[x][y]), paint(i,j), False)


def _pillow(a, uv):
    def point(i, j, top):
        u, v = i/12-1, j/16-1
        x = 70 + 23*u*(1-.09*v**6) + 2.34*v
        y = -3 + 35*v*(1-.11*u**6) - 1.3*u
        # A hollow left by a head, with short tension creases reaching the seams.
        fill = ((1-u*u)*(1-v*v))**.45
        hollow = exp(-4.3*((u+.1)**2+(v+.17)**2))
        gathers = u**4*sin(19*v+3*u) + v**4*sin(16*u-4*v)
        seam = 55.8 + .67*sin(4*u+v) + .43*cos(6*v-u)
        if top:
            z = seam + .48 + fill*(11.7-5.8*hollow+1.91*gathers+.85*sin(5*u+4*v))
        else:
            z = seam - .48 + fill*(51.65-seam+.48)
        return (x,y,z), (23*u,35*v)
    _fabric(a, uv, 24, 32, point, lambda i,j: 'ClothIvory')


def _blanket(a, uv):
    def point(i, j, top):
        # s is distance along the unfolded cloth, including the two skirts.
        x0, s = -94+1.59*i, (j-30)*2.3
        x = x0+(.45*sin(s*.17)+1.62*cos(s*.08)+.032*s)*(i/84)**5
        h = abs(s)
        sign = -1 if s < 0 else 1
        angle = min(pi/2, max(0, (h-40)/8))
        drop = max(0, h-40-4*pi)
        drape = drop/(29-4*pi)
        # Compressed stitching and loft alternate within every quilted square.
        loft = (sin(pi*i/7)*sin(pi*j/6))**2
        ridge = sin(.157*x+.042*s) + .53*sin(.37*x-.063*s)
        ripple = (.43+.34*cos(.19*s))*ridge
        hem = min(1, i, 84-i, j, 60-j)
        depth = -.28 + .96*drape + drape*ridge*1.35
        if top:
            depth += 1.06 + hem*(.87+1.36*loft+ripple)
            depth += (i/84)**12*(2.27+.89*cos(.21*s))
        y = min(h,40)+(8+depth)*sin(angle)
        z = 44+(8+depth)*cos(angle)-drop-drape*(3.3*sin(.13*x)+1.4*cos(.22*x)-2.85*sign)
        return (x,sign*y,z), (x0,s)

    def colour(i, j):
        if i in (0, 83) or j in (0, 59):
            return 'ClothGold'
        if i in (6, 9, 10, 11, 14, 72, 75, 76, 77, 80):
            return 'ClothGold'
        if i in (8, 12, 74, 78):
            return 'ClothIvory'
        return 'ClothSlate'
    _fabric(a, uv, 84, 60, point, colour)


def bed():
    a = Geometry.Part('SM_SingleBed')
    _frame(a)
    uv = {}
    _pillow(a, uv)
    _blanket(a, uv)
    a.bm.normal_update()
    a.bm.verts.index_update()
    coords = {v.index: (x/48,y/48) for v,(x,y) in uv.items()}
    name = Counter56.finish(a, (0,0,0))
    mesh = bpy.data.objects[name].data
    # Retain the kit's planar projection on the narrow binding faces.
    surface = mesh.uv_layers['Surface']
    for f in mesh.polygons:
        if f.use_smooth and f.vertices[0] in coords:
            for loop in f.loop_indices:
                surface.data[loop].uv = coords[mesh.loops[loop].vertex_index]
    return name


def table():
    a = Geometry.Part('SM_NightStand')
    a.box((0,0,58.4), (50,45,3.2), 'Oak', .83)
    a.box((0,0,56.5), (48,43,1.42), 'Oxblood', .36)
    a.box((0,.75,33), (46,40,46), 'Iron', .47)
    a.box((0,0,10.43), (47.4,42,3.12), 'Oak', .61)
    a.box((0,20.36,33), (46.2,1.24,45), 'Oak', .39)
    for s in (-1,1):
        a.box((s*22.48,0,33), (2.43,42.4,46), 'Oak', .49)
        for t in (-1,1):
            x, y = 19.67*s, 17.12*t
            a.rod((x,y,0), (x,y,1.6), 2, 'Rubber', 14)
            a.rod((x,y,1.53), (x,y,10), 2.01, 'Oak', 16, 3.07)
            a.rod((x,y,1.44), (x,y,2.78), 2.12, 'Brass', 16, 2.29)
    for z, h in ((23.08,21.6),(41.53,14.3),(52.35,6.57)):
        a.box((0,-20.4,z), (41.69,3.1,h), 'Oak', .6)
        a.box((0,-22,z), (38.64,.52,h-2.62), 'Oak', .21)
        for s in (-1,1):
            x = 6.8*s
            a.rod((x,-22.1,z), (x,-22.64,z), 1.57, 'Brass', 16)
            a.rod((x,-22.57,z), (x,-25.5,z), .76, 'Brass', 12)
            a.rod((x,-24.12,z), (x,-25.71,z), .91, 'Nickel', 12)
        a.rod((-7.45,-25.11,z), (7.45,-25.11,z), .86, 'Brass', 16)
        a.rod((-5.7,-25.11,z), (5.7,-25.11,z), .98, 'Oxblood', 16)
    a.hull((0,0,30), (49,44,60))
    return Counter56.finish(a, (0,0,0))


def desk():
    """Writing table and a half-finished note beside a pair of envelopes."""
    a = Geometry.Part('SM_WritingTable')
    for s in (-1, 1):
        for t in (-1, 1):
            x, y = 52*s, 24*t
            a.box((x,y,35.6), (4.8,4.8,71.2), 'Oak', .41)
            a.box((x,y,2.1), (5,5,4.2), 'Brass', .33)
        a.box((52*s,0,66.1),(4.5,50,12),'Oak',.42)
    a.box((0,0,73.15), (118,60,4.3),'Oak',.72)
    a.box((0,0,71.29), (117,59,1.18),'Oxblood',.37)
    a.box((0,0,65.76),(105,47,10.64),'Iron',.48)
    for x in (-26,26):
        a.box((x,-24,66.08),(51.57,2.96,9.78),'Oak',.41)
        for t in (-1,1):
            a.rod((x+5*t,-25.1,66),(x+5*t,-28,66),.77,'Brass')
        a.rod((x-5,-28,66),(x+5,-28,66),.82,'Brass')
    a.box((-3,-3,75.44),(64,44,.37),'Verde',.12)
    for i in range(3):
        a.box((i*1.28,-2,75.76+i*.17),(21,30,.16),'Paper',angle=.072*i,axis='Z')
    for i in range(11):
        a.box((1.62+(i%3)*.65,7-i*1.62,76.21),(10+1.7*(i%4),.088,.04),'Iron',angle=.144,axis='Z')
    a.rod((-19,-3,76.14),(-12,-16,76.14),.52,'Iron')
    a.rod((-19,-3,76.14),(-19.33,-2.39,76.14),.54,'Brass',12,.085)
    for i in range(2):
        a.box((37+i,9-i*2.35,75.69+i*.54),(24,17,.51),'Ivory',.13,angle=-.2+.25*i,axis='Z')
    a.box((45,11,76.55),(3.68,4.71,.1),'Oxblood')
    a.hull((0,0,36.98),(114,56,74))
    return Counter56.finish(a,(0,0,0))


def chair():
    a = Geometry.Part('SM_WritingChair')
    for x in (-18,18):
        for y in (-18,18):
            high = 83 if y > 0 else 41
            a.box((x,y,high/2),(3.64,3.8,high),'Oak',.37)
        a.box((x,0,15),(3,36,3.4),'Oak',.26)
    a.box((0,0,40.5),(42,42,4.2),'Oak',.51)
    a.box((0,-1,44),(40,38,5.2),'ClothSlate',1.8)
    a.box((0,18,77),(40,4.16,12),'Oak',.94)
    for x in (-11,-5.5,0,5.5,11):
        a.box((x,18,56.8),(2.32,2.63,31),'Oak',.66)
    a.hull((0,0,23),(42,42,46))
    a.hull((0,18,64),(40,4.16,37))
    return Counter56.finish(a,(0,0,0))

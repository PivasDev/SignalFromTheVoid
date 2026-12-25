"""R-17 modular storage in centimetres. Both cabinets face -X.

Run in Blender 5.3 from the repository root, using factory settings in background
mode. Optional -- preview writes the review image to Saved/R17.
"""
from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from WatchmanTools import OUT, Piece, angles, barrel, block, egg, export, scene, wrap


def plate(center, size, material, roll=0):
    """Small hard-edged stampings and label inserts."""
    x, y, z = (d/2 for d in size)
    rows = [[V(center)+V((a, b*cos(roll)-h*sin(roll), h*cos(roll)+b*sin(roll)))
             for a, b in [(x, y), (-x, y), (-x, -y), (x, -y)]] for h in (-z, z)]
    part.shell(rows, material, False)


def disc(x, y, z, radius, depth, mat, n=12):
    barrel((x, y, z), (-1, 0, 0), [(0, radius), (depth, radius)], mat, n)


def bolt(x, y, z, radius=.72):
    disc(x, y, z, radius, .46, 'Steel', 8)
    plate((x-.5, y, z), (.11, radius*1.5, .18), 'Black', .61)


def frame(gear):
    """Continuous angle iron uprights, feet, shelf lips, tie plates."""
    for z in (7, 216):
        block((0, 0, z), (55, 84, 4), 'Green', .39)
        block((-27.15, 0, z), (.62, 80, 1.3), 'Iron', .16)
    for s in (-1, 1):
        for k in (-1, 1):
            block((24*k, 38*s, 2.5), (6.6, 7.5, 5), 'Iron', .35)
            block((24*k, 41*s, 111.5), (7, 2, 205), 'Green', .21)
            block((26.35*k, 38.9*s, 111.5), (2, 6, 205), 'Green', .21)
        for z in [13, 50, 92, 133, 174, 210]:
            plate((-27.4, 39*s, z), (.13, 1.8, 2), 'Steel')
        for z in range(20, 210, 8):
            plate((-27.46, 39*s, z), (.08, .86, 2.64), 'Black')
        if gear:
            block((4.4, s*38.4, 109), (41, 2.8, 190), 'Iron', .57)
            for z in [12, 73, 121, 168, 209]:
                block((0, s*40.9, z), (45, 2, 4), 'Green', .25)
        else:
            for z in [8, 49, 90, 131, 172]:
                block((0, s*40.55, z), (49, 2, 2), 'Iron', .28)
        wrap([(23, s*39, 9), (23, -s*39, 214)], 2.13, 'Iron', 6, .31, (0, 1, 0))
    if gear:
        block((22.5, 0, 111.5), (3, 76, 205), 'Iron', .48)
    else:
        for z in (49, 90, 131, 172):
            block((0, 0, z), (52, 78, 2), 'Green', .2)
            block((-25.5, 0, z-1.5), (1.9, 78, 2.4), 'Iron')
            block((-26.5, 12, z-.5), (.21, 10.5, 2.6), 'Paper', .13)
            for i in range(3):
                plate((-26.62, 9.4+i*.75, z-.5), (.07, .41, 1.74), 'Iron')


def module(lo, hi, material, handles=True):
    mid, h = (lo+hi)/2, hi-lo
    block((2, 0, mid), (37, 72, h-1), 'Black', .69)
    block((-16.8, 0, mid), (2.4, 73.5, h-.55), material, .18)
    for s in (-1, 1):
        for z in (lo+2.35, hi-2.35):
            bolt(-18, s*34.5, z)
        if handles:
            a, b = mid-min(h*.29, 8), mid+min(h*.29, 8)
            wrap([(-17, s*31.1, a), (-22, s*31.1, a), (-23.5, s*31.1, a+1.5),
                  (-23.5, s*31.1, b-1.5), (-22, s*31.1, b), (-17, s*31.1, b)],
                 .91, 'Steel', 8)


def vents(y, z, width, count):
    block((-18.36, y, z), (.9, width+1, count*2.24+1), 'Black')
    for i in range(count):
        block((-19.2, y, z+(i-(count-1)/2)*2.24), (1.75, width, 1), 'Iron', .17, 0, .3)


def meter(y, z, angle):
    block((-18.62, y, z), (1.7, 19, 14), 'Black', .6)
    block((-19.62, y, z+1), (.86, 16.4, 10), 'Rim', .38)
    block((-20.16, y, z+1.25), (.35, 15.55, 9.1), 'Paper', .13)
    block((-20.36, y, z-2.75), (.21, 14.56, .37), 'Amber', .08)
    disc(-20.2, y, z-2, .85, .49, 'Iron')
    for i in range(15):
        a = -.98+i*.14
        r = 6.3
        plate((-20.41, y-r*sin(a), z-2+r*cos(a)),
              (.12, .21, 1.23 if i%3 == 1 else .68), 'Red' if i<3 else 'Black', a)
    plate((-20.67, y-3*sin(angle), z-2+3*cos(angle)), (.2, .29, 6.6), 'Black', angle)


def dial(y, z, a):
    disc(-18, y, z, 3.61, .84, 'Steel', 16)
    barrel((-18.6, y, z), (-1, 0, 0), [(0, 3.2), (3.4, 3.2), (3.88, 2.77)], 'Black', 20)
    plate((-22.52, y-1.9*sin(a), z+1.9*cos(a)), (.16, .44, 1.5), 'Paper', a)
    for i in range(-4, 5):
        t = i*.49
        plate((-18.1, y-4.77*sin(t), z+4.77*cos(t)), (.23, .2, 1 if not i else .53), 'Paper', t)


def tape_deck():
    module(115, 173, 'Green')
    block((-18.48, 0, 144), (1.26, 58, 52), 'Iron', .51)
    # One almost-empty spool and one full spool on a single vertical deck.
    for y, r, spin in [(-14, 11.8, -.35), (14, 6.7, .55)]:
        disc(-19.1, y, 154, 13.2, .56, 'Steel', 32)
        disc(-19.64, y, 154, 12.91, .19, 'Black', 32)
        disc(-19.75, y, 154, r, 3.28, 'Leather', 32)
        disc(-22.96, y, 154, 4.65, 1.1, 'Steel', 20)
        for i in range(5):
            a = spin+i*pi*2/5
            plate((-23.68, y+6.65*cos(a), 154+6.65*sin(a)), (.74, 12.8, 2), 'Steel', a)
        ring = angles(32)+[0]
        wrap([(-23.65, y+12.9*cos(t), 154+12.9*sin(t)) for t in ring], .61, 'Steel', 6)
        disc(-24, y, 154, 3.45, .88, 'Black', 18)
        disc(-24.84, y, 154, 1.52, 1, 'Steel', 8)
        disc(-25.82, y, 154, .85, .33, 'Black', 8)
    for y in (-22, 22, -13, 13):
        z = 131 if abs(y) > 15 else 135
        disc(-19.08, y, z, 2.49, 4.5, 'Black', 16)
        disc(-23.44, y, z, 1.7, .86, 'Steel')
        disc(-24.27, y, z, .58, .22, 'Iron', 8)
    wrap([(-21.26, y, z) for y, z in [(-25.7, 154), (-24.4, 131), (-23.5, 129),
          (-21, 128.5), (-14, 132), (-10.5, 137), (10.5, 137), (14, 132), (21, 128.5),
          (23.5, 129), (24.4, 131), (20.6, 154)]], 1.22, 'Leather', 6, .23)
    block((-21.5, 0, 133.6), (6.7, 18.3, 6.3), 'Green', .61)
    block((-25, 0, 133.6), (.32, 9, 1.68), 'Paper', .15)
    for i in range(7):
        block((-21.6, -14.7+i*4.9, 123.3), (4.5, 4.44, 4.57),
              'Red' if i==6 else 'Black' if i in (5, 0) else 'Paper', .31, 0, .12)
    for s in (-1, 1):
        bolt(-19.13, s*27, 120)
        bolt(-19.13, s*27, 168)


def patchbay():
    module(54, 88, 'Iron')
    for z in (78, 84):
        plate((-18.18, 0, z), (.39, 55, 5), 'Black')
        for i in range(10):
            y = (i-4.5)*5.4
            disc(-18.28, y, z, 1.87, 1, 'Rim', 8)
            disc(-19.23, y, z, 1.17, .31, 'Black', 8)
    for i, (a, b) in enumerate([(0, 3), (2, 6), (8, 4), (9, 7), (5, 1)]):
        y0, y1 = (a-4.5)*5.4, (b-4.5)*5.4
        for y, z in [(y0, 78), (y1, 84)]:
            disc(-19.47, y, z, 1.19, 4.7, 'Red' if not i else 'Rubber', 8)
            disc(-23.77, y, z, 1.21, .66, 'Steel', 8)
        depth = 12+1.86*i
        points = [(-23.9, y0, 78)]
        for j in range(13):
            t = j/12
            points.append((-24.95-i*.32, y0+(y1-y0)*(1-cos(t*pi))*.5,
                           77+6*t-sin(t*pi)*depth))
        points.append((-23.9, y1, 84))
        wrap(points, .56, 'Red' if not i else 'Rubber', 7)


def rack():
    frame(True)
    module(10, 52, 'Green')
    for y in (-14, 14):
        vents(y, 31, 22, 13)
    patchbay()
    module(90, 114, 'Green')
    for i in range(4):
        y = -21+14*i
        meter_color = 'Amber' if i in (1, 3) else 'Black'
        dial(y, 99, -.8+i*.67)
        block((-18.36, y, 109.36), (1.25, 10.3, 4.16), 'Iron', .35)
        block((-19, y, 109.36), (.86, 7.94, 2.65), meter_color, .32)
    tape_deck()
    module(174, 197, 'Iron')
    for y in (-15, 15):
        meter(y, 185.2, .39 if y < 0 else -.7)
    for i in range(3):
        z = 180+i*5
        disc(-18, 0, z, 1.71, .98, 'Rim')
        egg((-19, 0, z), (1.17, 1.36, 1.36), 'Amber' if i==1 else 'Red', 10, 5)
    module(198, 213, 'Green', False)
    for y in (-16, 16):
        vents(y, 205.5, 26, 4)


def carton(x, y, z, width, height, color='Card'):
    depth = 40
    block((x, y, z+height/2), (depth, width, height), color, .46)
    block((x, y, z+height-2.8), (depth+1, width+1, 6), color, .33)
    plate((x, y, z+height+.21), (depth+1, 4.2, .13), 'Paper')
    plate((x-depth/2-.55, y, z+height-2.45), (.17, 4.2, 5.34), 'Paper')
    block((x-depth/2-.31, y, z+height*.44), (.72, width*.53, 8.63), 'Paper', .28)
    for i in range(3):
        plate((x-depth/2-.74, y+1.5, z+height*.44+2-i*2), (.19, width*(.34-.06*i), .45), 'Iron')
    block((x-depth/2-.22, y, z+height*.71), (.51, width*.25, 1.8), 'Black', .29)


def binder(x, y, z, color, lean=0):
    """Lean about the front axis at the foot of the spine."""
    def xyz(a, b, c):
        return x+a, y+b*cos(lean)-c*sin(lean), z+c*cos(lean)+b*sin(lean)+abs(3.7*sin(lean))
    for k in (-1, 1):
        plate(xyz(12.4, 3.31*k, 15.7), (25, .48, 31.4), color, lean)
    plate(xyz(12.3, 0, 15.7), (23.22, 6.05, 29.5), 'Paper', lean)
    plate(xyz(0, 0, 15.7), (.87, 7.11, 31.4), color, lean)
    plate(xyz(-.49, 0, 20.2), (.16, 5.42, 15.32), 'Paper', lean)
    for h in (24, 21, 18, 14):
        plate(xyz(-.63, 0, h), (.16, 4.1, .31 if h<24 else .92), 'Iron', lean)
    disc(*xyz(-.39, 0, 6.72), 1.91, .31, 'Steel', 12)
    disc(*xyz(-.68, 0, 6.72), 1.4, .21, 'Black', 12)


def files():
    frame(False)
    rng = Random(17)
    for y in (-17.8, 17.8):
        carton(-1, y, 9, 33, 33)
    for idx, color in enumerate(['Green', 'Green', 'Blue', 'Green', 'Iron']):
        binder(rng.uniform(-21, -18), -31+idx*7.73, 50, color)
    carton(-1, 19.85, 50, 29.2, 31)
    carton(-2.1, -15.6, 91, 37, 27)
    for i in range(3):
        binder(-18.7+i*1.1, 7.5+i*7.77, 91, 'Blue')
    binder(-18.8, 33.6, 91, 'Red', .108)
    for i in range(6):
        binder(rng.uniform(-21, -18), -31.5+i*7.65, 132, 'Red' if i in (0, 1) else 'Green')
    binder(-20.14, 24, 132, 'Green', .31)
    for i in range(3):
        a = rng.uniform(-.078, .078)
        y, x = rng.uniform(20.3, 21.4), rng.uniform(-7.2, -4)
        # Worn frequency logbooks, cloth cover and exposed paper block.
        block((x, y, 175.4+4.8*i), (30.2, 22.4, 4), 'Paper', .35, a)
        for s in (-1, 1):
            block((x, y, 175.4+4.8*i+s*2.19), (31.3, 23.5, .39),
                  'Green' if i==1 else 'Red', .13, a)
    carton(-1.8, -13, 173, 42, 32)


parts = []
for name, build in [('Rack', rack), ('Files', files)]:
    part = Piece(name, (0, 0, 0))
    build()
    obj = part.finish()
    parts.append(obj)
    bounds = [(min(v[i] for v in part.verts), max(v[i] for v in part.verts)) for i in range(3)]
    print(name, bounds)
    for actual, target in zip(bounds, [(-27.5, 27.5), (-42, 42), (0, 218)]):
        assert all(abs(x-y)<.01 for x, y in zip(actual, target)), (name, actual, target)
    obj.location.y = 48 if name=='Rack' else -48
export(parts, "Storage")


if "preview" in sys.argv:
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 6
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.resolution_x = 1030
    scene.render.resolution_y = 1140
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.color = (.14, .14, .14)
    def position(obj, p):
        obj.location = p
        obj.rotation_euler = (V((0, 0, 110))-V(p)).to_track_quat('-Z', 'Y').to_euler()
    for p, energy in [((-200, 120, 210), 790000), ((-160, -110, 130), 480000), ((100, -70, 285), 700000)]:
        bpy.ops.object.light_add(type='AREA')
        lamp = bpy.context.object
        position(lamp, p)
        lamp.data.energy = energy
        lamp.data.size = 100
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    position(camera, (-410, 95, 153))
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 249
    scene.render.filepath = str(OUT / "StoragePreview.png")
    bpy.ops.render.render(write_still=True)

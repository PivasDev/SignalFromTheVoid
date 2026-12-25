"""Build the R-17 night operator in Blender 5.3. No source assets required.

From the project root with Blender in background factory mode, run
    blender -b --factory-startup -t 3 --python-exit-code 1 -P Scripts/R17/Watchman.py
Append -- preview to render a local model sheet as well. One unit is a centimetre.
The source contains the assembled pose. Each exported FBX has its joint at zero.
FBX conversion to UE defaults mirrors Y, leaving +X forward and +Z up.
"""
from math import cos, pi, sin
import sys
from pathlib import Path

import bpy
from mathutils import Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from WatchmanTools import OUT, Piece, angles, barrel, block, egg, export, garment, scene, wrap


def harness():
    # Loose crossover tunic with a storm flap over the zipper.
    garment([(85, -3, 0, 12, 20), (86, -2, 0, 15, 22), (88, -2, 0, 15, 22),
             (92, -2, 0, 15, 21), (96, -1, 0, 14, 22), (99, 0, 0, 14.5, 21),
             (102, 0, 0, 12.8, 19.2), (105, 0, 0, 12, 18),
             (109, -1, 0, 12.6, 18), (111, -1, 0, 14.8, 20), (113, -1, 0, 15.2, 20),
             (115, -.5, 0, 13.7, 19), (117, -1, 0, 15.1, 20), (119, -1, 0, 13.9, 18.7),
             (123, -1, 0, 13, 19.2), (126, -1, 0, 14.1, 20), (129, -1, 0, 13.5, 20),
             (134, 0, 0, 14.7, 21), (140, 0, 0, 15.7, 22.5), (146, .3, 0, 16.4, 23.7),
             (151, 1, 0, 15.9, 24), (155, 1.9, 0, 15, 25), (159, 2.8, 0, 13, 24),
             (162, 3, 0, 11.8, 20), (165, 4.4, 0, 10, 14), (166, 5, 0, 9, 11)],
            'Cloth', 32, .86, 1.5, .92)
    garment([(99, 0, 0, 14.7, 21.6), (100, 0, 0, 15, 22), (105, 0, 0, 14, 21),
             (106, 0, 0, 13.8, 20.8)], 'Leather', 28, shape=.93)
    block((15, 0, 102.8), (2, 11, 6.2), 'Iron')
    block((16.1, 0, 102.8), (1, 8, 4), 'Leather')
    block((16.8, 2.3, 102.8), (.8, 5.8, .6), 'Iron')
    zipline = [(14, 0, 109), (14.6, 0, 112), (13.7, 0, 117), (12.6, 0, 123),
               (13.7, 0, 130), (15.9, 0, 141), (17.4, 0, 151), (17, 0, 156), (14.7, 0, 162)]
    wrap(zipline, 1.8, 'Green', 8, .52, (0, 1, 0))
    wrap([(x+.88, -.35, z) for x, y, z in zipline], .25, 'Iron', 6)
    # Rolled hood gathered at neck and throat. Mouthpiece must turn above the rim.
    garment([(153, 3, 0, 12, 14), (157, 3, 0, 16.1, 17),
             (159, 3, 0, 16, 16), (162, 3, 0, 15, 16),
             (164, 4, 0, 16, 17), (166, 5, 0, 15, 15), (168, 5, 0, 14, 14.4),
             (170, 6, 0, 13.8, 14), (171, 6, 0, 13.5, 13), (171.2, 6, 0, 9, 8)],
            'Green', 30, .84, .9)
    garment([(164, 7, 0, 10, 10), (171, 8, 0, 10.3, 10), (179, 10, 0, 8, 8)],
            'Rubber')
    for s in (-1, 1):
        strap = [(10.5, 14, 101), (11, 13.3, 112), (9.48, 12.7, 121), (11.3, 13, 133),
                 (13.6, 13.5, 142), (14.2, 14, 150), (14.85, 16, 156), (13.1, 17, 160),
                 (9, 17.5, 162.7), (1, 17, 164.2), (-5, 16, 162.4), (-10, 15, 158),
                 (-13, 14, 150), (-15, 10, 127), (-12, 12, 103)]
        wrap([(x+.65 if x>9 else x, s*y, z) for x, y, z in strap],
             2.75, 'Leather', 10, .35, (-.51, s, 0))
        for z, x, y in [(148, 14, 14), (121, 11, 12.8)]:
            block((x, s*y, z), (2, 6.8, 4.7), 'Iron', .4, s*.45)
            block((x+.9, s*(y+.5), z), (1.2, 5.3, 3.1), 'Leather', .2, s*.45)
            block((x+1.5, s*(y+.8), z), (.7, 5.8, .65), 'Iron', .16, s*.45)
        # Twin flap pouches.
        block((10.8, 15*s, 97.5), (8, 13, 15), 'Leather', 1.4, s*.72)
        block((13.4, 17*s, 101.8), (3.2, 13.5, 6), 'Green', .7, s*.72)
        block((14.4, 18*s, 98.7), (2.1, 3, 7.7), 'Leather', .35, s*.72)
        egg((15.2, 18.9*s, 97), (.72, .71, .73), 'Iron', 8, 5)
        # Acute armpit folds under the sleeve heads.
        for j in range(2):
            wrap([(10, s*19, 148-j*4), (12, s*16, 145-j*4),
                  (14, s*10, 142-j*5), (15, s*5, 142-j*6)], [.3, .89, .68, .17], 'Cloth', 7)
    # Stamped 17 on a hanging identity plate.
    wrap([(14, 7, 156), (17, 4, 148), (18, 5, 139), (18, 6.5, 139), (17, 9, 148), (14, 12, 155)],
         .23, 'Iron', 6)
    block((17, 6.3, 135.9), (1.2, 8, 7.4), 'Iron', .36, .23, .13)
    block((17.7, 6.45, 135.85), (.5, 7, 6.1), 'Green', .17, .23, .13)
    for y, z, w, h in [(-1.55, 0, .65, 4), (-1.97, 1.27, .77, .56), (1.1, 1.65, 2.55, .6)]:
        block((18.2-y*.23+z*.13, 6.6+y, 135.85+z), (.27, w, h), 'Ivory', .07, .23, .13)
    wrap([(17.9, 8.82, 137.42), (17.87, 6.95, 133.91)], .36, 'Ivory', 6)


def pack():
    # Backpack transmitter, with a protected aerial, spare battery, vent and patch leads.
    block((-17, 0, 135), (11, 31, 44), 'Leather', 1.9, 0, -.04)
    block((-22, 0, 139), (10, 27, 35), 'Green', 1.8)
    block((-27, 0, 145), (2.6, 24, 19), 'Iron', .6)
    block((-28.4, 0, 145), (1, 22, 16), 'Rubber', .4)
    for i in range(8):
        block((-29, -4, 139+1.7*i), (1.5, 10.5, .88), 'Green', .2)
    for i, y in enumerate([3, 7]):
        barrel((-29, y, 149), (-1, 0, 0), [(0, 1.4), (1, 1.4), (1.4, 1.1)], 'Iron')
        egg((-30, y, 149), (.9, 1, 1), 'Amber' if i else 'Rubber', 10, 5)
    for z in (127, 152):
        block((-23, 0, z), (10.4, 28, 2.3), 'Leather', .5)
    block((-26, 0, 120), (6, 30, 11), 'Green', 1.1)
    block((-29, 0, 120), (1.2, 7, 6.3), 'Iron')
    block((-29.7, 0, 120), (1, 4, 4), 'Rubber')
    for s in (-1, 1):
        wrap([(-20, s*12, 120), (-22, s*17, 114), (-20, s*18, 108),
              (-13, s*20, 104), (-9, s*21, 101), (-2, s*21, 101)], .98, 'Rubber', 8)
    base = (-21, -9, 152)
    barrel(base, (-.14, -.09, 1), [(0, 2.1), (6, 2.1), (7, 1.7), (15, 1.2), (16, .81)], 'Rubber')
    barrel(base, (-.14, -.09, 1), [(12, .5), (43, .36), (44, .29)], 'Iron', 8)
    barrel(base, (-.14, -.09, 1), [(42, .59), (44, .6), (44.5, .3)], 'Rubber', 8)
    # Air line attached to the suit, ending in a socket beneath the mask.
    tube = [(23, 0, 168), (26, 0, 164), (28, 0, 157), (29, -2, 149),
            (29, -5, 142), (28, -10, 136), (25, -14, 133),
            (21, -17, 132), (17, -18, 132), (14, -18, 133)]
    waypoints, ribs = [], []
    for a, b in zip(tube, tube[1:]):
        length = (V(a)-V(b)).length
        count = max(1, round(length/1.75))
        for i in range(count):
            for f, r in [(0, 2.53), (.17, 2.95), (.63, 3), (.76, 2.55)]:
                waypoints.append(V(a).lerp(V(b), (i+f)/count))
                ribs.append(r)
    wrap(waypoints, ribs, 'Rubber', 12)
    barrel((13, -17, 132), (.93, -.3, -.06), [(-4, 4), (2, 4.2), (3, 3.9), (3.7, 3.3)], 'Iron')
    barrel((25, 0, 163), (.38, 0, -.91), [(-4, 3.25), (1.5, 3.25), (2, 3)], 'Iron')


def mask():
    garment([(166, 10, 0, 8, 8), (169, 10, 0, 10.6, 10.1), (172, 10, 0, 12, 11.8),
             (176, 9, 0, 12.5, 12.1), (181, 8, 0, 13, 12.5), (185, 7.5, 0, 13.7, 12.5),
             (189, 7.8, 0, 12.5, 11.6), (192, 8, 0, 10, 9.9), (194, 8, 0, 6, 6),
             (194.5, 8, 0, 3.2, 3)], 'Cloth', 28, .41, .3)
    garment([(165, 18.5, 0, 4, 4), (167, 18.5, 0, 6.2, 5.7), (172, 17.8, 0, 6.3, 7.1),
             (176, 17.6, 0, 5.5, 9.5), (182, 16, 0, 6.1, 10.7), (186, 15.6, 0, 5.1, 9.1),
             (188, 15, 0, 3.3, 7.8), (189, 15, 0, 1, 4)], 'Rubber', 24, shape=.87)
    wrap([(18, 0, 186), (21, 0, 182), (22.5, 0, 177), (23, 0, 174)], [1.7, 2, 2.6, 3.1], 'Rubber')
    barrel((22, 0, 171), (.68, 0, -.73), [(-1, 4.4), (2, 4.7), (3.1, 4.5), (4, 3.5)], 'Green')
    barrel((22, 0, 171), (.68, 0, -.73), [(2, 4.85), (2.9, 4.85)], 'Iron')
    for s in (-1, 1):
        c = V((18.4, s*5.5, 181.1))
        u = V((1, s*.31, -.08)).normalized()
        barrel(c, u, [(-2, 5.8), (2, 5.9), (3.3, 5.6), (4.1, 4.95)], 'Rubber', 24)
        barrel(c, u, [(3.5, 5.3), (4.1, 5.4), (4.5, 5.1), (4.7, 4.79)], 'Iron', 24)
        barrel(c, u, [(4.55, 4.36), (4.9, 4.2), (5.3, 3.5), (5.4, 2.4)], 'Glass', 24)
        x_axis = u.cross(V((0, 0, 1))).normalized()
        y_axis = u.cross(x_axis)
        for a in angles(8):
            stud = c+4.65*u+4.8*(cos(a)*x_axis+sin(a)*y_axis)
            barrel(stud, u, [(-.37, .29), (.12, .28)], 'Black', 6)
        # Intake valve and punched radial slots.
        v = V((.67, .67*s, -.26)).normalized()
        valve = V((21.1, s*5.5, 172.7))
        barrel(valve, v, [(-1.8, 3.2), (1.6, 3), (2.1, 2.58)], 'Green', 16)
        barrel(valve, v, [(2, 2.3), (2.2, 2.25)], 'Black', 16)
        barrel(valve, v, [(2.15, .9), (2.4, .81)], 'Iron', 12)
        r = v.cross(V((0, 0, 1))).normalized()
        for a in angles(7):
            q = cos(a)*r+sin(a)*v.cross(r)
            wrap([valve+2.25*v+q*.6, valve+2.18*v+q*2.32], .17, 'Green', 5)
        if s == 1:
            # One functioning amber pickup, one empty dark eyepiece.
            barrel(c, u, [(5, 3), (6, 3.1), (6.5, 2.8)], 'Black', 20)
            barrel(c, u, [(6.4, 2.26), (6.76, 2.22)], 'Amber', 20)
            barrel(c, u, [(6.6, 1.78), (6.9, 1.7)], 'Glass', 20)
            barrel(c, u, [(6.8, .85), (7.12, .7)], 'Amber', 16)
        # Retaining straps run beneath headset, down to jaw.
        wrap([(18, s*6, 175), (14, s*10, 173), (9, s*11, 172), (4, s*10, 174), (-1, s*8, 178)],
             1.55, 'Leather', 8, .33, (0, 0, 1))
        wrap([(18, s*7, 185), (12, s*12.3, 184), (5, s*12.5, 183), (-1, s*9, 182),
              (-5.2, s*4, 181), (-5.3, 0, 181)], 1.88, 'Leather', 8, .32, (0, 0, 1))
        wrap([(17.4, s*7, 185.2), (15.6, s*8.8, 188.2), (11, s*8.3, 192.7),
              (7, s*7, 193.25), (1, s*6.5, 191.1), (-3.5, s*5.7, 186)],
             1.42, 'Leather', 8, .41, (0, 1, 0))
        block((16.8, s*8.63, 187.9), (1.85, 3.3, 1.47), 'Iron', .32, s*.64, -.89)
        # Heavy circumaural radio cups with an adjustable yoke.
        ear = V((6, s*11, 179))
        axis = (0, s, 0)
        barrel(ear, axis, [(-2, 5), (0, 6.7), (2, 6.7), (3, 6.2)], 'Rubber', 18)
        barrel(ear, axis, [(2, 6.3), (3.5, 6.4), (5, 5.95), (6, 4.9)], 'Green', 18)
        barrel(ear, axis, [(5.8, 4.4), (6.1, 4.4)], 'Iron', 18)
        barrel(ear, axis, [(6, 3.9), (6.8, 3.23)], 'Black', 18)
        for k in (-1, 1):
            wrap([(6+k*5.9, s*15, 179), (6+k*5.9, s*15, 183), (6+k*3, s*15, 187),
                  (6, s*15, 187)], .56, 'Iron', 8)
            egg((6+k*5.85, s*15.3, 179), (1, .8, 1), 'Iron', 8, 5)
        block((6, s*14.2, 188.5), (4.6, 2.4, 4), 'Rubber', .5)
        wrap([(18, s*6, 172), (18, s*9, 171), (14, s*12, 168), (9, s*14, 168), (6, s*15, 174)],
             .6, 'Black', 7)
    band = [(6, 15*cos(a*pi/12), 186+10.4*sin(a*pi/12)) for a in range(13)]
    wrap(band, 2.4, 'Leather', 8, .39)
    wrap([(x, y, z+.9) for x, y, z in band], 1, 'Iron', 8, .35)


def sleeve(s):
    garment([(112, 5, 30*s, 4.5, 4.8), (114, 4, 30*s, 7.2, 7), (118, 4, 30*s, 8.1, 8),
             (121, 3, 30*s, 8.5, 7.7), (123, 3, 30*s, 7, 7),
             (125, 3, 30*s, 8.5, 7.7), (127, 3, 30*s, 8.2, 7.4), (129, 3, 30*s, 7.7, 7.3),
             (132, 3, 29*s, 8.7, 7.8), (137, 3, 28*s, 8.7, 8.1), (141, 3, 27.5*s, 8.4, 8.8),
             (144, 3, 27*s, 9.2, 9), (146, 3, 26.4*s, 8.8, 8.8), (148, 3, 26*s, 9.8, 9.8),
             (151, 3, 25*s, 10.3, 10.3), (155, 3, 24*s, 10.1, 10.1), (159, 3, 23*s, 8.1, 8.5),
             (161, 3, 22*s, 6, 6.8), (162, 3, 21*s, 3, 4)],
            'Cloth', 20, .74, s*.5)
    if s == -1:
        garment([(134, 3, 28.7*s, 9.4, 8.9), (135, 3, 28.5*s, 9.9, 9.1),
                 (141, 3, 27.5*s, 9.9, 9.9), (142, 3, 27.3*s, 9.5, 9.8)],
                'Red', 20, .31)
        garment([(135.1, 3, 28.5*s, 10.1, 9.3), (136.6, 3, 28.2*s, 10.1, 9.6)],
                'Ivory', 20)
    wrap([(-1, 30*s, 157), (-3, 33*s, 152), (-4.4, 32*s, 145),
          (-5, 31.3*s, 138), (-5.4, 31*s, 127), (-4, 33*s, 117)], .42, 'Cloth', 6)
    egg((-2, 30*s, 119), (4, 7.1, 9.3), 'Leather', 14)


def gauntlet(s):
    # Right gauntlet carries a strap. Both hands stop just above the knees.
    garment([(84, 13, 29*s, 3.8, 3.5), (86, 13, 29*s, 4.5, 4),
             (88, 13, 29*s, 4.6, 4.5), (90, 12.5, 29*s, 5.7, 4.9), (92, 12, 29*s, 5, 4.6),
             (94, 12, 29*s, 5.9, 5.8), (98, 10.5, 29*s, 6.1, 5.9), (104, 8, 29*s, 7, 6.8),
             (109, 6, 30*s, 7.4, 7.1), (112, 5, 30*s, 8, 7.6),
             (114, 4, 30*s, 8.8, 8.2), (115, 4, 30*s, 8.8, 8.3), (116, 4, 30*s, 8.3, 8),
             (119, 4, 30*s, 6, 6), (123, 4, 30*s, 4.3, 4.5)], 'Rubber', 18, .41, s*1.2)
    garment([(106, 7, 29.6*s, 8.1, 7.7), (109, 6, 30*s, 8.2, 7.7)],
            'Leather', 18)
    block((14.9, 30*s, 107.5), (1.1, 4.8, 4), 'Iron', .35, 0, -.29)
    garment([(71, 16, 29*s, 4.7, 2.1), (73, 15.8, 29*s, 5.5, 2.6),
             (77, 15.9, 29*s, 5.8, 3.2), (81, 15.1, 29*s, 5.3, 3.5),
             (84, 14.6, 29*s, 4.2, 3.5), (87, 13, 29*s, 4.3, 3.6)], 'Rubber', 16, .2)
    wrap([(18, 29*s, 82), (20.7, 28*s, 79.5), (22.8, 26*s, 77.7), (23.8, 24*s, 75),
          (23.7, 22*s, 72.7), (23.3, 21.5*s, 72.4)], [2.4, 2.3, 1.75, 1.71, 1.22, .69], 'Rubber', 10)
    for i, length in enumerate([8, 10, 11.6, 10.9]):
        x = 12.1+2.65*i
        z = 72+abs(2-i)*.49
        curl = 1.27-.15*i+.15*s
        tip = x+(i-1.5)*.59
        wrap([(x-.7, 31*s, 77.6), (x, 30*s, z+2), (x, 29.6*s, z),
              (tip, 29*s, z-length*.42), (tip+.2, (29-2.1*curl)*s, z-length*.71),
              (tip+.1, (29-4.6*curl)*s, z-length*.92), (tip, (29-5.1*curl)*s, z-length)],
             [1, 1.53, 1.39, 1.33, 1.3, 1.02, .5], 'Rubber', 9)
        wrap([(x-1.4, 32*s, 81), (x, 32*s, 77.5), (x, 31*s, 74)],
             [.13, .35, .16], 'Rubber', 6)


def thigh(s):
    garment([(44, 3, s*11, 6.1, 6.8), (46, 3, s*11, 8.7, 8.7), (50, 3, s*11, 9.2, 9.5),
             (53, 3, s*11, 9.8, 9.8), (55, 3, s*11, 9, 9.1), (58, 2, s*11, 9.9, 9.7),
             (60, 2, s*11, 9.6, 9), (63, 1, s*11, 10, 9), (68, 1, s*11, 11, 9.7),
             (76, 1, s*11, 12, 10.3), (83, 0, s*11, 13, 10.6),
             (87, 0, s*10, 12.5, 11.7), (95, 0, s*10, 13, 11), (101, 0, s*11, 10.5, 9)],
            'Green', 20, .91, s*1.8)
    block((.3, s*20.7, 74), (13.6, 4.6, 17), 'Cloth', 1.4, -.04*s)
    block((.3, s*22.1, 79.5), (14, 4.5, 5.6), 'Green', .98, -.04*s)
    for x in (-3.7, 4.3):
        block((x, s*23.1, 77.2), (2.4, 2.5, 6), 'Leather', .53)
    # Flexible knee patches overlap the boot tops at a bend.
    garment([(45, 9.2, s*11, 3, 6), (48, 9.8, s*11, 4.6, 8.3),
             (53, 9.5, s*11, 5, 8.6), (57, 9.7, s*11, 4.3, 8.4), (60, 9.5, s*11, 3, 6.1)],
            'Leather', 16, shape=.78)


def boot(s):
    garment([(31, -.8, s*11, 7.5, 7.5), (34, -.8, s*11, 9.7, 8.9), (36, 0, s*11, 10.3, 9.7),
             (38, .7, s*11, 9.8, 9.2), (40, 1, s*11, 9.2, 9.3), (42, 2, s*11, 10, 10),
             (45, 3, s*11, 9.5, 9.5), (48, 3, s*11, 9.1, 9), (51, 3, s*11, 8.2, 8),
             (55, 3, s*11, 7, 7)], 'Green', 18, .64, s*1.7)
    garment([(3, 7, s*11, 16.8, 7.5), (4.7, 7, s*11, 16.4, 7.4),
             (7.4, 7, s*11, 16, 7.2), (9, 6.1, s*11, 15, 6.8), (10, 4.4, s*11, 13.6, 6.4),
             (11.4, 1.8, s*11, 10.1, 6.5), (13, 0, s*11, 8, 6.4), (15, 0, s*11, 8.6, 6.9),
             (17, -.3, s*11, 7.8, 6.7), (19, -.7, s*11, 8.6, 7.1),
             (25, -.9, s*11, 8.9, 7.5), (30, -.9, s*11, 9.6, 8.7),
             (32, -.9, s*11, 10, 9.1), (34, -.9, s*11, 10.2, 9.4)],
            'Leather', 22, .33, -.7*s, .72)
    garment([(1.2, 7.1, s*11, 17.1, 7.7), (1.6, 7.1, s*11, 17.5, 8),
             (3.9, 7.1, s*11, 17.5, 8), (4.4, 7.1, s*11, 17.1, 7.7)], 'Rubber', 22, shape=.67)
    garment([(30, -.9, s*11, 10, 9.2), (31, -.9, s*11, 10.3, 9.7),
             (34, -.9, s*11, 10.7, 9.8), (34.5, -.9, s*11, 10.3, 9.6)], 'Rubber', 18, shape=.71)
    for x in (-7, -3, 5, 9, 13, 17, 21):
        block((x, s*11, .83), (2.6, 14.6 if -5 < x < 19 else 11.5, 1.66), 'Rubber', .3)
    for i in range(6):
        x, z = 9.2+(1 if not i else 0)-.11*i, 11+3.13*i
        for j in (-1, 1):
            wrap([(x-2, s*11+3*j, z), (x-.4, s*11, z+1.6),
                  (x-2, s*11-3*j, z+3.13)], .41, 'Rubber', 6)
            barrel((x-2, s*11+3*j, z), (1, .25*j, 0), [(-.7, .82), (.55, .75)], 'Leather', 8)


jobs = [("Torso", (0, 0, 98), lambda: (harness(), pack()), ()),
        ("Head", (9, 0, 166), mask, ())]
for sign, suffix in [(1, "L"), (-1, "R")]:
    jobs.extend([("Arm"+suffix, (4, sign*25, 155), sleeve, (sign,)),
                 ("Hand"+suffix, (4, sign*30, 119), gauntlet, (sign,)),
                 ("Leg"+suffix, (0, sign*11, 98), thigh, (sign,)),
                 ("Boot"+suffix, (3, sign*11, 51), boot, (sign,))])

parts = []
for label, pivot, build, args in jobs:
    part = Piece("Warden" + label, pivot)
    build(*args)
    parts.append(part.finish())

export(parts, "Watchman")


def preview():
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 6
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 780
    scene.render.resolution_y = 980
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("Grey")
    scene.world.color = (.16, .19, .21)
    def aim(ob, pos, target):
        ob.location = pos
        ob.rotation_euler = (V(target)-V(pos)).to_track_quat('-Z', 'Y').to_euler()
    for position, power, color in [((120, 140, 240), 650000, (1, .88, .78)),
                                   ((10, -170, 170), 330000, (.56, .7, 1)),
                                   ((-130, 10, 250), 820000, (.6, .9, 1))]:
        bpy.ops.object.light_add(type='AREA')
        light = bpy.context.object
        light.data.energy = power
        light.data.color = color
        light.data.size = 90
        aim(light, position, (2, 0, 116))
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.type = 'ORTHO'
    for view, pos, focus, width in [('Front', (390, 90, 135), (0, 0, 98), 216),
                                    ('Mask', (290, -185, 203), (10, 0, 154), 109),
                                    ('Back', (-300, 180, 152), (0, 0, 98), 216)]:
        aim(cam, pos, focus)
        cam.data.ortho_scale = width
        scene.render.filepath = str(OUT / f"Watchman{view}.png")
        bpy.ops.render.render(write_still=True)


if "preview" in sys.argv:
    preview()

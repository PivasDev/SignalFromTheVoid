"""B07–08 original props in centimetres. Run in Blender 5.3 with --background
--factory-startup --disable-autoexec --python-exit-code 5 --python <this file>.
The operator looks along Blender +Y. FBX import mirrors the Y axis for UE.
"""
import json
from math import cos, sin, pi
from pathlib import Path
import sys

import bmesh
import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'Checkpoint'), str(HERE.parent/'Kit')]
import Geometry
import Counter56
import Export56
import LineRack56

OUT = Export56.checked(HERE.parents[2]/'Saved/Descent56/Exchange')


def legends(name, labels, rows=16):
    """Add the authored FText faces without baking any language into a texture."""
    obj = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    surface = bm.loops.layers.uv['Surface']
    contact = bm.loops.layers.uv['Contact']
    for index, x, y, z, width, height, paint in labels:
        slot = 'MI_' + paint
        if slot not in obj.data.materials:
            obj.data.materials.append(bpy.data.materials.get(slot) or bpy.data.materials.new(slot))
        cols = 4
        points = ((0,0), (1,0), (1,1), (0,1))
        cap = index >= 100
        f = bm.faces.new([bm.verts.new((x+(u-.5)*width, y+(v-.5)*height, z) if cap else
                                       (x+(u-.5)*width, y, z+(v-.5)*height)) for u, v in points])
        f.material_index = obj.data.materials.find(slot)
        for loop, (u, v) in zip(f.loops, points):
            if cap:
                glyph = index - 100
                loop[surface].uv = ((glyph%32+u)/32,1-(12+glyph//32+1-v)/16)
            else:
                loop[surface].uv = ((index%cols+u)/cols, 1-(index//cols+1-v)/rows)
            loop[contact].uv = (2027/2048, 37/2048)
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return name


def finish(a, labels=()):
    return legends(Counter56.finish(a, (0,0,0)), labels)


def rivet(a, x, y, z, radius=.57):
    a.rod((x,y+.16,z), (x,y-.14,z), radius, 'Nickel', 12)
    a.box((x,y-.15,z), (1.45*radius,.045,.27*radius), 'Rubber', angle=(x+z)%pi, axis='Y')


def workbench():
    a = Geometry.Part('SM_DispatchDesk')
    # Oak writing surface with steel edges and continuous cable chase.
    a.box((0,0,81.85), (258,116,4.3), 'Oak', .79)
    a.box((0,0,77.7), (254,111,4), 'Olive', .67)
    a.box((0,-57.91,80.4), (257,.63,1.22), 'Nickel', .28)
    a.box((0,45,65), (186,9,22), 'Iron', .7)
    a.hull((0,0,79.8),(258,116,8.4))
    a.hull((0,45,65),(186,9,22))
    for side in (-1, 1):
        x = side*91
        a.box((x,0,5), (53,96,10), 'Iron', 1)
        a.box((x,0,42), (59,103,67.5), 'Verde', 1.4)
        a.hull((x,-1,37.85), (59,105,75.7))
        for i in range(3):
            z = 20 + i*21.35
            a.box((x,-51.8,z), (54.8,2.4,20), 'Olive', .58)
            a.box((x,-53,z+3.7), (18,.7,5.4), 'Brass', .33)
            a.box((x,-53.4,z+3.7), (16,.22,4), 'Paper', .08)
            for s in (-1, 1):
                a.rod((x+s*9,-53,z-3), (x+s*9,-57,z-3), .87, 'Nickel', 10)
            a.rod((x-9,-57,z-3), (x+9,-57,z-3), 1.03, 'Bakelite', 16)
            a.rod((x+21,-53,z+2), (x+21,-53.68,z+2), 1.64, 'Brass', 20)
            a.box((x+21,-53.7,z+2), (.43,.08,1.96), 'Rubber')
    # Paper stock, signed-out log and worn guide rails to the left.
    for i in range(3):
        z = 84.4 + i*9.5
        a.box((-81,12,z), (54,55,.75), 'Steel', .31)
        a.box((-81,12,z+3), (49,54,4.76), 'Paper', .16, angle=(i-1)*.056, axis='Z')
        for side in (-1, 1):
            a.box((-81+side*26.73,12,z+4.71), (.53,55,9.5), 'Olive', .23)
        for j in range(4):
            a.box((-81,12,z+5.44+j*.41), (49.3-j*.17,54.2,.27), 'Ivory' if j%2 else 'Paper',
                  angle=(i-j)*.033, axis='Z')
    a.hull((-81,12,98), (54,55,28))
    # Vertical filing dividers, binders and numbered spine pockets on the right.
    for x in (63, 117):
        a.box((x,21,106), (1,46,44), 'Iron', .32)
    a.box((90,21,84.6), (54,46,1.2), 'Iron', .42)
    a.hull((90,21,106), (55,46,44))
    for i in range(7):
        x = 68+i*7.2
        y = 17 + (3*i)%4
        color = ['Olive','Oxblood','Iron','Bakelite'][i%4]
        a.box((x,y,104.8), (6.98,33,39.2), color, .68)
        a.box((x,y+.3,124.29), (5.51,30.6,.41), 'Paper')
        a.box((x,y-16.51,112), (4.65,.18,18), 'Cream', .08)
        a.rod((x,y-16.5,92), (x,y-16.84,92), 1.76, 'Brass', 20)
        a.rod((x,y-16.84,92), (x,y-16.91,92), 1.36, 'Rubber', 20)
    # Narrow integral canopy. Its emitting strip and the aimed source share a footprint.
    for side in (-1,1):
        x = side*52
        a.box((x,47,139), (4.4,5.8,110), 'Olive', .7)
        a.box((x,13,194), (4.4,72,5.8), 'Olive', .68)
        a.rod((x,45,168), (x,21,192), 1.87, 'Nickel')
        a.rod((x-3,46,191), (x+3,46,191), 4.05, 'Steel', 18)
        a.hull((x,47,139), (4.4,5.8,110))
    a.box((0,-26,194), (118,23,9), 'Verde', 1.21)
    a.box((0,-26,189.32), (116,22,1.14), 'Nickel', .43)
    a.box((0,-26,188.45), (107,16,1.26), 'Iron', .54)
    a.box((0,-26,187.54), (94,12,1), 'Bulb', .46)
    a.hull((0,-26,192), (118,23,10))
    for x in (-55,-45,45,55):
        rivet(a,x,-37.5,194,.76)
    # Furniture tags, a ruled top sheet, stamp and two-carbon ink pad.
    labels = [(2,0,-37.68,194.32,61,9.95,'TXLetter')]
    for x in (-91,91):
        for i in range(3):
            labels.append((23-i,x,-53.62,23.7+i*21.35,16.9,4.4,'TXInk'))
    for i in range(7):
        x, y = 68+i*7.2, 17+(3*i)%4
        for line in range(1+i%3):
            a.box((x,y-16.64,117-line*1.6),(3.86,.11,.52),'Oxblood')
        a.box((x,y-16.65,106),(2.89,.12,1.31),'Iron')
    for j in range(11):
        a.box((-81,28-j*3.48,110.232),(42,.135,.086),'Steel')
    for x in (-102,-94,-75,-60):
        a.box((x,10.6,110.232),(.126,35,.078),'Steel')
    a.box((-81,36,110.07),(13,4,.86),'Iron',.18)
    a.box((-81,36.8,110.52),(8.44,2,.63),'Steel',.19)
    a.box((-81,36.8,110.86),(5.16,.54,.11),'Rubber')
    a.box((74,-30,85.47),(23,16,2.93),'Iron',.53,angle=-.12,axis='Z')
    a.box((74,-30,86.99),(21,14,.32),'Oxblood',.13,angle=-.12,axis='Z')
    a.box((74,-30,88.13),(15,8.48,2),'Oak',.48,angle=.14,axis='Z')
    a.rod((74,-30,89),(74,-30,90.13),3.24,'Brass',18)
    a.rod((74,-30,90),(74,-30,96),1.96,'Bakelite',20,1.19)
    a.rod((74,-30,95.74),(74,-30,100.55),1.41,'Bakelite',20,3.55)
    a.rod((74,-30,100.55),(74,-30,101.13),3.55,'Nickel',20,2.98)
    a.rod((74,-30,101.13),(74,-30,101.91),2.98,'Bakelite',20,1.07)
    # From the wall junction to the rear of the typewriter. Two insulated
    # supply leads, one pinned to the canopy, one sagging to the desk.
    a.box((83,75,154),(26,8.24,32),'Olive',1.33)
    a.box((83,70.78,154),(25.7,.93,31.7),'Iron',.4)
    a.box((83,70.24,164),(20,.52,6.45),'Ivory',.17)
    labels.append((19,83,69.87,164,24,6.59,'TXInk'))
    for s in (-1,1):
        for z in (140.9,167):
            rivet(a,83+11*s,70.23,z,.51)
        x = 83+s*5.82
        a.rod((x,75,170),(x,75,320),1.39,'Steel',14)
        for z in (172,196,245,282):
            a.rod((x,75,z-1.6),(x,75,z+1.6),1.97,'Iron',14)
        a.rod((x,70.67,151),(x,68.12,151),5.24,'Ivory',20)
        a.rod((x,68.12,151),(x,64.16,151),4.15,'Bakelite',20,3.44)
        a.rod((x,64.16,151),(x,60,151),1.45,'Rubber')
    for chain in [[(77.18,61,151),(77,58,150),(77,55,147),(76,54,136),(73,54,123),
                   (68,54,113),(61,55,104),(48,55,95),(35,53,91),(26,47,91),(22,35,91)],
                  [(88.82,61,151),(89,58,152),(89,55,157),(85,54,170),(76,54,181),
                   (64,53,188),(53,49,191)]]:
        LineRack56._cord(a,chain,.85,'Rubber')
    # A matte receipt rest behind the sheet, attached to the casting.
    for s in (-1,1):
        a.box((s*21.4,11.67,138.3),(2.45,2,27),'Steel',.49)
        a.rod((s*21.4,11.67,139),(s*21.4,27,125.3),1.19,'Iron')
    a.box((0,11.9,142),(44,1.2,29.3),'Olive',.57)
    for i in range(-8,9):
        a.box((i*2.35,11.16,143),(.47,.35,22.72),'Verde',.17)
    a.box((0,11.9,156.43),(45,1.81,1.42),'Nickel',.62)
    return finish(a, labels)


def printer():
    a = Geometry.Part('SM_Teleprinter')
    # Heavy casting with a split shell and gasket. The feed runs up through Y=0.
    for s in (-1, 1):
        for d in (-1, 1):
            a.rod((s*31,d*29,0), (s*31,d*29,2.3), 3.82, 'Rubber', 20)
    a.box((0,-1,5.85), (78,73,7.56), 'Iron', 1.8)
    a.box((0,-1,9.7), (77.4,72.7,1.04), 'Nickel', .49)
    a.box((0,-1,11.67), (77,72.37,3.54), 'Verde', 1.57)
    a.box((0,16.3,25.8), (72.8,31.8,28.82), 'Verde', 2.98)
    a.box((0,-6.7,22.64), (73.3,12.77,20.44), 'Olive', 1.65)
    a.box((0,15.2,38.04), (72,29.3,2.13), 'Iron', .87)
    a.box((0,15.2,40.13), (71.4,29.3,3.86), 'Olive', 1.45)
    a.box((0,-13.21,23.34), (69.6,.76,12.52), 'Iron', .31)
    a.hull((0,-1,7.1), (77.9,73,12.5))
    a.hull((0,10,26.8), (73,45,26.9))
    # Platen, segmented drive collars, guide blades and knurled brass wheels.
    for y, z, r in ((4.34,39.4,4.02),(-4.37,37.2,4.05)):
        a.rod((-29,y,z), (29,y,z), r, 'Rubber', 36)
        for s in (-1,1):
            for x in (15.9,21.7,24.5):
                a.rod((s*x,y,z), (s*(x+.82),y,z), r+.16, 'Nickel', 28)
        a.rod((-38,y,z), (38,y,z), 1.66, 'Steel', 20)
    for s in (-1,1):
        a.box((s*31.16,-3,36), (8.63,17.2,11), 'Verde', 1.36)
        a.rod((s*36,0,37.3), (s*38.9,0,37.3), 4.15, 'Brass', 28)
        a.rod((s*38.9,0,37.3), (s*42.91,0,37.3), 6.46, 'Bakelite', 36)
        a.rod((s*42.91,0,37.3), (s*43.41,0,37.3), 3.15, 'Nickel', 18)
        for j in range(24):
            y, z = 6.47*cos(pi*j/12), 37.3+6.47*sin(pi*j/12)
            a.rod((s*39.13,y,z), (s*42.7,y,z), .33, 'Iron', 8)
        for z in (18.9,27.8):
            rivet(a,s*32.1,-13.64,z,.69)
        for v in range(10):
            a.box((s*(6.55+2.28*v),17,42.09), (1.13,15,.31), 'Rubber', .13)
        for j in range(7):
            a.box((s*36.46,5.55+j*3,26), (.29,1.27,15), 'Bakelite', .12)
    # Index scale, replaceable type slug and latched print switch.
    a.box((0,-9.17,34.35), (54,1.45,3.9), 'Brass', .45)
    for i in range(-25,26):
        a.box((i,-9.92,34.78), (.18,.08,2.23 if i%5==0 else .97), 'Iron')
    a.box((0,-13.86,23.6), (32,.69,9.76), 'Brass', .31)
    a.box((0,-14.24,23.6), (30.92,.17,8.91), 'Bakelite', .07)
    for x, paint in ((-25,'Pilot'),(-19.6,'Oxblood')):
        a.rod((x,-13.4,24), (x,-14.82,24), 2.43, 'Brass', 20)
        a.rod((x,-14.82,24), (x,-15.99,24), 1.76, paint, 20, 1.35)
    a.rod((23,-13.4,23.6), (23,-15.1,23.6), 4.65, 'Nickel', 22)
    a.rod((23,-15.1,23.6), (23,-15.97,23.6), 4.07, 'Rubber', 22)
    a.rod((23,-15.97,23.6), (23,-18.48,23.6), 3.53, 'Seal', 24, 3.31)
    # Concave typewriter caps on staggered stems. No pre-rasterised text.
    a.box((0,-24.94,13.43), (69,23,1.86), 'Bakelite', .79)
    for s in (-1, 1):
        a.box((s*21.62,-9.98,33.48),(2.2,.18,.63),'Cream',.068)
    keycaps = []
    for row in range(4):
        for i in range(13):
            x = (i-6)*4.88 + (-.8 if row%2 else .8)
            y = -16.64 - row*5.05
            z = 17.65 - row*.66
            if row == 3 and abs(i-6) < 4:
                continue
            a.rod((x,y,14.1), (x,y,z), .76, 'Steel', 8)
            a.rod((x,y,z), (x,y,z+1.24), 2, 'Nickel', 14)
            a.rod((x,y,z+1.24), (x,y,z+1.52), 1.68, 'Ivory' if i%6 else 'Iron', 14)
            keycaps.append((100+len(keycaps),x,y,z+1.59,3.21,3.21,'TXInk' if i%6 else 'TXLetter'))
    a.box((0,-32.95,15.73), (30.92,4.06,2.64), 'Ivory', .73)
    a.box((0,-37.62,6.21), (48,.5,5.96), 'Brass', .2)
    a.box((0,-37.92,6.21), (47,.13,5.12), 'Olive')
    for s in (-1,1):
        rivet(a,22*s,-38.03,6.2)
    return finish(a, keycaps + [(3,0,-14.4,23.7,32.2,8.43,'TXLetter'),
                      (4,0,-38.09,6.34,40,6.82,'TXLetter'),
                      (5,23,-18.57,23.6,14,5.93,'TXLetter')])


def report():
    # The feed is scaled to 21 x 15 cm at the rollers in the level.
    a = Geometry.Part('SM_ReportRibbon')
    a.box((0,0,18.5),(40,.14,37),'Paper',.051)
    for s in (-1, 1):
        a.box((s*17.64,-.078,18.5),(.091,.027,36.98),'Steel')
        for i in range(18):
            z = 1.53 + 2*i
            a.rod((s*18.78,-.079,z),(s*18.78,-.123,z),.435,'Rubber',12)
        a.box((s*7.85,-.093,11.38),(.21,.036,6.1),'Oxblood')
    for z in (8.33,14.4):
        a.box((0,-.093,z),(15.88,.036,.21),'Oxblood')
    for z in (15.94,25.79,26.16,34.99):
        a.box((0,-.091,z),(32,.036,.126),'Iron')
    return finish(a, [(6,0,-.139,32.43,29,6.04,'TXInk'),
                      (7,0,-.139,28.27,29,4.99,'TXInk'),
                      (8,0,-.139,23.2,32,5.93,'TXInk'),
                      (9,0,-.139,18.77,34.7,6.91,'TXInk'),
                      (10,0,-.139,11.46,21.8,5.8,'TXRed'),
                      (11,0,-.139,6.22,29,4.41,'TXInk')])


def sign(name, cell, width, height, paint='Olive'):
    a = Geometry.Part('SM_'+name)
    a.box((0,0,0),(width,2.77,height),'Iron',.98)
    a.box((0,-1.4,0),(width-1.6,.48,height-1.6),'Ivory',.21)
    a.box((0,-1.69,0),(width-2.8,.22,height-2.8),paint,.097)
    for s in (-1,1):
        rivet(a,s*(width*.5-3.85),-1.86,0,.79)
    return finish(a, [(cell,0,-1.96,0,width-6,height-2,'TXLetter')])


def build():
    if not bpy.app.background or not __debug__:
        raise RuntimeError('Use a background process with assertions enabled.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = .01
    (OUT/'FBX').mkdir(parents=True, exist_ok=True)
    import Inserts56
    exports = [workbench(), printer(), report(), *Inserts56.inserts(finish),
               legends(LineRack56.make(), [(16,0,-2.74,210,56,11.96,'TXLetter')]),
               legends(LineRack56.make('LineSpare'), [(20,0,-2.74,210,56,11.96,'TXLetter')]),
               legends(LineRack56.make('LineCross'), [(28,0,-2.74,210,56,11.96,'TXLetter')]),
               sign('ExchangeSign',0,146,32,'Verde'), sign('Shortcut',1,96,26),
               sign('OfficeSign',15,180,35,'Iron'), sign('PostSign',17,110,27),
               sign('ReturnSign',18,103,26)]
    bpy.context.view_layer.update()
    report_data = {}
    for name in exports:
        obj = bpy.data.objects[name]
        obj.data.calc_loop_triangles()
        assert len(obj.data.uv_layers) == 2 and not obj.data.validate(), name
        assert all(t.area > 1e-7 for t in obj.data.loop_triangles), name
        report_data[name] = dict(tri=len(obj.data.loop_triangles), hulls=len(obj.children),
                                 slots=[slot.name for slot in obj.material_slots],
                                 size=[round(d,4) for d in obj.dimensions])
        path = Export56.checked(OUT/'FBX'/(name+'.fbx'))
        path.unlink(missing_ok=True)
        Export56.export(obj, OUT)
    Export56.checked(OUT/'Exchange.json').write_text(json.dumps(report_data,indent=2)+'\n',encoding='utf8')
    print('Exchange', len(exports), 'meshes', sum(m['tri'] for m in report_data.values()), 'triangles')


if __name__ == '__main__':
    build()

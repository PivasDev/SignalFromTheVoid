"""The inspection tray, wire lock and hand grip are one independent use target."""
import bpy
import bmesh
from mathutils import Matrix

import Contact
import Geometry


def finish(a, at):
    for name in a.slots:
        Geometry.MATERIALS[name] = bpy.data.materials.get('MI_'+name) or bpy.data.materials.new('MI_'+name)
    obj = a.finish()
    uv = obj.data.uv_layers.new(name='Surface')
    for f in obj.data.polygons:
        axis = max(range(3), key=lambda k: abs(f.normal[k]))
        i, j = [(1,2), (0,2), (0,1)][axis]
        sign = (-1 if f.normal[axis] < 0 else 1) * (-1 if axis==1 else 1)
        for k in f.loop_indices:
            v = obj.data.vertices[obj.data.loops[k].vertex_index].co
            uv.data[k].uv = (sign*v[i]/48, v[j]/48)
    Contact.assign(obj)
    obj.location = at
    for i, (centre, dims) in enumerate(a.hulls):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(centre) @ Matrix.Diagonal((*dims,1)))
        name = f'UCX_{a.name}_{i:02d}'
        hull = bpy.data.meshes.new(name)
        bm.to_mesh(hull)
        bm.free()
        actor = bpy.data.objects.new(name, hull)
        bpy.context.collection.objects.link(actor)
        actor.parent = obj
        actor.hide_render = True
        actor.display_type = 'WIRE'
    bpy.context.view_layer.update()
    return obj.name


def drawer(released=False):
    a = Geometry.Part('SM_ReturnReleased' if released else 'SM_ReturnBox')
    # Wicket is 162 x 42 cm. Negative local Y points towards the guest.
    a.box((0,0,.62), (57.4,32.2,1.22), 'Iron', .27)
    a.box((0,.15,1.37), (55.9,30.54,.50), 'Steel', .18)
    a.box((0,.45,1.71), (53.5,28.9,.35), 'Olive', .16)
    a.box((0,-15.86,3.98), (58,1.66,7.88), 'Verde', .33)
    a.box((0,-15.87,7.8), (57.76,1.80,.64), 'Nickel', .21)
    a.box((0,15.10,4.1), (56.1,1.03,7.17), 'Iron', .18)
    # Creases in the insert direct small returns toward the pickup edge.
    for i in range(-5,6):
        a.box((i*4.52,.46,1.91), (.22,22,.20), 'Steel', .085)
    for s in (-1,1):
        a.box((s*28.12,.47,4), (1.43,31.9,7.84), 'Iron', .29)
        a.box((s*28.1,.53,7.8), (1.57,31.66,.56), 'Nickel', .18)
        a.box((s*27.13,.53,4.83), (.66,30.31,1.57), 'Steel', .10)
        # Through-bolted bridge handle with rolled steel collars.
        x = s*9.5
        a.box((x,-16.78,4.11), (4.72,.56,6.45), 'Steel', .21)
        for z in (1.92,6.31):
            a.rod((x,-17,z), (x,-17.29,z), .54, 'Nickel', 12)
            a.box((x,-17.3,z), (.69,.051,.157), 'Rubber', angle=.4*s, axis='Y')
        a.rod((x,-17.02,4), (x,-21.43,4), .92, 'Nickel', 16)
        a.rod((x,-17.02,4), (x,-18.31,4), 1.41, 'Steel', 20)
        a.rod((x,-21.5,4), (s*6.96,-21.5,4), 1.16, 'Nickel', 20)
        a.rod((s*6.96,-21.5,4), (s*6.37,-21.5,4), 1.57, 'Brass', 20)
    a.rod((-6.37,-21.5,4), (6.37,-21.5,4), 1.45, 'Bakelite', 28)
    for i in range(-9,10):
        a.rod((i*.59,-21.5,4), (i*.59+.12,-21.5,4), 1.485, 'Rubber', 24)
    a.hull((0,0,4.09), (57.8,33.2,8.15))
    a.hull((0,-19.6,4.1), (24,6.2,4.12))
    # A conspicuous unbroken copper loop through two eyelets and the seal.
    for x in (18,24):
        a.box((x,-16.99,5.75), (3.3,.81,4.1), 'Brass', .33)
        a.rod((x,-17.39,5.94), (x,-18.37,5.94), 1.21, 'Steel', 20)
        a.rod((x,-18.37,5.94), (x,-18.4,5.94), .64, 'Rubber', 20)
    wire = [(18,-18.36,5.94), (17.67,-19.24,6.8), (17.99,-20.4,8.33), (19.1,-20.55,9.18),
            (21.9,-20.7,9.21), (23.62,-20.44,8.55), (24.47,-19.5,6.73), (24,-18.36,5.94),
            (23.82,-19.86,4.15), (22.65,-20.91,2.4), (19.85,-20.84,2.36), (18.2,-19.43,4.72),
            (18,-18.36,5.94)]
    if released:
        # A clipped loop. One end hangs over the shelf with the numbered seal.
        wire = [(16.1,-19.46,7.33), (17.7,-19.24,6.8), (18,-18.36,5.94),
                (17.8,-19.5,4.72), (16.6,-21.32,2.29), (16.1,-21.52,-2.36),
                (15.7,-21.48,-4.47)]
        a.rod((24,-18.36,5.94),(25.2,-19.11,4.12),.17,'Brass',10)
        a.rod((25.2,-19.11,4.12),(25.66,-19.75,2.33),.17,'Brass',10)
    for p,q in zip(wire,wire[1:]):
        a.rod(p,q,.17,'Brass',10)
    sx, sy, sz = (15.7,-22.62,-6.59) if released else (21,-20.9,1.97)
    a.box((sx,sy,sz),(7.65,1.32,5.68),'Oxblood',.51)
    a.box((sx,sy-.66,sz+.1),(6.6,.24,4.33),'Seal',.10)
    if released:
        # Paper stubs left on both lips of the opened drawer.
        for i in range(7):
            x = 18.6 + i*.79
            for sign in (-1, 1):
                depth = 1.8 + (i*3 % 5)*.49
                a.box((x,sign*(15.88-depth/2),8.27),(.799,depth,.16),'Oxblood')
            a.box((x,14.4,8.36),(.799,.5,.04),'Ivory')
    a.box((-19.4,-16.77,4.17),(13.5,.34,4.41),'Iron',.15)
    for x in (-25.35,-13.45):
        a.rod((x,-16.94,4.17),(x,-17.06,4.17),.33,'Nickel',12)
    # Back plate above the letterbox and a ceramic index on the D-17 stand.
    a.box((0,15.07,12.41),(47.4,1.32,9.15),'Brass',.26)
    a.box((0,14.31,12.41),(46,.28,8.07),'Iron',.12)
    for x in (-21.77,21.77):
        a.rod((x,14.24,12.41),(x,13.95,12.41),.45,'Nickel',12)
    a.hull((0,15.07,12.41),(47.4,1.32,9.15))
    return finish(a,(1100,278,102.015))


def housing():
    a = Geometry.Part('SM_WicketTrim')
    # Rimmed cast plate fixed to the front of the shelf, clear of the cradle.
    a.box((-50,-20.04,-2.86), (25.6,1.23,5.74), 'Brass', .33)
    a.box((-50,-20.67,-2.86), (24.7,.26,5.07), 'Iron', .11)
    for x in (-61,-39):
        a.rod((x,-20.8,-2.86),(x,-21.04,-2.86),.52,'Nickel',14)
        a.box((x,-21.06,-2.86),(.67,.05,.12),'Rubber',angle=.22,axis='Y')
    # Steel hood, rolled enamel fascia, porcelain tube, wire guard and conduit.
    a.box((0,-7,141.5),(96,37,5),'Iron',.72)
    a.box((0,-15,138.4),(77,12,1.35),'Bulb',.42)
    a.box((0,-25.5,138.5),(96,2,6.8),'Olive',.39)
    a.box((0,-26.44,135.37),(96,.74,.72),'Nickel',.25)
    for s in (-1,1):
        a.box((s*44,4,146),(3,17,8),'Steel',.54)
        a.box((s*47,-8,138.6),(1.72,34.3,6.1),'Olive',.36)
        for h in (136.8,140.3):
            a.rod((s*44,-26,h),(s*44,-26.87,h),.55,'Nickel',12)
        a.rod((-45,-15+s*7,136.2),(45,-15+s*7,136.2),.49,'Steel')
    for x in (-40,-21,0,21,40):
        a.rod((x,-23,136),(x,-7,136),.27,'Steel')
    return finish(a,(1100,278,102))


def feeder():
    """Cast double-pole isolator over the middle pair of rotary controls on Relay_02."""
    a = Geometry.Part('SM_FeederCase')
    # +Y faces out from the cabinet. Two studs project through the dark lid.
    a.box((0,.54,-5),(35.97,1.26,32.96),'Rubber',.53)
    a.box((0,4.92,-5),(35.59,8.73,32.5),'Olive',.91)
    a.box((0,9.20,-5),(35.88,.84,32.6),'Nickel',.36)
    a.box((0,9.77,-5),(35.24,.83,32.08),'Iron',.39)
    a.box((0,10.36,6.51),(27.5,.51,6.52),'Brass',.21)
    a.box((0,10.69,6.51),(26.87,.34,5.91),'Bakelite',.14)
    # Centre detents and a glazed red mechanical position window.
    a.box((0,10.46,-5.27),(6.64,.76,12.88),'Nickel',.27)
    a.box((0,10.88,-5.27),(5.75,.39,11.99),'Rubber',.17)
    a.box((0,11.16,-7.94),(4.58,.44,4.53),'Oxblood',.19)
    a.rod((0,11.06,-2.36),(0,11.38,-2.36),1.85,'Bakelite',16)
    a.box((0,11.36,-2.34),(.44,.12,2.38),'Brass',.04)
    a.rod((0,11.32,-7.85),(0,11.41,-7.85),1.56,'Brass',24)
    a.rod((0,11.41,-7.85),(0,11.45,-7.85),1.12,'Oxblood',24)
    for s in (-1,1):
        for z in (-18.26,8.21):
            x=s*15.3
            a.rod((x,10.13,z),(x,10.61,z),1.03,'Steel',18)
            a.rod((x,10.61,z),(x,11.21,z),.71,'Nickel',6)
            a.box((x,11.22,z),(.93,.04,.16),'Rubber',angle=.61*s,axis='Y')
        for d in (-1,1):
            x=s*9+2.65*d
            a.box((x,12.34,-1.6),(1.54,5.0,7.53),'Olive',.42)
            a.rod((x-.84,14,-1.6),(x+.84,14,-1.6),2.82,'Steel',24)
            a.rod((x-1.11,14,-1.6),(x+1.11,14,-1.6),1.49,'Brass',20)
        a.rod((s*4.44,14,-1.6),(s*13.47,14,-1.6),1.18,'Nickel',20)
        a.rod((s*12.69,14,-1.6),(s*13.62,14,-1.6),1.48,'Iron',6)
        for side in (-1,1):
            a.box((s*9+side*2,11.27,-15.86),(2.34,2.68,6.9),'Bakelite',.52)
        a.box((s*9,11.95,-18.62),(6.39,3.98,2.32),'Steel',.31)
    a.hull((0,5.14,-5),(35.7,10.3,32.5))
    a.hull((0,13.4,-1.6),(26.96,6.45,6.51))
    return finish(a,(2103,-615,133))


def grip():
    """Independent hinge pivot on the two brass studs. Ready for the GTX drive."""
    a = Geometry.Part('SM_FeederGrip')
    for s in (-1,1):
        x=s*9
        a.rod((x-1.67,0,0),(x+1.67,0,0),2.45,'Iron',22)
        a.rod((x,0,0),(x,12.72,-12.72),1.42,'Nickel',12)
        a.rod((x,1.38,-1.38),(x,4.26,-4.26),1.71,'Brass',14)
        a.rod((x,9.45,-9.45),(x,12.7,-12.7),1.94,'Iron',14)
        a.rod((s*8.01,12.72,-12.72),(s*11.25,12.72,-12.72),2.41,'Iron',26)
        a.rod((s*7.37,12.72,-12.72),(s*8.28,12.72,-12.72),2.85,'Brass',26)
        a.rod((s*11.15,12.72,-12.72),(s*11.86,12.72,-12.72),1.85,'Nickel',6)
        for k in (3.17,8.38):
            a.hull((x,k,-k),(3.23,7.72,7.72))
    a.rod((-7.42,12.72,-12.72),(7.42,12.72,-12.72),2.57,'Seal',36)
    for i in range(-9,10):
        a.rod((i*.74-.15,12.72,-12.72),(i*.74+.15,12.72,-12.72),2.67,'Seal',32)
    a.hull((0,12.72,-12.72),(23.55,5.37,5.37))
    return finish(a,(2103,-601,131.4))


def make():
    return [drawer(), housing(), feeder(), grip()]

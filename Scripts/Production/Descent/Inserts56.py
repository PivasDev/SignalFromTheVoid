"""Interim inserts for the P1 / P2 footprints. Front in Blender is -Y."""
import bmesh
import Geometry


def slab(a, polygon, y, depth, colour):
    """Extruded XZ outline, including the missing corner and the paper tears."""
    if colour not in a.slots:
        a.slots.append(colour)
    front = [a.bm.verts.new((x,y,z)) for x,z in polygon]
    back = [a.bm.verts.new((x,y+depth,z)) for x,z in polygon]
    faces = [a.bm.faces.new(front), a.bm.faces.new(back[::-1])]
    for k in range(len(polygon)):
        faces.append(a.bm.faces.new([front[k-1],back[k-1],back[k],front[k]]))
    for f in faces:
        f.material_index = a.slots.index(colour)
    bmesh.ops.recalc_face_normals(a.bm, faces=faces)


def pass_card(finish, worn):
    a = Geometry.Part('SM_BadgeFirst' if worn else 'SM_BadgeCopy')
    outline = [(-4.3,-2.7),(4.3,-2.7),(4.3,1.58),(3.13,2.7),(-4.3,2.7)]
    if not worn:
        outline[2:4] = [(4.3,2.7)]
    slab(a, outline, -.05, .1, 'Paper')
    a.box((0,-.061,1.66),(6.41,.016,1.1),'Oxblood')
    a.box((0,-.061,-1.37),(7.7,.016,.095),'Iron')
    for s in (-1,1):
        a.box((s*3.59,-.061,0),(.46,.018,1.98),'Oxblood')
        a.rod((s*2.83,-.067,1.66),(s*2.83,-.091,1.66),.22,'Brass',12)
    return finish(a, [(12,0,-.084,1.66,6.11,1.16,'TXLetter'),
                      (13,0,-.074,-.1,7.36,2.46,'TXInk'),
                      (14,0,-.074,-2.01,6.98,1.24,'TXInk')])


def box(finish):
    a = Geometry.Part('SM_ReturnSlot')
    a.box((0,8.5,11),(28,3,22),'Iron',.48)
    a.box((0,6.93,11),(23,.5,16),'Rubber',.2)
    for s in (-1,1):
        a.box((12.95*s,-.5,11),(2.1,18,21.5),'Verde',.32)
        a.box((12.95*s,-9.6,11),(2.07,.59,21.14),'Nickel',.21)
        a.box((s*10.48,-9.21,11),(2.96,1.38,12),'Olive',.21)
        for z in (2.1,19.9):
            a.rod((12.97*s,-9.69,z),(12.97*s,-10,z),.51,'Iron',14)
            a.box((12.97*s,-10.03,z),(.68,.1,.13),'Steel',angle=.2*s,axis='Y')
        a.box((s*8.98,0,9.24),(1.2,15,1.42),'Brass',.21)
        a.box((s*4.38,-5.45,12.76),(.47,.47,5.51),'Nickel',.09)
    a.box((0,0,20.05),(27.97,19,3.9),'Olive',.27)
    a.box((0,-9.55,20.12),(23.73,.44,3.53),'Iron',.17)
    a.box((0,-.05,2.68),(27.97,19.34,5.36),'Verde',.24)
    a.box((0,-9.66,3.13),(22,.45,3.17),'Iron',.17)
    a.box((0,-9.89,3.13),(18,.16,.79),'Rubber')
    a.box((0,-3.3,10.43),(10,5.71,.86),'Iron',.23)
    a.box((0,-3.71,10.89),(8.44,4.14,.21),'Brass')
    a.hull((0,0,11),(28,19.2,22))
    return finish(a, [(24,0,-9.86,20.04,21.94,3.82,'TXLetter')])


def tray(finish):
    a = Geometry.Part('SM_SlotInsert')
    a.box((0,0,0),(18,14,.62),'Steel',.19)
    a.box((0,0,.39),(16.76,12.54,.18),'Olive')
    for i in range(-4,5):
        a.box((1.63*i,-.41,.55),(.24,9,.21),'Nickel',.082)
    a.box((0,-7.42,.66),(17.92,1.74,3.83),'Olive',.29)
    a.box((0,-8.28,1.98),(17.8,.26,.88),'Brass',.12)
    for i in (-1,1):
        a.box((8.57*i,0,1.1),(.85,14,2.21),'Iron',.22)
    return finish(a)


def seal(finish, torn):
    a = Geometry.Part('SM_BandOpen' if torn else 'SM_BandClosed')
    tear = [(-1.25,0),(-.83,.24),(-.45,-.17),(.04,.31),(.27,-.23),(.93,.22),(1.25,-.11)]
    if torn:
        slab(a,[(-1.25,-6),(1.25,-6)]+[(x,z-.81) for x,z in reversed(tear)],-.08,.15,'Seal')
        slab(a,[(x,z+.81) for x,z in tear]+[(1.25,6),(-1.25,6)],-.08,.15,'Seal')
    else:
        a.box((0,0,0),(2.5,.16,12),'Seal')
    for s in (-1,1):
        for j in range(3):
            a.box((0,-.092,s*(2.5+j*1.12)),(2.17,.055,.34),'Ivory',angle=.35,axis='Y')
        a.box((0,-.098,s*5.56),(2.46,.06,.24),'Oxblood')
    a.rod((0,-.09,2.67),(0,-.39,2.67),1.08,'Oxblood',18)
    return finish(a,[(25,0,-.425,2.67,2.53,1.48,'TXLetter')])


def inserts(finish):
    a = Geometry.Part('SM_SlotPane')
    a.box((0,0,0),(17.9,.18,8.42),'Haze',.06)
    return [finish(a), box(finish), tray(finish), seal(finish, False), seal(finish, True),
            pass_card(finish, True), pass_card(finish, False)]

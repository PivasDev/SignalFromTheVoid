"""Garment and soft furnishings for room 214. Centimetres, front towards Blender -Y."""
from math import cos, exp, pi, sin, sqrt
from mathutils import Vector

import Geometry

NAVY = 'ClothBlue'
GOLD = 'ClothGold'
STRIP = 'ClothIvory'


def shell(a, rings, colours, smooth=True):
    """Stitch horizontal rings in ascending order. Each cross section winds CCW."""
    def face(points, material, soft):
        if material not in a.slots:
            a.slots.append(material)
        f = a.bm.faces.new(points)
        f.material_index = a.slots.index(material)
        f.smooth = soft

    last = []
    for j, points in enumerate(rings):
        ring = [a.bm.verts.new(p) for p in points]
        if not last:
            face(ring[::-1],colours[0],False)
        else:
            assert len(ring)==len(last)
            for i in range(len(ring)):
                face([last[i-1],last[i],ring[i],ring[i-1]],colours[j-1],smooth)
        last = ring
    face(last,colours[-1],False)


def oval(x, y, z, rx, ry, count=36):
    return [(x+rx*cos(i*2*pi/count),y+ry*sin(i*2*pi/count),z) for i in range(count)]


def piping(a, points, r, material):
    """Continuous closed cross section along a seam, a hook or a bent cord."""
    points = [Vector(p) for p in points]
    rings = []
    normal = Vector((0,1,0))
    if abs((points[1]-points[0]).normalized().dot(normal)) > .96:
        normal = Vector((1,0,0))
    for j,p in enumerate(points):
        direction = (points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
        lateral = direction.cross(normal).normalized()
        normal = lateral.cross(direction).normalized()
        rings.append([p+r*(normal*cos(k*pi/4)+lateral*sin(k*pi/4)) for k in range(8)])
    shell(a, rings, [material]*(len(rings)-1))


def lerp(points, z):
    for (a,x),(b,y) in zip(points,points[1:]):
        if z <= b:
            return x+(z-a)*(y-x)/(b-a)
    return points[-1][1]


def torso(a):
    # The shoulders are carried by a broad hanger. Most of the slack falls
    # towards the lower side seams, with smaller diagonal pinches at the waist.
    levels = sorted(set(range(-41,27,2)) | {-43,-42,-39,-38,11,12,16,17,22,25,27,29,30,31,32,33,34})
    rings, colours = [], []
    for z in levels:
        rx = lerp([(-43,25),(-42,26),(-39,26),(-38,25.9),(-26,25.5),(-13,24),(7,25),
                   (20,26),(25,25),(29,21),(32,13),(34,8)],z)
        ry = lerp([(-43,6.6),(-39,7.2),(-24,8),(-9,6.7),(8,7.9),(23,8.4),(28,6.7),(34,5.2)],z)
        ring = []
        for i in range(80):
            t = i*2*pi/80
            c,s = cos(t),sin(t)
            v = (34-z)/77
            gather = (.5+v)*(.2+.8*abs(c))
            fold = (1.18*sin(12*t+.3*cos(z*.14))+.73*sin(19*t+.83+z*.035)
                    +.41*cos(26*t-.12*z))*gather
            crease = exp(-((z+13)/12)**2)*cos(z*.68+3.1*c+.35*cos(z*.23))
            x = (rx+fold*.48+crease*.62)*c + .14*sin(z*.25)-.72*v
            y = (ry+fold+crease)*(1.37-.37*abs(s))*s + .18*cos(.18*z)
            h = z + v**3*(1.54*sin(3*t-.8)+.93*cos(8*t)) + .66*cos(t)*v
            ring.append((x,y,h))
        if rings:
            col = NAVY
            if z in (12,17): col = STRIP
            if 12<z<17 or 17<z<=22: col = GOLD
            if z == -42: col = 'ClothEdge'
            colours.append(col)
        rings.append(ring)
    shell(a,rings,colours)

    # Roll-over collar, open throat and a folded front placket with metal snaps.
    shell(a,[oval(0,0,z,x,y) for z,x,y in [(31,10,5.7),(34,10.8,6.2),(38.4,10,6),
                                          (39.5,9.3,5.5),(39.7,8.5,5)]],[NAVY,NAVY,'ClothEdge','Rubber'])
    for side in (-1,1):
        a.box((side*6.7,-7.41,31.25),(6.1,2.3,15.2),NAVY,1.04,angle=side*.51,axis='Y')
        piping(a,[(side*1.35,-7.85,36.8),(side*3.1,-8.7,33.8),(side*9.5,-8.54,24.3)],.27,'ClothEdge')
        piping(a,[(side*11,-5.7,32),(side*18,-4.7,29.3),(side*23,-4,25.8)],.49,NAVY)
    seam = [(0.23*sin(z*.17)-.29,-8.85+.22*sin(z*.22),z) for z in range(-42,31,3)]
    piping(a,seam,1.32,'ClothEdge')
    piping(a,[(x+1.5,y+.03,z) for x,y,z in seam],.48,NAVY)
    for x,y,z in seam[1::3]:
        a.rod((x,y-1.08,z),(x,y-1.49,z),.72,'Brass',14)
        a.rod((x,y-1.49,z),(x,y-1.57,z),.32,'Iron',10)
    for sign in (-1,1):
        x=sign*12.7
        # The low patch pockets have worn dark flaps. Place their heels
        # slightly further forward than the gathered waist.
        a.box((x,-7.25,-26.4),(15,3.8,16.3),NAVY,1.53,angle=sign*.095,axis='Z')
        a.box((x,-8.5,-20.4),(15.6,2.7,4.7),'ClothEdge',.86,angle=sign*.095,axis='Z')
        a.rod((x,-9.6,-21.2),(x,-10.07,-21.2),.63,'Nickel',14)
        a.box((x,-7.9,3.1),(16.4,3.5,13.8),NAVY,1.04)
        a.box((x,-9.25,8),(16.8,2.6,4.75),'ClothEdge',.77)
        a.rod((x,-10.4,7),(x,-10.84,7),.67,'Brass',12)


def arm(a, side):
    levels = sorted(set(range(-38,26,2))|{-39,-37,-34,-33,-29,-28,-26,-22,-21,8,10,15,16,17,19,23,25,26,27})
    rings,colours = [],[]
    for z in levels:
        d = (27-z)/66
        cx = side*lerp([(-39,31.8),(-24,34),(-12,33.5),(14,27.5),(21,26.8),(27,21.8)],z)
        cy = 1-d*(5+side*2.7)+sin(z*.15)*.71
        r = lerp([(-39,5.6),(-37,5.93),(-33,5.8),(-29,7.7),(-8,8.3),(2,8.1),
                  (14,9.5),(21,8.6),(25,5.1),(27,2.8)],z)
        ring=[]
        for i in range(36):
            t=i*pi/18
            crumple=(.44*sin(5*t+.14*z)+.27*cos(7*t-.08*z)+(.31+.45*exp(-((z+9)/12)**2))*sin(z*.73+2.3*sin(t)))
            width=r+crumple*min(1,(z+39)/9,(27-z)/5)
            ring.append((cx+width*.93*cos(t), cy+width*1.09*sin(t),
                         z+(.58+side*.37)*d-.56*d*cos(t)*side-.34*sin(t)))
        if rings:
            col=NAVY
            if z<=-33: col='ClothEdge'
            if 10<=z<=19 or -28<=z<=-26:col=GOLD
            if z in (10,16,-28):col=STRIP
            colours.append(col)
        rings.append(ring)
    shell(a,rings,colours)
    cuff = 1 - (63/66)*(5+side*2.7)+sin(-36*.15)*.71
    a.rod((32*side,cuff-5,-36),(32*side,cuff-7.35,-36),.59,'Brass',12)


def jacket():
    a=Geometry.Part('SM_DutyJacket')
    # A spine and two wall pegs. The visible hook carries the hanger.
    a.box((0,16,48),(107,6,12),'Oak',1.18)
    for x in (-48,48):
        a.rod((x,13,48),(x,12.41,48),.82,'Brass',12)
    for x in (-40,0,40):
        a.rod((x,13,48),(x,11,48),3.7,'Brass',18)
        piping(a,[(x,11,48),(x,4,48),(x,-.4,48),(x,-2,49),(x,-2.5,52)],1.05,'Brass')
        a.rod((x,-2.5,51),(x,-2.5,53.35),1.42,'Nickel',12)
    piping(a,[(0,0,38),(0,0,43.2),(2.6,0,45.3),(3.3,0,47.9),(2.6,0,50.4),
              (0,0,51.35),(-2.2,0,50.1),(-3.2,0,47.5)],.51,'Nickel')
    for s in (-1,1):
        a.rod((0,0,37.6),(s*23,0,25),2.7,'Oak',14,1.6)
        arm(a,s)
    torso(a)
    # Punched badge and detachable tag, different trade and number from 0417.
    a.box((12.7,-10.7,4.35),(17.3,.57,6.7),'Rubber',.2)
    a.box((12.7,-11,4.35),(16.6,.24,6.05),'ClothGold',.11)
    a.box((12.7,-11.15,4.35),(15.9,.13,5.36),'Rubber',.04)
    a.box((-12.4,-10.7,1.45),(12.3,.7,9.2),'Iron',.23)
    a.box((-12.4,-11.08,1.45),(11.5,.21,8.42),'Paper',.07)
    a.box((-12.4,-11.2,4.74),(11.5,.1,1.19),'Oxblood')
    a.box((-12.4,-10.9,7.14),(2.65,.79,4.3),'Nickel',.3)
    a.rod((-12.4,-11.2,8),(-12.4,-11.59,8),.49,'Brass',12)
    a.hull((0,1,-1),(54,22,82))
    for s in (-1,1):
        a.hull((s*31,-3,-6),(15,19,61))
    return a, [(31,12.7,-11.25,4.35,16.6,5.18,'HSLetter'),
               (32,-12.4,-11.32,1,18.3,7.5,'HSInk')]

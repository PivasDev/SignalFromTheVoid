"""B09–11. Run in Blender 5.3 headless with --factory-startup --disable-autoexec.
Local coordinates are centimetres. The front is -Y, imported as UE +Y.
"""
from pathlib import Path
import sys
import json
from math import sin, cos, pi
import struct
import zlib

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'Checkpoint'), str(HERE.parent/'Kit')]
import Geometry
import Counter56
import Export56
import Telegraph56
import RoomFurniture56
import Tailor56 as sew

OUT = Export56.checked(HERE.parents[2]/'Saved/Descent56/Housing')
rivet = Telegraph56.rivet
Part = Geometry.Part


def finish(a, labels=()):
    # The apartment surfaces use the same atlas cell size as the instrument panel.
    return Telegraph56.legends(Counter56.finish(a,(0,0,0)),labels)


def plate(key, cell, w, h, coat='Olive', text='HSLetter'):
    a = Part('SM_'+key)
    a.box((0,0,0),(w,2.1,h),'Iron',.52)
    a.box((0,-1.11,0),(w-1.6,.46,h-1.6),'Ivory',.17)
    a.box((0,-1.4,0),(w-3.1,.26,h-3.1),coat,.1)
    for s in (-1,1):
        rivet(a,s*(w*.5-3.36),-1.58,0,.7)
    return finish(a,[(cell,0,-1.61,0,w-10,h-1,text)])


def intercom(line=False):
    a=Part('SM_'+('StaffLine' if line else 'PostCall'))
    # Heavy enamel pedestal, double flange and individual rotary fittings.
    a.box((0,0,0),(52,8,66),'Iron',1.73)
    a.box((0,-4,0),(49,4.2,63),'Verde' if line else 'Olive',1.87)
    a.box((0,-6.23,23),(44,.74,12),'Rubber',.32)
    a.box((0,-6.63,23),(42,.23,10.6),'Cream' if line else 'Ivory',.09)
    a.hull((0,-3,0),(51,14,65))
    for x in (-22,22):
        for z in (-29,29):
            rivet(a,x,-6.19,z,.88)
    a.rod((-12,-6.1,4),(-12,-7.2,4),9.74,'Iron',36)
    a.rod((-12,-7.2,4),(-12,-8.12,4),8.56,'Brass',36)
    a.rod((-12,-8.12,4),(-12,-8.56,4),7.58,'Rubber',36)
    if line:
        a.rod((-12,-8.56,4),(-12,-10.65,4),6.8,'Nickel',10)
        a.rod((-12,-10.65,4),(-12,-11.3,4),5.87,'Rubber',24)
        for i in range(5):
            x=-12+3.46*cos(2*pi*i/5)
            z=4+3.46*sin(2*pi*i/5)
            a.rod((x,-11.22,z),(x,-11.76,z),.82,'Brass')
            a.rod((x,-11.76,z),(x,-11.87,z),.43,'Rubber')
        sew.piping(a,[(-20,-8,2),(-23,-10,-1),(-23.5,-11,-7),(-22,-12,-11),(-18,-13,-13)],.33,'Nickel')
        a.rod((-13,-12,-11),(-13,-14,-11),5.24,'Iron',22)
        a.rod((-13,-14,-11),(-13,-14.5,-11),4.4,'Rubber',22)
    else:
        for j in range(-4,5):
            a.box((-12,-8.72,4+j*1.65),(14.6-j*j*.45,.67,.67),'Nickel',.26)
        a.box((-10,-6.23,-10),(21,.74,4.22),'Brass',.36)
        a.box((-10,-6.72,-10),(18.3,.58,2.65),'Rubber',.21)
    # The operator's evidence slot and the LINE push button share one reach.
    a.box((11.3,-6.6,1.8),(21.3,1.21,26),'Iron',.56)
    a.box((11.3,-7.43,9.3),(19,.71,7.76),'Rubber',.18)
    a.rod((11.3,-7.15,-3),(11.3,-8.51,-3),7.15,'Nickel',26)
    a.rod((11.3,-8.51,-3),(11.3,-9.6,-3),6.55,'Iron',26)
    a.rod((11.3,-9.6,-3),(11.3,-11.6,-3),5.96,'Seal',26,5.62)
    a.box((0,-6.67,-22.3),(40,1.6,14),'Iron',.55)
    a.box((0,-7.63,-22.3),(38.6,.47,12),'Rubber',.22)
    # A lip conceals the first edge of the signed slip.
    a.box((0,-9.3,-15.86),(40.1,6.65,2.86),'Iron',.7)
    if not line:
        a.box((0,-11.93,-16.88),(37.4,.84,1.4),'Brass',.4)
    for x in (-8,8):
        a.rod((x,0,31),(x,0,34.1),1.85,'Nickel',10)
        a.rod((x,0,34.1),(x,0,50.2),1.21,'Iron')
    return finish(a,[(5 if line else 0,0,-6.83,23,41,11.3,'HSInk'),
                     (6 if line else 2,11.3,-7.87,9.3,19.5,8.35,'HSLetter'),
                     (3,11.3,-11.77,-3,14.4,10.1,'HSLetter'),
                     (4 if line else 1,0,-7.94,-22.4,38.3,10.7,'HSLetter')])


def isolator():
    a=Part('SM_EndCall')
    a.box((0,0,0),(48,11,65),'Verde',1.89)
    a.box((0,-6.1,0),(45,3.8,62),'Iron',1.31)
    a.box((0,-8.18,19.6),(40,.71,18),'Rubber',.32)
    a.box((0,-8.4,2.2),(40,1.32,11.2),'Ivory',.43)
    for s in (-1,1):
        rivet(a,s*20,-8,-27,.67)
    a.rod((0,-8,-15),(0,-10,-15),10.4,'Rubber',30)
    a.rod((0,-10,-15),(0,-15,-15),8.8,'Seal',30,8.49)
    a.hull((0,-4,0),(47.9,19,64))
    return finish(a,[(44,0,-8.72,19.6,37,14,'HSLetter'),(18,0,-9.2,2.2,39,12.4,'HSInk'),
                     (3,0,-15.12,-15,28,14,'HSLetter')])


def ticket():
    a=Part('SM_Request214')
    # Pinned work order on a wood and galvanised wall board.
    a.box((0,0,0),(79,4.8,85),'Oak',1.31)
    a.box((0,-2.38,0),(74,1.1,79.8),'Iron',.43)
    a.box((0,-3.14,-1.88),(66,.69,69),'Ivory',.29)
    a.box((0,-3.59,-1.81),(64.9,.26,68.1),'Paper',.11)
    for x in (-35,35):
        for z in (-37,37):
            rivet(a,x,-3.01,z,.9)
    for z in (12,-19.3):
        a.box((0,-3.76,z),(57,.12,.58),'Oxblood')
    a.box((0,-3.71,31.7),(27,.89,6.4),'Iron',.38)
    a.rod((-14,-4.5,34.6),(14,-4.5,34.6),.96,'Brass')
    a.box((0,-4.42,32),(20,1,3.51),'Nickel',.31)
    a.box((0,-3.79,-27),(56,.25,11),'Oxblood',.1)
    a.hull((0,-.6,0),(79,6,85))
    return finish(a,[(28,0,-3.96,19.3,56,16.3,'HSInk'),(29,0,-3.96,-3.2,101,32.1,'HSRed'),
                     (30,0,-4.02,-27.1,55.8,12.39,'HSLetter')])


def bedside():
    a=Part('SM_Bedside')
    # A ribbed lamp with two brass trim rings and a fabric covered wire.
    x=5.5
    for z,b,t,col in [(0,1.3,9,'Rubber'),(1.3,2.1,9.5,'Brass'),(2.1,4,8.2,'Iron'),
                      (4,6,6.1,'Brass'),(16,23,2.4,'Brass'),(23,25,4.2,'Rubber')]:
        a.rod((x,3,z),(x,3,b),t,col,32)
    sew.shell(a,[sew.oval(x,3,z,r,r) for z,r in [(3.2,5),(5.5,6.2),(7.5,8.5),(10,9),
        (11.5,8.8),(15,6),(17.4,3.8),(18,3.4)]], ['Verde']*7)
    a.rod((x,3,22),(x,3,31),4.3,'Bulb',24)
    rings=[]
    for z,r in [(24,15),(24.65,15.4),(25.3,15),(42,8.1),(43,8.25),(43.6,8)]:
        rings.append([(x+(r+.32*(i%2))*cos(i*pi/40),3+(r+.32*(i%2))*sin(i*pi/40),z) for i in range(80)])
    sew.shell(a,rings,['Brass','ClothGold','Shade','ClothGold','Brass'],smooth=False)
    a.rod((x,3,43.6),(x,3,45.55),1.2,'Brass')
    a.rod((x-8,3,24),(x-8,3,16),.14,'Brass',8)
    a.rod((x-8,3,16),(x-8,3,14),.56,'Oak')
    # Stacked books and a dog-eared paper bookmark.
    for i,paint in enumerate(('Oxblood','Olive')):
        z=3.25*i
        xx=-12.5+i*1.9
        a.box((xx,-7,z+1.63),(16,20,2.86),'Paper',.15)
        a.box((xx-8,-7,z+1.63),(1.2,20.8,3.24),paint,.49)
        for t in (z+.2,z+3.1):
            a.box((xx,-7,t),(17.3,20.71,.32),paint,.14)
    a.box((-12,-17,4.71),(3.2,7,.21),'Seal',.05)
    # Wind-up travel clock, glass bezel, dial and feet.
    for y,r,mat in [(-8.1,7.88,'Iron'),(-10.2,7.54,'Brass'),(-10.71,7.16,'Rubber'),(-11.1,6.6,'Paper')]:
        a.rod((-12,-5,15),(-12,y,15),r,mat,36)
    for i in range(12):
        t=i*pi/6
        a.box((-12+5.67*sin(t),-11.21,15+5.67*cos(t)),(.48,.16,1.3 if i%3==0 else .83),'Iron',angle=t,axis='Y')
    for s in (-1,1):
        a.rod((-12+s*4,-6,9),(-12+s*5.7,-8,6.55),.66,'Brass')
    for xx,h in [(-15.9,17.7),(-10,18)]:
        a.rod((-12,-11.4,15),(xx,-11.4,h),.31,'Iron',8)
    a.rod((-12,-11.3,15),(-12,-11.81,15),.53,'Oxblood')
    a.hull((5.5,3,22),(23,23,44))
    a.hull((-12,-6,11.3),(18,20,22.6))
    return finish(a)


def hall_bench():
    a=Part('SM_HallBench')
    # A slatted travel bench set against the wainscot. Leave the shoes
    # peeking out beneath, and keep the case clear of the jacket hem.
    for s in (-1,1):
        for y in (-14,14):
            a.box((s*61,y,22),(5.4,5.4,44),'Oak',.71)
            a.box((s*61,y,1.5),(5.7,5.7,3),'Brass',.42)
        for z in (8,39):
            a.box((s*61,0,z),(5,30,5),'Oak',.51)
        a.box((0,s*14,39),(122,3.8,7.36),'Oak',.51)
    for i in range(-2,3):
        a.box((0,i*7.9,8),(120,5.2,2),'Oak',.27)
    for i in range(-2,3):
        a.box((0,i*8.9,44),(138,8.36,3.25),'Oak',.67)
        for s in (-1,1):
            a.rod((s*61,i*8.9,45.55),(s*61,i*8.9,45.7),.48,'Brass',10)
    # A pair of everyday lace-up boots, heels tucked under the back rail.
    for s in (-1,1):
        x,y=-36+s*8,1.2*s
        rings=[]
        for z,cy,rx,ry in [(9,-1,6.1,14.4),(10,-1,6.4,14.9),(11.2,-1,6.6,15),
                         (12.2,-1,6.5,14.6),(14,-1,6.25,14.3),(16,-.6,5.93,13.4),
                         (17.3,.85,5.44,11.28),(19.9,4.35,5.52,8.39),(24.4,6,5.3,6.81),
                         (28.2,6,5.76,6.98),(29,6,5.65,7.14),(29.3,6,4.9,5.83),
                         (24.3,6,4.24,5.12)]:
            rings.append([(x+rx*cos(t)*(1-.11*sin(t))-.12*s*ry*sin(t),y+cy+ry*sin(t),z)
                          for t in (j*pi/13 for j in range(26))])
        sew.shell(a,rings,['Rubber','Iron','Rubber','Rubber','Iron','Iron','Iron',
                           'Iron','Iron','Brass','Rubber','Rubber'])
        for j in range(4):
            for d in (-1,1):
                p=(x+d*2.35+s*.63,y-5.3+j*1.21,17.92+j*1.98)
                q=(x-d*2.32+s*.63,y-4.1+j*1.21,19.9+j*1.98)
                a.rod((p[0],p[1]+1,p[2]),p,.47,'Brass',8)
                a.rod(p,(q[0],q[1]-.1*d,q[2]),.19,'ClothSlate',8)
    # Brass corner protectors, webbing, hinged clasps and rolled handle.
    x=-24
    a.box((x,0,59.9),(54,26,28.5),'Oxblood',2.6)
    a.box((x,0,61.1),(54.6,26.6,2.38),'Iron',.79)
    for s in (-1,1):
        for h in (47.74,72.05):
            a.box((x+s*24.33,-11,h),(5.71,4.61,4.4),'Brass',1.31)
        xx=x+s*16.5
        a.box((xx,-13.6,59.9),(4.5,1.3,27.7),'ClothEdge',.35)
        a.box((xx,0,73.94),(4.5,26.6,.89),'ClothEdge',.34)
        a.box((xx,-14.5,61),(5.7,.91,6.3),'Brass',.41)
        a.box((xx,-15,61.9),(3.8,.61,3.8),'Iron',.22)
        a.box((xx,-15.27,60.9),(2.8,.32,3.9),'Nickel',.12)
        a.box((x+s*9,0,74.8),(5.7,4.7,1.46),'Brass',.57)
    sew.piping(a,[(x-9,0,74),(x-8,0,79.7),(x-6,0,81.7),
                  (x+6,0,81.7),(x+8,0,79.7),(x+9,0,74)],1.26,'Rubber')
    a.box((x,-13.62,65.34),(14,.9,6.14),'Brass',.4)
    a.box((x,-14.13,65.34),(12,.32,4.3),'Paper',.15)
    for j in range(3):
        a.box((x-j,-14.34,66.32-j),(8-j*2,.23,.27),'Iron')
    a.hull((0,0,22.7),(137.7,43.6,45.4))
    a.hull((x,0,60.4),(54.7,28,29.8))
    return finish(a)


def book_rail():
    a=Part('SM_BookRail')
    a.box((0,0,0),(125,26,3.61),'Oak',.71)
    a.box((0,-13,0),(126,2.1,4.4),'Oak',.49)
    for x in (-48,48):
        a.box((x,11,-11),(4.9,2,22),'Iron',.33)
        a.rod((x,10,-19),(x,-10,-1.7),1.25,'Iron',10)
        a.rod((x,9,-19),(x,8,-19),.9,'Brass',10)
    # Worn clothbound novels in runs of different sizes. Metal book ends.
    for x in (-55,17.42):
        a.box((x,1,13),(.65,17,22.6),'Brass',.23)
    x=-54.45
    for i in range(16):
        w=[3.6,5.04,4.27,4.61][i%4]
        h=[25,24,21,26,26,26,20,19,23,22,25,25,26,23,21,21][i]
        col=('ClothBlue','Oxblood','ClothSlate','Olive','Olive','Olive','ClothGold',
             'Oak','ClothWine','ClothSlate','Oak','Oak','Verde','ClothBlue','Ivory','Oxblood')[i]
        y=-9+1.49*sin(i*1.62)
        center=x+.5*w
        a.box((center,y+9,1.82+.5*h),(w-.37,17.22,h-.6),'Paper',.14)
        for s in (-1,1):
            a.box((center+s*(w*.5-.12),y+9,1.82+.5*h),(.22,18,h),col,.09)
        a.box((center,y,1.82+.5*h),(w,2.18,h),col,.92)
        for z in (4.38,h-1.11,h-6.37):
            a.box((center,y-1.1,z),(w-.9,.24,.45),'Brass',.09)
        x+=w+.081
    for j,(w,d,h,col) in enumerate([(30,22,4,'ClothBlue'),(28,21,4,'ClothGold'),(26,19,4,'ClothWine')]):
        x=39+j*.82
        a.box((x,0,3.82+4.13*j),(w-.8,d-.56,h-.45),'Paper',.21)
        for s in (-1,1):
            a.box((x,0,3.82+4.13*j+1.86*s),(w,d,.32),col,.15)
        a.box((x-w*.5,0,3.82+4.13*j),(.89,d,h),col,.38)
    a.hull((0,0,12.6),(125,26,29.2))
    return finish(a)


def window():
    a=Part('SM_NightWindow')
    # Frosted clerestory, no view through the exterior shell.
    a.box((0,0,168),(182,5.5,177),'Oak',.68)
    for x in (-40.5,40.5):
        for z,h in [(139,102),(219,49)]:
            a.box((x,-2.43,z),(78,3,h),'GlassNight',.58)
            for s in (-1,1):
                a.box((x+s*38,-5,z),(2.55,3.7,h),'Cream',.53)
        a.rod((x*.145,-8,146),(x*.145,-12,146),1.15,'Brass')
        a.rod((x*.145,-12,146),(x*.145,-12,135),1.12,'Brass')
    for x in (-84,0,84):
        a.box((x,-4,168),(7.66,8.6,172),'Ivory',.76)
    for z in (83,192,249):
        a.box((0,-5,z),(177,6.8,6),'Ivory',.61)
    a.box((0,-10,79),(198,24,5.3),'Oak',1.33)
    a.rod((-110,-23,255),(110,-23,255),1.8,'Brass',18)
    for s in (-1,1):
        a.rod((s*104,-23,255),(s*104,-1,255),1.31,'Iron')
        a.rod((s*109,-23,255),(s*114,-23,255),3.7,'Oak',16)
        # One continuous corrugated panel on either side of the light.
        rings=[]
        for j in range(37):
            t=j/36.
            row=[]
            for i in range(49):
                u=i/48.
                width=43+16.5*t+1.83*cos(4.5*t+s)
                x=84*s + (u-.5)*width - s*6*t*t
                y=-24.7+3.45*sin(12*pi*u+.61*t+.14*s)+.6*cos(30*pi*u-.47*t)+1.8*cos(7*t+u)
                z=10+239*t+(1-t)**3*(1.9*cos(9*u+s)+.6*cos(u*19))
                row.append((x,y,z))
            rings.append(row+[(x,y+.72,z) for x,y,z in row[::-1]])
        sew.shell(a,rings,['ClothGold' if j in (1,3,33) else 'ClothSlate' for j in range(36)])
        for k in range(7):
            a.rod((s*78+(k-3)*9.61,-24,248.9),(s*78+(k-3)*9.61,-23,255),.76,'Brass')
    for z in (19,58):
        a.rod((-69,-12,z),(69,-12,z),3.72,'Iron',16)
    for i in range(-6,7):
        a.box((i*8.2,-12,39),(6.1,16.3,50.4),'Cream',2.97)
        a.box((i*8.2,-20,38.5),(2.45,1.6,36.3),'Ivory',.67)
    a.hull((0,-12,128),(204,32,256))
    return finish(a)


def carpet():
    a=Part('SM_Carpet')
    a.box((0,0,.26),(244,157,.52),'ClothWine',.2)
    for inset,w,paint in [(3,2,'ClothGold'),(6,1,'ClothIvory'),(16,1,'ClothIvory'),(20,3,'ClothEdge')]:
        for s in (-1,1):
            a.box((0,(78.5-inset)*s,.535),(244-2*inset+w,w,.08),paint)
            a.box(((122-inset)*s,0,.535),(w,157-2*inset-w,.08),paint)
    for s in (-1,1):
        for i in range(-10,11):
            a.box((i*10,s*67,.544),(4.76,4.76,.11),'ClothGold',angle=pi/4,axis='Z')
        for i in range(-6,7):
            a.box((s*111,i*10,.544),(4.43,4.43,.11),'ClothGold',angle=pi/4,axis='Z')
        for i in range(-48,49):
            a.rod((122*s,i*1.55,.29),((126.5+cos(i*13.8))*s,i*1.55+.7*sin(2.76*i),.26),.23,'ClothIvory',5)
    for x in (-57,0,57):
        for j,(width,paint) in enumerate([(38,'ClothGold'),(35,'ClothEdge'),(28,'ClothIvory'),(25,'ClothWine'),
                                           (15,'ClothGold'),(10,'ClothSlate'),(5,'ClothIvory')]):
            a.box((x,0,.54+j*.039),(width,width,.052),paint,angle=pi/4,axis='Z')
    return finish(a)


def wardrobe():
    a=Part('SM_Wardrobe')
    a.box((0,0,107),(125,57,195),'Oak',1.86)
    for x in (-53,53):
        for y in (-21,21):
            a.box((x,y,6),(9,9,12),'Oak',.83)
    for z in (10,204):
        a.box((0,-1,z),(131,62,7.3),'Oak',1.69)
        a.box((0,-1,z+3.3),(128,60,1.37),'Oxblood',.67)
    for x in (-30.53,30.53):
        a.box((x,-28.3,107),(60.5,4.7,184),'Oak',.57)
        for d in (-26.75,26.75):
            a.box((x+d,-31,107),(6.04,2.8,181),'Oak',.55)
        for z in (19,70,194):
            a.box((x,-31,z),(48.1,2.62,8.51),'Oak',.57)
        for s in (-1,1):
            xx=x*.19
            a.rod((xx,-30.61,101+s*7),(xx,-35,101+s*7),.76,'Brass')
        a.rod((xx,-35,94),(xx,-35,108),.97,'Brass')
        a.rod((xx,-30,87),(xx,-31.25,87),1.92,'Brass',22)
        a.box((xx,-31.33,86.8),(.55,.35,1.87),'Iron')
    a.hull((0,0,103),(126,62,206))
    return finish(a)


def wall_light():
    a=Part('SM_PictureLight')
    a.box((0,-1,0),(33,4,8),'Iron',1)
    for s in (-1,1):
        a.rod((s*12,-2,0),(s*12,-29,7),1.4,'Brass')
        a.rod((s*12,-29,7),(s*12,-32,5),1.25,'Brass')
    a.box((0,-33,6),(90,13,5.2),'Brass',2.1)
    a.box((0,-33,3.32),(87,12.3,2.8),'Iron',1.1)
    a.box((0,-33,1.4),(83,11,1.66),'Bulb',.64)
    return finish(a)


def waystation():
    a=Part('SM_CabinTerminal')
    a.box((0,0,0),(85,6,73),'Iron',1.36)
    a.box((0,-3.3,0),(81,2.9,68),'Olive',1.2)
    a.box((0,-5.24,21),(75,1,18),'Rubber',.43)
    a.box((0,-5.19,-3),(76,1,25),'Iron',.4)
    for s in (-1,1):
        for t in (-1,1):
            rivet(a,39*s,-4.75,32*t,.7)
    for i in range(12):
        a.box((-33+3.3*i,-5.2,-24),(1.91,.73,8.71),'Rubber',.31)
    for x,col in [(13,'Traffic'),(23,'Pilot'),(33,'Bulb')]:
        a.rod((x,-4,-24),(x,-6,-24),3.88,'Iron',18)
        a.rod((x,-6,-24),(x,-7,-24),2.72,col,18)
    a.hull((0,-1.5,0),(84,9,71))
    return finish(a,[(26,0,-5.9,21,74,19,'HSLetter'),(24,0,-5.91,2.51,51,11.96,'HSLetter'),
                     (25,0,-5.91,-8.24,69,12.1,'HSLetter')])


def apartment():
    a=Part('SM_Flat214')
    # One continuous UCX under the planks. The joints do not catch the capsule.
    a.box((0,0,-6.67),(640,600,10.6),'Rubber')
    for j in range(32):
        y=-300+600*(j+.5)/32
        cuts=[-320]+[x for x in range(-286+((j*51)%87),320,142) if x<294]+[320]
        for x0,x1 in zip(cuts,cuts[1:]):
            a.box(((x0+x1)/2,y,-.7),(x1-x0-.17,18.57,1.4),'Oak',.095)
    a.hull((0,0,-6),(640,600,12))
    a.box((0,0,286),(640,600,12),'Plaster')
    a.hull((0,0,286),(640,600,12))
    for k in range(3):
        def spot(inset,z):
            return (320-inset,0,z) if not k else (0,(300-inset)*(1 if k==1 else -1),z)
        def size(length,depth,height):
            return (depth,length,height) if not k else (length+40,depth,height)
        p=spot(0,140)
        a.box(p,size(600,20,280),'Paperwall')
        a.hull(p,size(600,20,280))
        a.box(spot(11,39),size(580,2.4,78),'Oak')
        for z,depth,h,w,colour in [(3.5,6.1,7,578,'Oak'),(9,4,3.8,576,'Oxblood'),
                (78.6,4.1,5,579,'Oak'),(82.36,5.9,3.15,580,'Oak'),(84.29,3.46,1.1,578,'Brass'),
                (271.05,4.8,5.8,580,'Cream'),(275.5,7.3,5.21,578,'Ivory'),(278.73,11.87,2.5,572,'Cream')]:
            a.box(spot(10+depth*.5,z),size(w,depth,h),colour,min(.72,h*.33))
        for i in range(-6,7):
            x,y,z=spot(12.6,43.53)
            a.box((x if not k else 44*i,y if k else i*44,z),size(4.2,2.12,66.1),'Oak',.53)
    # Back of the entrance wall, fitting around the 120 cm jamb.
    for s in (-1,1):
        a.box((-308.8,s*181,138),(1.6,217,276),'Paperwall')
        a.box((-307.3,s*181,39),(2.3,216.9,78),'Oak')
        for z in (5,80):
            a.box((-304.9,s*181,z),(4.5,217,7.1),'Oak',.51)
    a.box((-308.8,0,254.5),(1.6,145.12,45.1),'Paperwall')
    # Enamel switch and wire from the ceiling rose.
    a.rod((-306,-102,148),(-306,-102,279),.8,'Cream')
    a.box((-305,-102,145),(6,11.5,14.4),'Rubber',1.31)
    a.rod((-302,-102,145),(-300,-102,145),4.21,'Ivory',18)
    a.rod((-300,-102,145),(-298,-102,145),2.81,'Rubber',18)
    a.rod((0,0,274),(0,0,280),10.4,'Iron',24)
    a.rod((0,0,239),(0,0,277),.78,'Rubber',10)
    a.rod((0,0,234),(0,0,242),3.7,'Brass')
    sew.shell(a,[sew.oval(0,0,z,r,r,44) for z,r in [(218,9),(220,17),(225,24),(230,26),(231.5,25),
                    (236,9),(237,6)]],['Shade','Shade','Shade','Brass','Olive','Brass'])
    return finish(a)


def weave():
    """Tileable tangents (RG), thread luminance (B). No external texture input."""
    n=1024
    rng=np.random.default_rng(2160)
    y,x=np.mgrid[0:n,0:n] * (2*pi/n)
    warp=141*x+.31*np.sin(9*y)+.26*np.sin(15*x-3*y)
    weft=166*y+.38*np.sin(16*x+5*y)
    bias=np.cos(41*x+56*y)
    cotton=(.7*np.sin(warp)+.3*np.sin(weft))*(.74+.23*bias)
    grain=rng.normal(size=(n,n))
    slubs=np.repeat(rng.normal(size=(1,n)),n,axis=0)*.021 + .029*np.sin(11*y-3*x)
    h=cotton*.16+grain*.047
    packed=np.stack([.5+np.roll(h,1,1)-np.roll(h,-1,1),.5+np.roll(h,1,0)-np.roll(h,-1,0),
                     .77+.12*cotton+.051*grain+slubs],axis=-1)
    rgb=np.round(255*packed.clip(.02,.98)).astype('uint8')

    def chunk(name,body):
        return struct.pack('>I',len(body))+name+body+struct.pack('>I',zlib.crc32(name+body))

    raw=b''.join(b'\0'+row.tobytes() for row in rgb)
    image=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))
    image+=chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    Export56.checked(OUT/'T_Weave.png').write_bytes(image)


def build():
    if not bpy.app.background or not __debug__:
        raise RuntimeError('Use a background process with assertions enabled.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=.01
    (OUT/'FBX').mkdir(parents=True,exist_ok=True)
    weave()
    exports = [
        finish(*sew.jacket()), RoomFurniture56.bed(), RoomFurniture56.table(),
        RoomFurniture56.desk(), RoomFurniture56.chair(), bedside(), window(), hall_bench(),
        book_rail(), wardrobe(), carpet(), wall_light(), apartment(),
        intercom(), intercom(line=True), isolator(), ticket(), waystation(),
        plate('Drive', 16, 94, 19, 'Iron'), plate('InnerGate', 17, 119, 27),
        plate('Admitted', 27, 140, 27, 'Verde'), plate('Housing', 33, 128, 26),
        plate('FlatNumber', 34, 68, 18, 'Oxblood')]
    assert len(set(exports))==len(exports)
    report={}
    for name in exports:
        obj=bpy.data.objects[name]
        bpy.context.view_layer.update()
        obj.data.calc_loop_triangles()
        assert len(obj.data.uv_layers)==2 and not obj.data.validate(),name
        bad=[t for t in obj.data.loop_triangles if t.area < 1e-7]
        assert not bad,(name,len(bad))
        report[name]=dict(tri=len(obj.data.loop_triangles),hulls=len(obj.children),
                          slots=[s.name for s in obj.material_slots],size=[round(d,4) for d in obj.dimensions])
        path=Export56.checked(OUT/'FBX'/(name+'.fbx'))
        path.unlink(missing_ok=True)
        Export56.export(obj,OUT)
    Export56.checked(OUT/'Housing.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('Housing',len(exports),'meshes',sum(r['tri'] for r in report.values()),'triangles',
          sum(r['hulls'] for r in report.values()),'hulls')


if __name__ == '__main__':
    build()

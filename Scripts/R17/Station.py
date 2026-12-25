"""R-17 transceiver, ventilation, panels, printed documents and light fixtures."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from WatchmanTools import Piece, block, wrap, barrel, bpy, mats, V, sin, cos, pi, export
import WatchmanTools as kit

for s in ('White','Mint','Print','Dial','Rust','Cast','Tile'):
    mats[s]=bpy.data.materials.new(s)
parts=[]
def begin(n):
    return Piece(n,(0,0,0))
def done():
    obj=kit.part.finish()
    obj.location=(len(parts)*230,0,0)
    parts.append(obj)
def panel(i,x,y,z,w,h,lit=False,flat=False,material=None,uv=None):
    # Author front-facing print with atlas padding. Y here is Blender Y.
    p=kit.part
    a=len(p.verts)
    for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
        p.verts.append(V((x+(v*h/2 if flat else 0),y-u*w/2,z+(0 if flat else v*h/2))))
    uu=i%4*25
    vv=(7-i//4)*12.5
    p.face([a,a+1,a+2,a+3],material or ('Dial' if lit else 'Print'),
           uv or [(uu+.36,vv+.34),(uu+24.64,vv+.34),(uu+24.64,vv+12.16),(uu+.36,vv+12.16)],False)
def knob(x,y,z,r,m):
    barrel((x,y,z),(-1,0,0),[(0,r),(.34*r,r),(.44*r,r*.84)],'Steel',16)
    barrel((x,y,z),(-1,0,0),[(.44*r,r*.89),(1.34*r,r*.86),(1.43*r,r*.75)],m,20)
    block((x-r*1.44,y,z+.45*r),(.08,.16*r,.54*r),'Ivory')
def screw(x,y,z):
    barrel((x,y,z),(-1,0,0),[(0,.49),(.26,.5),(.39,.36)],'Steel',8)
    block((x-.4,y,z),(.06,.64,.114),'Black')
begin('Station')
# Unit pivot at intake. Leave the interactive seal at (0,0,153) completely uncovered.
block((15,-73,91),(28,190,178),'Iron',1.9)
block((1,-73,133),(3,187,89),'Green',1)
block((-21,-73,81),(80,192,6),'Green',1.2)
block((-60,-73,81),(3,191,3),'Rim',.6)
for y in [0,-145]:
    block((-22,y,39),(69,41,77),'Green',2)
    for z in (17,46,67):
        block((-57,y,z),(2,37,19),'Iron',.5)
        block((-59,y,z+3),(4,16,2),'Steel')
for i,(y,z,w,h) in enumerate([(-41,155,34,19),(-81,155,34,19),(-61,132,74,13),(-131,145,38,31)]):
    block((-2,y,z),(4,w+5,h+5),'Black',1.6)
    block((-4,y,z),(1,w+1,h+1),'Steel',.45)
    panel(i,-4.6,y,z,w,h,True)
    for a in (-1,1):
        for b in (-1,1):
            screw(-4,y+a*(w/2+1.4),z+b*(h/2+1.4))
panel(12,-.61,0,119,32,14)
panel(30,-.61,-62,119,70,10)
for j in range(6):
    y=-28-j*13
    knob(-.54,y,108,4.3,'Black')
    for k in range(10):
        t=(k-4.5)*.47
        block((-.64,y+5.5*sin(t),108+5.5*cos(t)),(.14,.44,.45),'Ivory')
    knob(-.54,y,96,1.5,'Red' if j==0 else 'Steel')
    wrap([(-3,y,96),(-6,y,97.4)],.46,'Steel')
    knob(-.54,-159,158-10*j,2.3,'Black')
for y in (19,-20,-103,-165):
    for z in [93,122,172]:
        screw(-.51,y,z)
for j in range(10):
    block((-.7,-128,120-j*2.5),(.65,37,1.35),'Black')
for j in range(5):
    knob(-.5,12-j*6,102,1.48,'Amber' if j%2==0 else 'Black')
    knob(-.5,12-j*6,93,1.8,'Black')
for y in (14,-152):
    wrap([(-1,y,169),(-5,y,169),(-7,y,167),(-7,y,140),(-5,y,138),(-1,y,138)],.84,'Steel')
for j in range(3):
    wrap([(-2,8-6*j,93),(-12,8-6*j,88),(-26,12-7*j,85),(-35,9-9*j,85),(-36,-4-8*j,85),(-20,-18-10*j,85)],.57,'Rubber')
for i in range(2):
    block((-39,-55-i*20,84.85),(27,20,1.1),'Card')
    panel(21+2*i,-39,-55-i*20,85.45,19,26,flat=True)
wrap([(-51,-38,84.6),(-31,-35,84.6)],.55,'Black')
done()
begin('Breaker')
block((9,0,0),(18,76,100),'Green',1.6)
block((0,0,0),(3,72,96),'Iron',1)
block((-2,0,0),(3,39,30),'Black')
for y in [-13,13]:
    wrap([(-4,y,-7),(-12,y,7)],1.9,'Steel')
wrap([(-12,-17,7),(-12,17,7)],3,'Red',16)
for y in (-32,32):
    for z in (-43,43):
        screw(-1.5,y,z)
for y in (-24,-12,0,12,24):
    wrap([(6,y,47),(6,y,124)],1.6,'Iron')
panel(11,-1.65,0,-29,42,17)
for i in range(4):
    block((-2.3,0,24+i*4),(2,42,2),'Black')
done()
begin('Fixture')
block((0,0,0),(34,144,7),'Iron',1)
block((0,0,-3),(31,140,2),'Ivory')
for x in (-8,8):
    wrap([(x,-65,-7),(x,65,-7)],2.3,'White',12)
    for s in (-1,1):
        block((x,s*65,-6),(7,6,9),'Rubber')
        wrap([(x,s*56,0),(x,s*56,38)],.55,'Iron')
for y in range(-57,59,19):
    wrap([(-16,y,-2),(-16,y,-10),(16,y,-10),(16,y,-2)],.44,'Iron',6)
done()
begin('Cage')
for s in (-1,1):
    block((7,0,s*15),(23,24,4),'Iron')
wrap([(0,0,-13),(0,0,13)],7,'Amber',16)
for j in range(8):
    x,y=9*sin(j*pi/4),9*cos(j*pi/4)
    wrap([(x,y,-14),(x,y,14)],.69,'Iron',6)
done()
begin('Tray')
for y in (-23,23):
    block((0,y,0),(200,3,13),'Iron')
for x in range(-97,100,14):
    block((x,0,-5),(3,45,2),'Steel')
for j in range(7):
    y=j*5.5-17
    wrap([(-100,y,0),(-50,y+2,-1),(20,y-1,1),(100,y,0)],2.35,'Rubber' if j!=2 else 'Rust',8)
wrap([(-100,62,0),(100,62,0)],16,'Iron',20)
for x in range(-96,100,12):
    wrap([(x,62,0),(x+2,62,0)],16.6,'Steel',16)
wrap([(-100,16,-3),(-50,16,-18),(10,18,-24),(53,22,-22),(100,16,-3)],1,'Black',8)
done()
for i in (4,5,6,7,8,9,10,16,17,20,21,22,23,24,25,28,29,31):
    begin('Print'+str(i))
    block((.6,0,0),(1,100,50),'Black')
    panel(i,0,0,0,100,50)
    done()
export(parts,'Station')

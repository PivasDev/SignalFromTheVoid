"""Cable trays, vent return, suppressed fire station and practical light fittings."""
from math import pi,sin,cos

def route(Assembly,day,night):
    a=Assembly('Services')
    # Upper segregated signal ladder, lead out of the run into boxes over the intercom.
    for y in (196,236):
        for z in (275,283): a.box((1100,y,z),(580,3,2.1),'Steel',.27)
        a.box((1100,y,279),(580,1.8,6),'Raceway')
    for i in range(36):
        x=813+i*16.25
        a.box((x,216,276),(3,40,2),'Steel',.2)
        for y in (194,238): a.rod((x,y+1,279),(x,y-1,279),1,'Iron',6)
    for i in range(7):
        y=201+i*5
        a.rod((806,y,279.3),(1393,y,279.3),2.21,'Rubber' if i not in (2,5) else 'Oxblood',12)
    for x in (844,998,1172,1350):
        a.box((x,216,273),(6,54,2),'Iron',.26)
        for y in (191,241):
            a.rod((x,y,269),(x,y,320),.77,'Steel')
            for z in (270,275,316): a.rod((x,y,z),(x,y,z+2),1.57,'Iron',6)
            a.box((x,y,319),(7,8,2),'Steel',.31)
        for i in range(3):
            a.sweep([(x+11+4*i,202+4*i,281),(x+11+4*i,234,286),(x+11+4*i,242,288),
                     (x+11+4*i,249,288),(x+11+4*i,264,286),(x+11+4*i,282,286)],1.55,'Rubber')
        a.box((x+14,284,286),(23,12,16),'Iron',1.11)
        a.box((x+14,277,286),(23.8,2,16.4),'Raceway',.59)
        for h in [280,292]:
            for dx in [5,23]: a.bolt((x+dx,275.8,h),.68)
    for x in (994,1007):
        a.sweep([(x,286,243),(x,286,246),(x-6,286,248),(x-16,286,248),(x-23,286,250),
                 (x-25,286,256),(x-25,286,268),(x-20,286,274),(x+2,286,275),(x+11,286,280)],1.22,'Rubber')
    for x in [823,1376]:
        a.box((x,216,281),(26,50,17),'Iron',.42)
    # Process water, bonded sleeves and continuous cross-wall conduit.
    for y,z,r,mat in [(265,259,5.8,'Olive'),(-235,263,10,'Olive'),(-267,248,4.1,'Iron'),(-270,226,2.1,'Steel')]:
        left,right=(810,1390)
        if y>0: right=888
        a.rod((left,y,z),(right,y,z),r,mat,24)
        for x in ([817,874] if y>0 else [817,957,1120,1309,1383]):
            for d in (-1,1):
                a.rod((x+d*.33,y,z),(x+d*2.1,y,z),r+2.6,'Steel',24)
            a.rod((x-.31,y,z),(x+.31,y,z),r+2.31,'Rubber',24)
            for k in range(8):
                yy=y+(r+1.4)*cos(k*pi/4)
                zz=z+(r+1.4)*sin(k*pi/4)
                a.rod((x-3.04,yy,zz),(x+3.04,yy,zz),.77,'Iron',6)
        for x in ([867] if y>0 else [873,1030,1230,1340]):
            a.rod((x-2,y,z),(x+2,y,z),r+.87,'Steel',24)
            a.rod((x,y,z+r),(x,y,318),1.06,'Steel')
            a.box((x,y,319),(8,9,2),'Iron',.32)
    a.sweep([(888+14*sin(t*pi/16),279-14*cos(t*pi/16),259) for t in range(9)]+[(902,294,259)],5.8,'Olive',24)
    a.rod((902,285,259),(902,290,259),8.1,'Steel',24)
    for z in (259,266):
        a.rod((1082,283,z),(1370,283,z),1.47,'Steel')
        a.box((1081,285,z),(10,10,6.9),'Iron',.43)
        a.sweep([(1370+13*sin(t*pi/16),270+13*cos(t*pi/16),z) for t in range(9)]+[(1383,-276,z)],1.47,'Steel')
        for y in (237,143,44,-64,-165,-250):
            a.box((1386,y,z),(8,3,5),'Iron',.41)
    for x in (893,908,938):
        a.rod((x,-268,130),(x,-268,249),2.15,'Steel')
        for z in (131,158,204,239): a.rod((x,-268,z),(x,-268,z+4),2.89,'Iron',8)
    a.box((913,-273,14),(84,28,10),'Iron',.37)
    # Branch feeding the hydrant stack.
    for z in (13,124,230,259):
        a.rod((1369,264,z),(1369,264,z+6),7.3,'Steel',18)
        a.box((1382,264,z+3),(16,8,4),'Iron',.42)
    a.rod((1369,264,0),(1369,264,320),5.92,'Olive',24)
    for x in (889,1098,1347):
        a.box((x,-158,303),(184 if x==1098 else 196,66,31),'Raceway',.66)
    a.box((1100,-158,303),(584,62,29),'Raceway',.34)
    for x in [814,966,1044,1150,1239,1384]:
        a.box((x,-158,302),(5,71,36),'Steel',.45)
        for y in (-193,-123):
            a.rod((x,y,280),(x,y,320),.77,'Steel')
            a.rod((x,y,280),(x,y,285),1.54,'Iron',6)
    for y in (-144,145):
        a.box((1387,y,41),(7,93,47),'Iron',.79)
        a.box((1382,y,41),(3,84,40),'Rubber',.47)
        for i in range(10): a.box((1380,y,24+i*3.79),(6,81,1.38),'Raceway',.33,-.4,'Y')
    b=Assembly('Fixtures')
    for x,y,z,length in [(952,57,281,135),(1250,48,288,126),(1618,0,265,119),(685,0,272,92),(951,505,295,121)]:
        for off in [-.35*length,.35*length]:
            b.rod((x+off,y,z+2),(x+off,y,320),.72,'Iron')
            b.rod((x+off,y,317),(x+off,y,320),3.78,'Steel')
        b.box((x,y,z),(length,25,7),'Iron',.91)
        b.box((x,y,z-3.95),(length+2,27,2.6),'Steel',.6)
        b.box((x,y,z-5.5),(length-3,24,1),'Ivory',.23)
        for off in (-7,7):
            b.rod((x-length/2+1,y+off,z-8),(x+length/2-1,y+off,z-8),1.96,'Ivory')
            if y!=505:
                day.rod((x-length/2+4,y+off,z-8),(x+length/2-4,y+off,z-8),2.04,'Tube')
            for s in (-1,1):
                b.box((x+s*(length/2-2),y+off,z-7.3),(4,6,6.72),'Raceway',.63)
        for s in (-1,1):
            b.rod((x-length/2,y+s*12,z-10),(x+length/2,y+s*12,z-10),.5,'Steel',8)
        for off in (-.39,-.13,.13,.39):
            dx=off*length
            b.sweep([(x+dx,y-13,z-4),(x+dx,y-13,z-10),(x+dx,y-10,z-12),(x+dx,y+10,z-12),
                     (x+dx,y+13,z-10),(x+dx,y+13,z-4)],.45,'Iron',8)
        b.sweep([(x,y,z+1),(x,y,z+9),(x,y+6,z+17),(x,y+20,z+20),(x,y+26,z+25),(x,y+26,320)],.92)
    for x,y,z,s in [(1390,87,200,-1),(810,-104,199,1),(1859,0,255,-1)]:
        b.box((x+s*2,y,z),(5,22,37),'Iron',1.18)
        b.rod((x+s*9,y,z-14),(x+s*9,y,z+14),6.88,'Oxblood',24)
        for h in [-14,14]: b.rod((x+s*9,y,z+h-2),(x+s*9,y,z+h+2),8.37,'Steel',20)
        for h in range(-10,11,5): b.rod((x+s*9,y,z+h-.56),(x+s*9,y,z+h+.56),8.37,'Iron',20)
        for j in range(-2,3):
            yy=y+8.34*sin(pi*j/4)
            xx=x+s*(9+8.34*cos(pi*j/4))
            b.rod((xx,yy,z-14),(xx,yy,z+14),.67,'Iron',8)
        night.rod((x+s*9,y,z-12),(x+s*9,y,z+12),7.11,'Beacon',24)
        b.rod((x+3*s,y,z+18),(x+3*s,y,318),1.21,'Steel')
    b.box((1387,-155,194),(6,103,26),'Iron',.76)
    b.label('Route',(1383.8,-155,194),101,24,(0,-1,0))
    b.box((813,151,165),(6,98,31),'Iron',.71)
    b.label('Restricted',(816.3,151,165),96,29,(0,1,0))
    b.box((1388,185,168),(4,35,43),'Oxblood',.46)
    b.label('Safety',(1385.8,185,168),34,41,(0,-1,0))
    f=Assembly('Extinguisher')
    f.box((1384,185,97),(12,9,68),'Iron',.46)
    f.rod((1369,185,62),(1369,185,115),9.23,'Oxblood',36)
    for i,r in enumerate((9.2,8.91,8.1,6.8,4.8)):
        f.rod((1369,185,115+i*1.5),(1369,185,116.5+i*1.5),r,'Oxblood',36,r-.64)
    for z in (60,73,109): f.rod((1369,185,z),(1369,185,z+3),9.55,'Iron',36)
    f.rod((1369,185,122),(1369,185,131),2.96,'Brass')
    f.box((1369,180,130),(4,19,2),'Iron',.56,-.14)
    f.box((1369,180,133),(3.3,19,1.44),'Oxblood',.5,-.38)
    f.sweep([(1369,185,128),(1369,199,128),(1369,203,124),(1369,204,116),(1369,201,95)],1.41)
    f.rod((1369,201,96),(1369,199,73),2.05,'Bakelite',20,4.2)
    f.label('Fire',(1359.64,185,92),12.26,23,(0,-1,0))
    f.hull((1374,185,95),(31,32,78))

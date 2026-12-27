"""Service cage ST. Modules face the viewer on local +X unless built directly in room space."""
from math import pi,sin,cos
from Mesh import module
SIGNS=(-1,1)
BASE='Центр пола ST. Выход по +X.'
MOUNT='Привалочная плоскость. Лицевая сторона +X.'
def label(m,x,y,z,w,h,key,s=1,bolts=True):
    m.box((x+.51*s,y,z),(1.02,w,h),'Iron',min(.39,h*.04))
    m.face(key,(x+1.075*s,y,z),w-.62,h-.62,(0,s,0))
    if bolts:
        for a in SIGNS:
            for b in SIGNS:
                m.screw(x+1.08*s,y+a*(w*.5-1.48),z+b*(h*.5-1.46),min(.44,h*.042),s)
def ribs(m,x,y,z,w,h,s=1,n=10):
    m.box((x+s*.64,y,z),(1.28,w,h),'Iron',.54)
    m.box((x+s*1.38,y,z),(.27,w-2,h-2),'Rubber')
    for i in range(n):
        m.box((x+s*2.11,y,z+(i-(n-1)/2)*(h-4)/n),(2.1,w-4,.48),'Duct',.11,-.26*s,'Y')
    for a in SIGNS:
        for b in SIGNS:m.screw(x+s*1.34,y+a*(w/2-1.84),z+b*(h/2-1.58),.49,s)
@module('LiftFrame','Силовая клетка','Сварной каркас, стойки, накладки, потолочные балки и боковые карманы дверей.',BASE,'ST')
def frame(m):
    # Floor is continuous under the moving shoes, lip and tread share Z=0.
    m.box((0,0,-6.41),(400,600,12),'Iron',solid=True)
    m.box((0,0,304),(400,600,12),'Iron',solid=True)
    m.box((-196,0,149),(8,600,298),'Dark',solid=True)
    for s in SIGNS:
        m.box((0,s*296,149),(400,8,298),'Dark',solid=True)
        for x,w in [(183,6),(207,6)]:
            # The nickel jamb defines the visible 120 cm opening. Leave the steel
            # return behind it, without moving the solid envelope or the door pocket.
            m.box((x,s*180.65,149),(w,238.7,298),'Iron')
            m.hull((x,s*180,149),(w,240,298))
        m.box((197,s*250,149),(14,100,298),'Cast')
        for x in (-186,176):
            m.box((x,s*285,149),(12,14,298),'Dark',.64)
            for z in [24,258]:
                m.box((x,s*276, z),(12,5,42),'Iron',.49)
                for j in SIGNS:m.nut((x,s*273,z+j*15),1,1.36,1.4,-s)
        for z in [17,262]:
            m.box((-4,s*286,z),(356,6,14),'Dark',.62)
        m.box((-4,143*s,293),(376,281,10),'Panel',.46)
        for j in range(3):
            m.box((-4,s*(48+j*94),287.25),(356,93,.98),'Blade',.28)
        for x in [-146,-61,61,146]:
            m.box((x,s*142.5,283.5),(8,284,7),'Iron',.48)
            m.box((x,s*142.5,280),(11,284,1.4),'Steel',.23)
    # Keep a continuous 18 cm pocket between the two jamb skins for the hanger.
    m.box((195,0,266),(30,120,64),'Iron')
    for x in (183,207):m.box((x,0,227),(6,120,14),'Iron')
    m.hull((195,0,259),(30,120,78))
    for z in (13,265): m.box((-186,0,z),(8,568,14),'Dark',.56)
    for y in [-189,0,189]: m.box((177,y,277),(6,8,20),'Dark',.48)
    m.socket('PlayerStart',(0,0,94))
    m.socket('Threshold',(196,0,0))
    m.socket('Console',(177,108,0),180)
    for tag,s in [('Left',-1),('Right',1)]: m.socket(tag,(195,s*30.5,0))
@module('LiftLining','Кассеты стен','Раздельные поля листовой стали с теневым швом и отбойным листом.',BASE,'ST')
def lining(m):
    def panel(x,y,w,axis,sg):
        def plate(d,z,t,h,mat,b):
            m.box((x+d*sg if not axis else x,y+d*sg if axis else y,z),
                  (t,w,h) if not axis else (w,t,h),mat,b)
        plate(1.45,143,2.9,283,'Blade',.51)
        for z,h,mat in [(25,43,'Duct'),(74,53,'Blade'),(173,142,'Panel'),(260,30,'Blade')]:
            plate(3.62,z,1.44,h,mat,.38)
        for z in [47,101.1,244.6]:plate(4.38,z,.44,.66,'Iron',.12)
        if not axis:
            for a in SIGNS:
                for z in (8,40,108,237,270): m.screw(x+sg*4.36,y+a*(w/2-3.5),z,.63,sg)
    for s in SIGNS:
        for i in range(4):panel(-135+i*87,s*292,86.46,1,-s)
        for y,w in [(114,87),(217.5,118)]:panel(180,y*s,w,0,-1)
        for z in (9,48,105,242):
            m.box((-5,286.96*s,z),(348,1.35,2.65),'Steel' if z==105 else 'Iron',.3)
        m.box((174,172*s,8),(4,207,14),'Dark',.42)
    for i in range(6):panel(-192,-235+i*94,93.46,0,1)
    for z in (9,48,105):m.box((-186.95,0,z),(1.35,561,2.65),'Steel' if z==105 else 'Iron',.3)
    m.box((174,-179,104),(4,205,6),'Steel',.36)
    m.box((174,218,104),(4,117,6),'Steel',.36)
@module('LiftFloor','Рифлёный настил','Сменные карты с утопленными винтами, светлая кромка и предупреждение у порога.',BASE,'ST')
def tread(m):
    for i in range(3):
        for j in range(4):
            x,y=-125.5+i*121,-214.5+143*j
            m.box((x,y,-.26),(120.56,142.55,.52),'Tread',.145)
            for a in SIGNS:
                for b in SIGNS:
                    if not m.low:
                        p=(x+a*56.3,y+b*67)
                        m.rod((*p,-.25),(*p,.046),1.13,'Iron',12)
                        m.rod((*p,.046),(*p,.103),.82,'Steel',8)
    m.hull((-4,0,-2),(374,576,4))
    for y in (-132,0,132):
        m.box((169,y,-.19),(17,130,.6),'Dark',.12)
        m.face('Stripe',(169,y,.15),129,14,(0,1,0),(-1,0,0))
    for x in (158,179):m.box((x,0,-.11),(1.64,394,.52),'Steel',.18)
@module('LiftRail','Поручень','Гнутый трубчатый поручень с обжимными муфтами и заполированной серединой.',MOUNT,'ST')
def rail(m):
    pts=[(2,-79,0)]+[(5+7*sin(t*pi/14),-72-7*cos(t*pi/14),0) for t in range(8)]
    end=[(x,-y,z) for x,y,z in pts[::-1]]
    m.tube(pts+[(12,-48,0)],2.36,'Steel',24)
    m.tube([(12,48,0)]+end,2.36,'Steel',24)
    m.rod((12,-48,0),(12,48,0),2.36,'Buff',24)
    for s in SIGNS:
        m.rod((12,s*72,0),(12,s*66,0),2.72,'Brass',20)
        y=s*79
        m.box((.35,y,0),(1.2,14,18),'Dark',.48)
        m.rod((.9,y,0),(3,y,0),5.47,'Iron',24,4.83)
        m.rod((3,y,0),(4.4,y,0),3.46,'Nickel',20)
        for a in SIGNS:
            for b in SIGNS:m.nut((.89,y+a*4.8,b*6.36),r=.72,length=.74)
    m.hull((8,0,0),(13.2,162,5.3))
@module('LiftRepair','Ремонт','Заплата на нижнем листе, следы сварки и сменный короб кабеля.',MOUNT,'ST')
def patch(m):
    m.box((.32,0,0),(.72,45,17),'Duct',.31,.033)
    for s in SIGNS:
        for j in range(6):
            y=-20+j*8
            m.nut((.74,y,s*6+.033*y),r=.73,length=.71)
        m.box((.77,22*s,.7*s),(.52,.77,16),'Iron',.21,.033)
    if not m.low:
        for j in range(39):
            y=-21.5+1.14*j
            m.box((.76,y,-8.32+.033*y),(.39,1.3,.58+.14*cos(y)),'Nickel' if not j%5 else 'Iron',.14,.18)
    label(m,0,-7,16,24,8,'Tab')
@module('LiftAir','Вытяжка','Двухрядный воздухозаборник, каналы и жалюзи.',MOUNT,'ST')
def air(m):
    ribs(m,0,0,0,84,27)
    for y in (-24,0,24):m.box((3.3,y,0),(1.04,1.43,24),'Steel',.21)
@module('LiftDoorGear','Привод','Линейная направляющая, ролики, полозья и неподвижные косяки.',BASE,'ST')
def track(m):
    for s in SIGNS:
        for x in (181,210):
            # Recess the backing. With the old flush box the iron and nickel
            # competed for depth on the entire inner face in both LODs.
            m.box((x,s*65.55,110),(10.2,8.9,220),'Iron',.67)
            face=x+(-.1 if x<200 else .1)
            m.box((face,s*60.65,110),(10.6,1.3,220),'Nickel',.18)
            m.hull((x,s*65,110),(10.4,10,220))
            m.box((x-5.34 if x<200 else x+5.34,s*68,110),(3.4,6,220),'Dark',.49)
            for z in (8,45,102,155,211):m.nut((x-7.2 if x<200 else x+7.2,68*s,z),sign=-1 if x<200 else 1,r=.93)
        # The exposed horizontal rail and pulley housings sit above the clear opening.
        m.rod((168,s*113,232),(168,s*113,238),2.6,'Dark')
        m.rod((168,s*114,229),(168,s*114,239),2.3,'Steel')
        for x in (168,216):
            m.rod((x-2,s*126,229),(x+2,s*126,229),7.2,'Duct',24)
            m.rod((x-2.6,s*126,229),(x+2.6,s*126,229),3.2,'Iron',16)
    m.box((172.85,0,227),(14.1,280,16),'Dark',.56)
    m.box((165.4,0,228),(1.3,241,10.64),'Rubber',.27)
    for z in (223.6,233.1):
        m.box((164,0,z),(2.4,243,1.57),'Steel',.29)
    for y in range(-115,120,23):m.nut((164,y,233.52),sign=-1,r=.82,length=.97)
    m.box((218,0,228),(6,272,16),'Iron',.49)
    m.face('Stripe',(221.08,0,228),253,12)
    m.box((195,0,.44),(34,127,.88),'Steel',.23)
    for x in (180,183,186,191,195,199,204,207,210):
        m.box((x,0,.99),(1.52,121,.28),'Iron' if 189<x<202 else 'Nickel',.11)
    m.hull((195,0,.57),(34,124,1.14))
def leaf(s):
    @module('LiftLeft' if s<0 else 'LiftRight','Створка '+('Л' if s<0 else 'П'),'Закрытое положение. Ход по Y на '+str(s*63)+' см. Каретка движется вместе с полотном.','Под центром закрытого полотна на чистом полу.','Mechanism')
    def build(m):
        m.box((0,0,111),(6.4,60.74,219),'Dark',.46)
        m.hull((0,0,111),(8.8,61,219))
        for f in SIGNS:
            for z,h,k in [(31,54,'Duct'),(108,96,'Blade'),(185,54,'Blade')]:
                m.box((f*3.7,0,z),(1,55,h),k,.36)
            for y in (-27.9,27.9):
                m.box((f*3.82,y,111),(1.29,2.33,217),'Steel',.22)
                for z in (7,52,65,144,169,209):m.screw(f*4.5,y,z,.59,f)
            for z in (14,28,42):
                m.box((f*4.34,0,z),(.485,46,3.2),'Iron',.19)
            for y in (-17,-11,11,17):
                m.box((f*4.23,y,108),(.46,1.7,78),'Dark',.22)
            for z in (61,157,213):
                m.box((f*4.28,0,z),(.66,54,1.81),'Iron',.19)
            m.face('Stripe',(f*4.28,0,150),51,8.4,(0,f,0))
            # pressed vertical inspection cover, black gasket, four captive screws
            m.box((f*4.39,0,186),(.56,38,29),'Rubber',.26)
            m.box((f*4.83,0,186),(.58,36,27),'Iron',.21)
            ribs(m,f*5.1,0,186,33,23,f,8)
        m.box((0,-29.93*s,111),(8,1.14,218),'Rubber',.3)
        for y in (-16,16):
            m.box((0,y,225),(4,6,10),'Duct',.37)
            m.rod((-3.5,y,228.5),(3.5,y,228.5),3.8,'Iron',20)
            # Outside trolley on the exposed drive belt, aligned with the inner shoe.
            m.rod((-30.3,y,228.5),(-34,y,228.5),3.8,'Steel',24)
            m.rod((-34,y,228.5),(-35,y,228.5),2.3,'Iron',16)
            m.nut((-35,y,228.5),sign=-1)
        m.socket('Open',(0,s*63,0))
for s in SIGNS:leaf(s)

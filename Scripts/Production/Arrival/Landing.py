"""Fixtures, moving assemblies and the arrival desk."""
from math import pi,sin,cos
from Mesh import module
from Cabin import label,ribs,SIGNS,MOUNT
@module('LiftDial','Индекс уровня','Семисегментный указатель −01. Отдельные материалы светящихся и тёмных сегментов.',MOUNT,'ST')
def dial(m):
    m.box((5.5,0,0),(11,79,17.4),'Dark',.94)
    m.box((11.3,0,0),(.72,76.8,16.28),'Steel',.32)
    m.box((12,0,0),(.96,73,14.75),'Black',.42)
    for a in SIGNS:
        for b in SIGNS:m.screw(11.7,a*37.3,b*6.46,.56)
    for y,char in [(13,'g'),(-1,'abcdef'),(-15,'bc')]:
        for i,(oy,z) in enumerate([(0,6.3),(-4.1,3.2),(-4.1,-3.2),(0,-6.3),(4.1,-3.2),(4.1,3.2),(0,0)]):
            m.box((12.59,y+oy,z*.78),(.22,7.1 if not oy else 1.16,1.05 if not oy else 4.05),
                  'Pilot' if 'abcdefg'[i] in char else 'Rubber',.07)
    for i in (-1,0,1):m.box((12.6,28,3.5*i),(.25,4.5,.55),'Steel',.08)
    for i in [-1,1]:m.box((12.7,-28+i*2.1,0),(.46,1.34,5.7),'Signal',.15)
@module('LiftConsole','Пульт ПС-2','Пуск с окантовкой, грибок и переключатель ревизии. Точки использования вынесены перед нажимной поверхностью.','Центр основания у стены, +X к пассажиру.','ST')
def console(m):
    m.box((5,0,135),(10,38,113),'Dark',1.65,solid=True)
    m.box((10.4,0,135),(1.75,36.42,111.2),'Rubber',.57)
    m.box((11.8,0,135),(1.44,35.4,110.5),'Duct',.55)
    for s in SIGNS:
        for z in (83,108,149,187):m.screw(12.54,s*15.44,z,.69)
    label(m,12.54,0,179,26,9,'Line')
    ribs(m,12.5,0,163.5,24,14,1,6)
    for y,mat in [(-8,'Pilot'),(0,'Signal'),(8,'ColdRed')]:
        m.rod((12.5,y,151),(13.7,y,151),2.44,'Iron',24,2.03)
        m.rod((13.7,y,151),(14.6,y,151),1.51,mat,20,1.17)
    for z in (131,101):
        stop=z==101
        label(m,12.55,0,z+10.4,21,6.6,'Stop' if stop else 'Go',bolts=False)
        m.rod((12.5,0,z),(13.3,0,z),7.3 if stop else 6.68,'Ochre' if stop else 'Iron',40)
        m.rod((13.3,0,z),(15,0,z),5.81,'Black',36,5.09)
        m.ring((14.8,0,z),4.98,.71,'Brass' if stop else 'Buff',steps=40)
        for s in SIGNS:
            if stop:m.box((16.4,10.72*s,z),(9.2,1.14,15.4),'Red',.49)
        m.socket('Stop' if stop else 'Open',(14.6,0,z))
        m.socket('UseStop' if stop else 'UseOpen',(24 if stop else 20,0,z))
    for i in SIGNS:
        for j in SIGNS:m.screw(12.58,i*10,89+j*2,.52)
    m.rod((12.5,0,88),(15,0,88),3.5,'Iron',28,3.22)
    m.rod((15,0,88),(15.8,0,88),2.6,'Brass',22)
    m.box((15.84,0,88),(.12,.66,3.44),'Black',0,.18)
    for y in (-8,8):
        m.rod((4,y,77),(4,y,49),1.36,'Steel')
        for z in [76,57,53]:m.rod((4,y,z-1),(4,y,z+1),2.24,'Iron',8)
@module('LiftKey','Открытие','Ход −0,9 см по X. Кольцо и капсула подсветки.','Центр основания кнопки.','Mechanism')
def key(m):
    m.rod((0,0,0),(2.41,0,0),4.06,'Moss',32,3.83)
    m.ring((2.21,0,0),3.46,.22,'Signal',steps=32)
    for s in SIGNS:
        for i in SIGNS:m.box((2.44,s*1.52,i*.73),(.17,.42,2.08),'Ivory',.04,-s*i*.69)
    m.hull((1.2,0,0),(2.4,6.3,6.3))
@module('LiftMushroom','Грибок стоп','Фиксируемый шток. Ход −1,8 см по X.','Ось штока, торец гнезда.','Mechanism')
def stop(m):
    m.rod((0,0,0),(3.48,0,0),2.84,'Iron',24)
    m.tube([(x,0,0) for x in (2.6,3.34,4,5.83,6.48)],1,'Red',40,[4.5,6.12,6.74,6.74,5.78])
    m.ring((6.51,0,0),5.11,.22,'Red',steps=36)
    m.hull((3.25,0,0),(6.5,10.48,10.48))
@module('LiftNotice','Паспорт подъёмника','Допустимая нагрузка и рабочая инструкция, болты со шлицами.',MOUNT,'ST')
def notice(m):
    label(m,0,0,16.6,57,31,'Data')
    label(m,0,0,-22.9,57,41,'Rules')
    for s in SIGNS:m.box((.69,s*27,-1.88),(1.4,3,2.87),'Steel',.41)
@module('LiftLivery','Обозначение подъёмника','Номер машины и назначение.',MOUNT,'ST')
def livery(m):label(m,0,0,0,132,34,'Lift')
@module('LiftLimit','Предупреждение','Ограничение для проёма. Текст из FText.',MOUNT,'ST')
def limit(m):label(m,0,0,0,57,12,'Warning')
@module('LandingLintel','Обрамление шахты','Привязка стального шлюза к старой кладке. Глухие защёлки и опорные косынки.','Ось порога X=200.','AP')
def lintel(m):
    # Keep the plaster behind the steel header and nickel liner at both LODs.
    m.box((7.5,0,270.5),(6,600,99),'Wash')
    for s in SIGNS:
        m.box((7.5,s*181,110.5),(6,238,221),'Wash')
        m.box((12,s*214,5),(4,151,10),'Iron',.38)
        m.box((17,s*110,120),(14,66,240),'Blade',.78)
        m.hull((17,s*110,120),(14,66,240))
        for d in [-28,28]:
            m.box((25,s*(110+d),120),(4,7,240),'Iron',.48)
            for z in [7,38,122,203,233]:m.nut((27,s*(110+d),z),r=1.68,length=1.58)
        for z in (64,180):ribs(m,24,s*110,z,42,34,n=8)
        for y in [155,163]:
            m.rod((15,s*y,0),(15,s*y,320),2.48,'Steel',16)
            for z in (31,143,277):
                m.box((14,s*y,z),(10,8,5),'Iron',.3)
                m.nut((19,s*y,z))
        # paired steel wheel guards and replaceable yellow rub strips
        for y in [100,121]:
            m.box((31,s*y,39),(10,15,78),'Rubber',.94)
            for z in (15,33,51,69):m.box((36.37,s*y,z),(.8,14,6),'Ochre',.19,.28)
        m.hull((31,s*110,39),(11,36,78))
    m.box((15,0,249),(12,293,28),'Dark',.56)
    for s in SIGNS:
        for z in (241,256):m.nut((21,s*133,z),r=1.43,length=1.5)
    label(m,21,0,249,166,26,'Service')
@module('ArrivalIndex','КПП 01','Эмалированный указатель проходной и закрытого пути в жильё.',MOUNT,'AP')
def index(m):
    label(m,0,0,0,200,34,'Check')
    for s in SIGNS:
        m.box((3,s*97,0),(6.9,3.6,42),'Iron',.48)
        for z in (-15,15):m.nut((6.42,s*97,z),r=1.13)
@module('Residence','Указатель жилья','Направление к закрытому затвору.',MOUNT,'AP')
def home(m): label(m,0,0,0,134,22,'Home')
@module('LevelPlate','Метка уровня','Крупное обозначение уровня на площадке.',MOUNT,'AP')
def level(m):label(m,0,0,0,99,35,'Floor')
@module('DutyBoard','Стенд смены','Карман с маршрутными листами, сменные бирки на штырях, рейка заземления.',MOUNT,'AP')
def board(m):
    m.box((3,0,0),(6,196,122),'Dark',.79,solid=True)
    m.box((6.4,0,0),(1.4,189,115),'Blade',.55)
    for s in SIGNS:
        m.box((7.6,96*s,0),(3.52,4.1,119),'Steel',.37)
        m.box((7.6,0,59*s),(3.52,195,4.1),'Steel',.37)
    label(m,7.2,0,39,149,24,'Duty')
    for i in range(4):
        y=70-37*i
        m.box((7.66,y,-8),(1.04,34,50),'Dark',.22)
        m.box((8.18,y,-8),(.43,31,45),'Ivory',.16,.018*(i-2))
        m.face('Sheet',(8.46,y,-8),29,43)
        m.box((8.96,y,14),(1.23,10,3.82),'Nickel',.34)
        m.screw(9.63,y,14,.66)
    for y in (-59,-76):
        for j in range(4):
            z=17-j*15
            m.rod((7,y,z),(12,y,z),.78,'Brass')
            if (j==1)==(y==-59): continue
            m.box((9,y,z-5),(.72,7.22,10),'Ochre' if j==1 else 'Coat',.22,.19*j)
            m.ring((9.43,y,z-.4),1.18,.24,'Brass',steps=17)
    m.box((10,0,-46),(9.62,178,2),'Iron',.4)
    for i in range(3):m.box((10,41+i*2,-44.5+i*.77),(6,44,.71),'Ivory',.12)
@module('ArrivalRadio','Абонентская линия','Независимый прибор, отдельная решётка, шкала и подпружиненная клавиша. Привязка Ch01.Lift.Intercom.',MOUNT,'AP')
def radio(m):
    m.box((7,0,0),(14,48,75),'Dark',1.71,solid=True)
    m.box((14.4,0,0),(1.48,45,72),'Rubber',.53)
    m.box((15.71,0,0),(1.34,44,71),'Moss',.56)
    for s in SIGNS:
        for z in (-31,0,31):m.screw(16.44,19.4*s,z,.73)
    label(m,16.4,0,29,34,8,'Call',bolts=False)
    m.box((17,8,11),(1.3,21,17),'Black',.53)
    m.face('Dial',(17.69,8,11),19,15)
    m.rod((17.66,8,5.34),(18.86,8,5.34),1.18,'Brass',24)
    m.rod((16,-11,12),(18,-11,12),4.21,'Iron',24)
    m.rod((18,-11,12),(19,-11,12),3.27,'Pilot',20,2.85)
    label(m,16.44,0,-28,26,6,'Press',bolts=False)
    for y in (-13,13):
        m.rod((7,y,36),(7,y,175),1.45,'Steel')
        for z in (42,79,159):m.box((5.1,y,z),(10.7,6.4,4.75),'Iron',.27)
    m.socket('Grille',(16.41,0,-5))
    m.socket('Needle',(18.11,8,5.34))
    m.socket('Push',(16.39,0,-18))
    m.socket('UseRadio',(23.4,0,-18))
@module('RadioGrille','Решётка линии','Неподвижная решётка перед динамиком.',MOUNT,'AP')
def grille(m):ribs(m,0,0,0,32,12,n=6)
@module('RadioKey','Тангента','Ход −1,2 см вдоль X.',MOUNT,'Mechanism')
def button(m):m.box((2,0,0),(4,18,8),'Ivory',1.22,solid=True)
@module('RadioNeedle','Стрелка','Вращение вокруг X. Ход от −37 до +38 градусов.','Ось стрелки.','Mechanism',False)
def needle(m):
    m.box((0,0,5),(.17,.34,10),'Red')
    m.rod((-.13,0,0),(.26,0,0),.7,'Black',12)
@module('LatchBed','Узел блокировки','Ручная защёлка в нише КПП. Рабочая точка на фиксированном основании.',MOUNT,'AP')
def catch(m):
    m.box((4,0,0),(8,56,44),'Dark',1.02,solid=True)
    m.box((8.43,0,0),(.94,52,40),'Duct',.43)
    for s in SIGNS:
        for z in (16,-16):m.nut((9,s*23,z),r=1.23)
    for y in (-19,-8,19):
        m.box((13,y,0),(9.55,5,11),'Iron',.42)
        m.box((18,y,0),(1,4.55,9),'Blade',.22)
    m.box((9.5,14,0),(1.5,5.4,8),'Red',.21)
    label(m,9,0,13.3,32,8,'Bolt',bolts=False)
    m.socket('Slider',(12.7,0,0))
    m.socket('UseLatch',(30,1,0))
@module('LatchRod','Засов','Сдвиг вдоль Y на −11 см. Отдельная рукоятка.',MOUNT,'Mechanism')
def rod(m):
    m.rod((0,-18,0),(0,24,0),3.18,'Steel',24)
    m.rod((0,22,0),(0,25,0),3.46,'Brass',20)
    m.hull((0,3,0),(6,42,6))
    m.socket('Grip',(0,9,0))
@module('LatchKnob','Рукоять','Следует за засовом, поворачивается вокруг оси +X.',MOUNT,'Mechanism')
def grip(m):
    m.rod((0,0,0),(10,0,0),1.73,'Nickel',16)
    m.rod((10,0,2),(10,0,-12),2.58,'Red',20)
    m.rod((10,0,-12),(10,0,-14),2.72,'Brass',16)
    m.hull((9,0,-6),(6,5,16))
@module('DockBeam','Ригель площадки','Усиление поперёк приёмной и разгрузочной полосы.','Под потолком на оси приёмной.','AP')
def beam(m):
    m.box((0,0,-12),(24,580,24),'Cast',.57)
    m.box((0,0,-24),(25,578,1.6),'Duct',.33)
    for s in SIGNS:
        m.box((0,275*s,-26),(28,30,6),'Iron',.47)
        for i in SIGNS:m.nut((i*9,271*s,-29),axis=2,sign=-1)
@module('Freight','Груз смены','Пломбированный ящик с парой ремней и биркой.', 'По нижней плоскости ящика.','AP')
def freight(m):
    m.box((0,0,21),(67,48,42),'Blade',1.07,solid=True)
    m.box((0,0,43),(68,49,5),'Moss',.7)
    for z in [4,38]:m.box((0,0,z),(69,50,3),'Iron',.41)
    for s in SIGNS:
        m.box((23*s,0,23),(4,50.4,46),'Rubber',.39)
        m.box((23*s,-25.7,25),(6,2,9),'Steel',.51)
        m.box((23*s,-26.75,25),(4,.22,6),'Brass')
        label(m,s*33.55,0,23,32,11,'Tab',s)
    m.box((0,-25,21),(18,2,8),'Dark',.49)
    m.tube([(-7,-26,21),(-7,-30,21),(-5,-31,21),(5,-31,21),(7,-30,21),(7,-26,21)],.84,'Steel',12)

@module('LandingBar','Раздвижное ограждение','Ход +130 см вдоль Y под неподвижную защиту.','Центр полотна на уровне пола.','Mechanism')
def bar(m):
    for z in [51,83]:
        m.box((0,0,z),(5,127,7),'Iron',.61)
        for s in SIGNS:m.face('Stripe',(s*2.56,0,z),125,6.2,(0,s,0))
    for y in [-60,-30,0,30,60]:m.box((0,y,67),(3.25,3.25,25),'Steel',.3)
    m.hull((0,0,67),(5,127,39))
    m.socket('Retracted',(0,130,0))
@module('LandingGuide','Приёмное гнездо','Карман снизу под засовом.','Пол на оси ограждения.','AP')
def guide(m):
    m.box((0,130,46),(12,130,92),'Dark',.51,solid=True)
    m.box((-6.48,130,54),(1,123,61),'Blade',.34)
    for y in (73,120,184):
        m.box((-7.81,y,53),(2.2,4,64),'Duct',.31)
        for z in (28,78):m.nut((-9,y,z),sign=-1)
    for y in (-70,70):m.box((0,y,45),(11,11,90),'Iron',.51,solid=True)
    for z in (51,83):m.box((0,-69,z),(12,16,9),'Ochre',.48)
    m.box((0,95,95),(14,22,9),'Iron',.61)

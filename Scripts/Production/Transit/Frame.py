"""Chapter 1 shell. All interfaces are cut to exact centimetres."""
from math import pi,sin,cos
from Mesh import module
WALL='Низ осевой плоскости, длина по Y, лицевая сторона +X.'
START='На оси у пола. Привязка без дополнительного смещения.'


def link(m,d):
    for sign,tag in ((1,'B'),(-1,'A')):
        m.socket(tag,(0,sign*d/2,0),90*sign)


def straight(width):
    @module('Wall'+str(width),'Глухая стена · '+str(width),
            'Панель толщиной 20 см. Дополните стойками 20 × 20 на концах осевого пролёта.',WALL,lod=False,step=width+20)
    def build(m):
        m.box((0,0,160),(20,width,320),'Wash',solid=True)
        link(m,width)
straight(180)
straight(80)


@module('Join','Стык панелей','Заполняет узел между двумя панелями или Т-образное примыкание.',START,lod=False,step=20)
def join(m):
    m.box((0,0,160),(20,20,320),'Wash',solid=True)
    link(m,20)
    m.socket('T',(10,0,0))


@module('Corner','Угол 90°','Закрытый угловой узел. Панели примыкают со сторон +X и +Y. Защитный профиль снаружи.',START,step=20)
def corner(m):
    m.box((0,0,160),(20,20,320),'Wash',solid=True)
    m.box((-10.51,-5,113),(1.02,10,226),'Dark',.19)
    m.box((-5.51,-10.51,113),(11.02,1.02,226),'Dark',.19)
    for z in (14,84,154,212):
        m.screw(-11.02,-5,z,.91,-1)
        m.nut((-4,-11.02,z),1,.83,.74,-1)
    m.socket('A',(10,0,0))
    m.socket('B',(0,10,0),90)


@module('Portal','Стена с проёмом','Черновой проём 136 × 228. Рама, порог и створка устанавливаются раздельно.',WALL,lod=False,step=200)
def portal(m):
    for s in [-1,1]: m.box((0,s*79,114),(20,22,228),'Wash',solid=True)
    m.box((0,0,274),(20,180,92),'Wash',solid=True)
    link(m,180)
    m.socket('Trim',(0,0,0))
    m.socket('Hinge',(-12,-62.7,0))


@module('Observation','Стена со смотровым окном','Черновой просвет 144 × 144. Подоконник на 96 см, верх на 240 см. Четыре UCX оставляют настоящий просвет.',WALL,lod=False,step=200)
def observation(m):
    for s in (-1,1): m.box((0,81*s,168),(20,18,144),'Wash',solid=True)
    m.box((0,0,48),(20,180,96),'Wash',solid=True)
    m.box((0,0,280),(20,180,80),'Wash',solid=True)
    link(m,180)
    m.socket('Window',(0,0,0))


@module('WindowFrame','Переплёт окна','Двусторонняя рама с отливом, резиновыми штапиками, стальными фальцами и верхней фрамугой.',START)
def window(m):
    for s in (-1,1):
        m.box((0,s*69.5,168),(20,5,144),'Dark',.37,solid=True)
        m.box((0,0,168+s*69.5),(20,134,5),'Dark',.33,solid=True)
        for f in (-1,1):
            m.box((f*11.24,s*71.5,168),(2.48,9,156),'Dark',.42)
            m.box((f*11.24,0,168+s*71.5),(2.48,134,9),'Dark',.41)
            m.box((f*12.83,s*74.4,168),(.70,2.22,155.6),'Steel',.17)
            m.box((f*12.83,0,168+s*74.4),(.70,146.5,2.22),'Steel',.17)
            m.box((f*2.05,s*65.7,168),(2.8,2.6,134),'Rubber',.36)
            m.box((f*2.05,0,168+s*65.7),(2.8,128.8,2.6),'Rubber',.37)
            for z in [98,144,192,238]: m.screw(f*12.48,s*70.2,z,.7,f)
    for s in [-1,1]:
        m.box((s*2.05,0,211),(2.8,128.8,2.6),'Steel',.3)
        m.box((s*17.9,0,93.4),(9.20,156,3.4),'Coat',.5)
        m.box((s*21.7,0,90.1),(1.6,154,3.2),'Steel',.21)
        m.hull((s*16.25,0,93),(12.5,156,5))
        for y in [-55,55]:
            m.box((s*12.5,y,85.28),(4.9,4,12.84),'Dark',.49)
            m.rod((s*14.91,y,80),(s*20,y,91.5),1.41,'Steel',12)
    m.socket('Pane',(0,0,0))


@module('Pane','Смотровое стекло','Отдельное стекло толщиной 12 мм. Блокирует капсулу и луч взаимодействия.',START,lod=False)
def glass(m):
    m.box((0,0,168),(1.2,134,134),'Pane',.11,solid=True)


@module('Jamb','Дверная рама','После установки проём 126 × 222. С обеих сторон металлический нащельник и крепёж.',START)
def jamb(m):
    for s in [-1,1]:
        m.box((0,s*65.5,111),(20,5,222),'Iron',.29,solid=True)
        for f in [-1,1]:
            m.box((f*11.25,s*68,116),(2.5,10,232),'Dark',.34,solid=True)
            m.box((f*12.8,s*71.35,116),(.60,1.65,231.9),'Steel',.16)
            m.box((f*12.98,s*65.5,16),(.96,4.85,32),'Steel',.22)
            for z in [6,26,58,126,181,224]:
                m.screw(f*(13.46 if z<=26 else 12.50),s*66,z,.66,f)
    m.box((0,0,225),(20,136,6),'Iron',.36,solid=True)
    for s in (-1,1):
        m.box((s*11.25,0,227),(2.5,126,10),'Dark',.38,solid=True)
        m.box((s*12.8,0,230.35),(.6,126,1.65),'Steel',.18)
    m.socket('Leaf',(-12,-62.7,0))
    m.socket('Sill',(0,0,0))


@module('Sill','Рифлёный порог','Износ поперёк стыка полов. Высота 1,8 см с насечкой. Простая гладкая коллизия.',START)
def sill(m):
    m.box((0,0,.77),(29,125.8,1.54),'Steel',.58)
    m.hull((0,0,.9),(28.8,125.8,1.8))
    for i in range(-4,5):
        m.box((i*2.7,0,1.67),(.91,125.3,.26),'Nickel',.091)
    for y in (-57,57):
        for x in (-12.72,12.72):
            m.rod((x,y,1.54),(x,y,1.72),.79,'Iron',10)


@module('Leaf','Служебная створка','Дверное полотно с накладками и шарнирами. Зазор снизу 2,3 см. Открывается на +90° вглубь помещения.',
        'Ось петли на полу. В закрытом положении полотно вдоль +Y, нормаль +X.')
def door(m):
    m.box((4.1,62.6,111.95),(5.6,124.9,219.3),'Coat',.84,solid=True)
    for s in [-1,1]:
        x=4.1+s*2.8
        m.box((x+s*.27,62.6,20),(.54,119,32),'Iron',.16)
        m.box((x+s*.31,62.6,154),(.62,102,89),'Dark',.29)
        m.box((x+s*.95,62.6,154),(.66,97.5,84),'Coat',.27)
        for y in (8,117):
            for z in (7,33,97,205): m.screw(x+s*(.54 if z<90 else 0),y,z,.65,s)
        # The louvres read as a single dark patch even at the far end of the hall.
        # Keep all seven on each face. Module.box drops their small bevels in LOD1.
        for z in range(52,78,4):
            m.box((x+s*1.27,63,z),(2.54,73,1.24),'Dark',.21,s*.34,'Y')
    for z in (26,111,194):
        m.rod((0,0,z-8),(0,0,z+8),1.64,'Iron',16)
        m.rod((0,0,z-5.3),(0,0,z+5.3),1.89,'Steel',16)
        m.box((.46,4.65,z),(.58,7.4,9.7),'Steel',.16)
    m.socket('Handle',(0,110,99))
    m.socket('Plate',(8.18,62.6,134))


@module('Lever','Двусторонняя ручка','Сквозная нажимная ручка с розетками и латунными втулками. Отдельная установка на створку.',
        'Ось штока. Местная точка Handle на полотне.')
def lever(m):
    for s in [-1,1]:
        x=4.1+2.8*s
        m.box((x+.6*s,0,0),(1.2,6.5,17),'Iron',.46)
        for z in (-6.8,6.8): m.screw(x+1.2*s,0,z,.62,s)
        m.rod((x+1.2*s,0,0),(x+2.8*s,0,0),2.72,'Brass',24)
        m.rod((x+2.8*s,0,0),(x+6.2*s,0,0),1.21,'Nickel',18)
        m.rod((x+6.2*s,0,0),(x+6.2*s,-13,0),1.28,'Black',18)
        m.rod((x+6.2*s,-13,0),(x+6.2*s,-13.75,0),1.31,'Brass',18)
        m.socket('UseFront' if s>0 else 'UseBack',(x+10.5*s,-8,0),0 if s>0 else 180)


for key,z,mat,title,anchor in [('Floor',-6,'Tile','Плита пола','Центр чистого пола Z = 0.'),('Ceiling',6,'Cast','Плита потолка','Центр нижней грани. Ставить на Z = 320.')]:
    @module(key,title,'Закрытая секция 200 × 200 × 12 см. Шаг без зазора, единый масштаб облицовки.',anchor,lod=False,step=200)
    def slab(m,z=z,mat=mat):
        m.box((0,0,z),(200,200,12),mat,solid=True)
        for j,(x,y) in enumerate([(100,0),(0,100),(-100,0),(0,-100)]): m.socket('Edge'+str(j),(x,y,0),90*j)


@module('Column','Несущая колонна','Железобетон с бронированной пятой и съёмными бандажами. Высота под нижнюю грань ригеля 290 см.',START)
def column(m):
    m.box((0,0,145),(26,30,276),'Cast',.86)
    m.hull((0,0,145),(30,34,290))
    for z,h in ((4,8),(42,6),(268,4),(286,8)):
        m.box((0,0,z),(30,34,h),'Iron',.72)
        for d in (-1,1):
            for t in (-10,10): m.nut((15*d,t,z),0,1,1.18,d)
    for s in (-1,1):
        m.box((13.42*s,0,23.5),(.84,29,31),'Dark',.22)
        m.box((0,15.42*s,23.5),(25,.84,31),'Dark',.22)
    m.socket('Head',(0,0,290))


@module('Beam','Поперечная балка','Ригель на пролёт 380 см, с закладными над колоннами. Установить по низу потолка.', 'Центр верхней грани, продольная ось Y.',step=400)
def beam(m):
    m.box((0,0,-15),(32,380,30),'Cast',.58,solid=True)
    for s in (-1,1):
        for f in [-1,1]:
            m.box((f*16.46,s*168,-15),(.92,32,29.7),'Iron',.21)
            for y in [157,179]:
                for z in [-6,-24]: m.nut((f*16.92,s*y,z),0,1.58,1.37,f)
        m.socket('Seat'+('L' if s<0 else 'R'),(0,s*168,-30))


def skirting(width):
    @module('Skirt'+str(width).replace('.','_'),'Плинтус · '+str(width).replace('.',','),
            'Резиновый отбойник с металлическим кантом. Ставить после сборки панелей. Концы квадратные.',
            'Задняя грань на чистом полу, длина по Y, вынос по +X.',step=width)
    def build(m):
        m.box((1,0,5.4),(2,width,10.8),'Dark')
        m.box((1.66,0,11.38),(3.32,width,1.16),'Steel',.23)
        m.box((2.32,0,4.4),(.64,width,4.1),'Rubber',.2)
        if width>40:
            for s in (-1,1): m.screw(2,(width/2-11)*s,8.56,.53)
        link(m,width)
for size in [200,190,186.68,117,100,80,27,17,13.68]: skirting(size)

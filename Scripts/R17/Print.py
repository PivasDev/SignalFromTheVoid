"""Surface printing for physical labels, instruments and archival documents."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[2]/'Saved/R17/Textures'
atlas=Image.new('RGB',(2048,2048))
ink='#232521'
chalk='#e8d7b0'
amber='#ffc063'
sea='#1c3837'
rust='#924023'
blue='#365467'
paper='#c4af89'

def label(s,x,y,sz,fill=chalk,font='arialnb'):
    face=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',sz)
    d.text((x,y),s,fill,font=face,anchor='mm')

def tile(i,col):
    global d,img,key
    key=i
    img=Image.new('RGB',(512,256),col)
    d=ImageDraw.Draw(img)

def finish():
    atlas.paste(img,(512*(key%4),256*(key//4)))

for i in range(2):
    tile(i,amber)
    for j in range(51):
        a=math.radians(-51+j*2.04)
        def pt(r):
            return (256+math.sin(a)*r,370-math.cos(a)*r)
        col=rust if j>37 else ink
        d.line((pt(246),pt(270 if j%5==0 else 258)),col,4 if j%5==0 else 2)
        if j%5==0:
            label(str([-20,-10,-7,-5,-3,-1,0,1,2,3,5][j//5]),*pt(292),23,col)
    d.arc((10,124,502,616),219,321,ink,4)
    label(['ПРИЁМ','ЛИНИЯ'][i],256,42,30,ink)
    label('дБ',256,192,30,ink)
    d.line((256,249,170+178*i,78),ink,6)
    finish()

tile(2,'#151d1b')
for i in range(49):
    x=40+i*9
    d.line((x,194,x,136 if i%4==0 else 162),chalk,3)
for i in range(3):
    label(['84,0','84,2','84,4'][i],110+i*146,85,46,amber)
d.line((256,116,256,218),amber,5)
d.line((30,199,482,199),chalk,3)
finish()
tile(3,'#092120')
for i in range(0,512,32):
    d.line((i,0,i,255),'#285853',2)
    d.line((0,i,511,i),'#285853',2)
pts=[(x,128+math.sin(x*.12)*(16+50*math.sin(x*.038))+math.sin(x*.6)*7) for x in range(512)]
d.line(pts,'#398c79',10)
d.line(pts,'#a0ffe3',4)
label('CH  1   10ms',100,33,22,'#95eed7','consolab')
finish()
for i,(title,sub) in enumerate([
    ('Р-17','УЗЕЛ    СВЯЗИ'),('02','АРХИВ    ЛИНИЙ'),('01','ПЕРЕДАТЧИК'),
    ('ЩИТОВАЯ','А    /    Б      →'),('А','ВВОД   I     •    380 В'),('Б','ВВОД   II     •    380 В'),
    ('ВЫХОД','ПРОХОД ЗАКРЫТ'),('380 В','ОПАСНО ДЛЯ ЖИЗНИ'),
    ('Р-17','ПРИЁМОПЕРЕДАТЧИК'),('КОНТУР','ВЧ        АРУ        ТОН'),('ПУСК','ПИТАНИЕ    /    СЕТЬ'),('МГц','ГРУБО    /    ТОЧНО'),
    ('АРХИВ','ЧАСТОТА   84,4'),('01   ←','АППАРАТНАЯ'),('ТРАКТ','ВЕНТИЛЯЦИЯ  04'),('ОПЕРАТОР','ДЕЖУРНАЯ   СМЕНА')],4):
    tile(i,[sea,sea,'#41493b',sea,rust,rust,rust,'#c4903b'][i-4] if i<12 else '#2c312d')
    col=ink if i==11 else chalk
    d.rectangle((13,13,498,242),outline=col,width=3)
    label(title,256,102,min(154,704//len(title)),col)
    d.line((46,177,466,177),col,3)
    label(sub,256,206,min(31,630//len(sub)),col,'consolab')
    for x in [26,486]:
        for y in [26,230]:
            d.ellipse((x-4,y-4,x+4,y+4),ink)
    finish()
tile(20,ink)
d.ellipse((20,7,492,249),paper)
for j in range(60):
    a=j*math.pi/30
    def p(r):
        return (256+221*r*math.sin(a),128-110*r*math.cos(a))
    d.line((p(1),p(.9 if j%5 else .83)),ink,3 if j%5 else 5)
    if not j%5:
        label(str(j//5 or 12),*p(.71),24,ink,'arialbd')
d.line((p(.85),256,128),ink,2)
d.line((113,139,256,128,298,179),ink,7)
d.line((256,128,401,69),rust,3)
finish()
for i,lines in enumerate([
    ('ЖУРНАЛ  СМЕНЫ','22:10   Принял пост Р-17','22:45   01     проверка','23:09   02     нет ответа','23:12   Снова вызов.'),
    ('ПРОТОКОЛ  ЭВАКУАЦИИ','Узел Р-17     лист 1 / 2','01   Отключить тракт','02   Опечатать пульт','03   Сдать пропуск'),
    ('ЧАСТОТЫ     •    Р-17','  84,0    контроль   • • —','  84,2    резерв     ×','  84,4    архив      — • •','  84,6    авар.'),
    ('СМЕНЩИКУ','На отключённой линии','опять голоса.','Не отвечай.','                 В.'),
    ('ЛИСТ УЧЁТА','Nº  17 - 098   смена 04','ЗАЯВКА  /  12','ВЫДАНО  /  11','Пропуск не сдан'),
    ('ДЕЛО   301','ОТДЕЛ СВЯЗИ','ОБРАЗЦЫ ЗАПИСЕЙ','ХРАНИТЬ ПОСТОЯННО','АРХИВ Р-17'),
    ('КАРТА   013','Проверить канал А','Не включать при утечке','Сетевой фильтр заменён','ОТК   /   81')],21):
    tile(i,paper if i!=24 else '#dbbf79')
    for j in range(6):
        d.line((28,54+j*37,485,54+j*37),blue,1)
    label(lines[0],256,34,30,rust,'consolab')
    for idx,s in enumerate(lines[1:]):
        label(s,255,74+idx*39,27,blue if i==24 else ink,'arialbi' if i==24 else 'consola')
    if i==23:
        d.ellipse((306,166,479,272),outline='#815230',width=6)
    finish()
tile(28,paper)
for x in range(20,505,16):
    d.line((x,15,x,241),'#ae9e83')
for y in range(16,245,16):
    d.line((15,y,498,y),'#ae9e83')
for rect in [(25,105,180,236),(180,146,333,192),(333,105,478,236),(67,28,384,70),(67,70,106,105),(345,70,384,105)]:
    d.rectangle(rect,outline=blue,width=5)
label('А',120,49,30,rust)
label('Б',325,49,30,rust)
label('Р-17',103,153,32,ink)
label('02',411,153,32,ink)
label('ВВОД',236,49,23,ink)
d.line([(106,196),(87,196),(87,52),(364,52),(364,169)],rust,3)
finish()
tile(29,'#232620')
for x in range(-170,640,120):
    d.polygon(((x,0),(x+60,0),(x-55,256),(x-115,256)),'#bf873b')
finish()
tile(30,'#324037')
label('Р E Г У Л И Р О В К А',256,58,38)
label('УВЧ     ГЕТ     АРУ     НЧ     ТОН',256,161,32)
finish()
tile(31,'#51483e')
label('ВНИМАНИЕ',256,54,48)
label('ВСЕ РАЗГОВОРЫ',256,129,43)
label('ЗАПИСЫВАЮТСЯ',256,190,43)
finish()
rng=np.random.default_rng(17)
a=np.array(atlas,dtype='f')
wear=np.array(Image.fromarray(rng.normal(1,.09,(200,200)).astype('f')).resize((2048,2048)))[:,:,None]
p=rng.normal(0,1,(2048,2048,1))
a=(a*wear+p*6)*(1-.38*(p>2.05))
Image.fromarray(np.uint8(np.clip(a,0,255))).save(root/'T_Print_BC.tga')

"""Author the procedural PBR fields for CP in real centimetres. No photographs."""
from pathlib import Path
import math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[3]/'Saved/Post01'
OUT=LAB/'Maps'
OUT.mkdir(exist_ok=True)
rng=np.random.default_rng(19840427)
def grid(w,h):
    global W,H,U,V
    W,H=w,h
    U=(np.arange(W,dtype='f')[None,:]+.5)/W
    V=(np.arange(H,dtype='f')[:,None]+.5)/H

def n(dx,dy=None):
    # Correlated unit variance field with separate horizontal and vertical wavelengths.
    if dy is None: dy=dx
    a=rng.standard_normal((max(2,round(H/dy)),max(2,round(W/dx))),dtype='f')
    return np.asarray(Image.fromarray(a).resize((W,H),Image.Resampling.BICUBIC))

def noise(): return rng.standard_normal((H,W),dtype='f')
def sat(v): return np.clip(v,0.,1.)
def tint(base): return np.asarray(base,dtype='f')
def mix(a,b,f): return a+(b-a)*sat(f)[...,None]
def rgb(base,q): return tint(base)*q[...,None]
def save(name,base,h,rough,metal=0,ao=1,normal=1):
    print(name,flush=True)
    def write(key,data):
        Image.fromarray(np.clip(data,0,255).astype('uint8')).save(OUT/f'T_{name}_{key}.png',compress_level=3)
    write('BC',base)
    dy,dx=np.gradient(h)
    scale=127.45/np.sqrt(1+(dx*dx+dy*dy)*normal**2)
    write('N', np.stack([127.5-normal*dx*scale,127.5-normal*dy*scale,127.5+scale],2))
    write('ORM',np.stack(np.broadcast_arrays(ao,rough,metal,np.zeros_like(h))[:3],2)*255)

def wall():
    grid(4096,2048)
    x,z=U*600,320-V*320
    grain=noise()
    sand=n(2.3)
    dent=n(9)+.55*sand+.24*grain
    clusters=n(38)+.6*n(15)+.38*dent
    cap=320-z
    # Seepage follows gravity below the service run. A secondary, older paint layer wears through.
    moist=sat(1.1-(cap/62)+.26*n(200,52)+.25*n(21,172)+.19*clusters)
    salt=sat(.95-z/41+.24*n(135,38)+.16*n(14,68)+.19*clusters)
    stain=sat(.74*n(6,95)+.35*n(28,260)+.2*dent-.46)
    pores=sat((-sand-.29*grain-1.58)*2)
    corners=sat(1-np.minimum(abs(x-200),np.minimum(abs(x-425),abs(x-20)))/21)
    edge_damage=sat(.94-z/54+.35*n(81,38)+.32*corners)
    chip=sat((clusters+1.86*edge_damage+1.32*moist+.38*corners-2.76)*6)
    paint=sat((115-z)*8+dent*.72)
    stripes=sat((.91-np.minimum(abs(z-106),abs(z-113)))*8+.62*dent)
    joint=np.minimum(np.abs((x+6)%150-75),abs(z-244))
    seam=sat((.25-joint)*5+dent*.55)
    scuff=sat((n(45,1.4)+.45*grain-1.62)*3)*sat(1-abs(z-83)/17)
    roller=n(17,115)
    q=1+.03*grain+.034*sand+.026*dent+.056*n(96)+.038*roller+.025*n(380)+.013*n(5,85)
    base=mix(rgb([192,184,164],q),rgb([84,94,73],q),paint)
    base=mix(base,tint([201,180,131]),stripes*.92)
    base=mix(base,rgb([168,152,123],q),chip)
    base=mix(base,tint([76,55,36]),(.31*stain+.19)*moist+salt*.14+.11*scuff)
    base*=np.clip(1-.16*seam-.14*pores-.13*stain*salt-.19*scuff-.3*salt-.26*moist,.32,1.08)[...,None]
    h=.12*grain+.32*sand+.22*dent+.09*roller-.73*pores-.42*seam-1.16*chip+.08*stripes
    rough=.81-.44*paint+.042*dent+.055*clusters+.03*roller+.23*chip+.09*salt-.14*moist
    save('Plaster',base,h,sat(rough),ao=1-.46*pores-.2*seam-.2*chip,normal=.47)

def paving():
    grid(2048,2048)
    x,y=600*U,600*V
    grit=noise()
    s=n(2.5)
    big=n(48)
    wear=n(13)
    def cell():
        return rng.standard_normal((30,30),dtype='f')[(y/20).astype(int),(x/20).astype(int)]
    d=np.minimum(abs((x+10)%20-10),abs((y+10)%20-10))+.07*s+.02*grit
    edge=sat((.68-d)*2.4)
    join=sat((.35-d)*4)
    flaw=sat((s+.44*grit-1.46)*3)
    crack=edge*sat(1.6*wear+.53*grit-.8)
    path=sat(1.18-abs(y-300)/138+.21*big+.08*wear)
    curb=sat(1-np.minimum(np.minimum(x,600-x),np.minimum(y,600-y))/50+.17*big)
    puddle=sat((big*.54+.3*wear+.2*s+.5*n(110)-.3)*1.7)
    tracks=np.exp(-((abs(y-296-9*np.sin(x*.01))-32)/2.4)**2)*sat(.5+.4*wear)
    stripe=sat((4.1-abs(y-95)) * 9 + s)*sat((x-26)*3)*sat((413-x)*3)
    stripe+=sat((3-abs(x-412))*6+s)*sat((y-95)*8)*sat((163-y)*6)
    stripe*=sat((s*.65+grit*.55+.66*wear+big*.22+.71)*3)
    q=.97+.06*cell()+.051*big+.035*wear+.065*grit+.038*s+.09*flaw+.025*n(85,1)
    base=rgb([89,83,74],q)
    chroma=cell()*.32
    base[:,:,0]+=chroma*4
    base[:,:,2]-=chroma*5
    base=mix(base,tint([194,143,58]),stripe*.92)
    base=mix(base,rgb([48,43,37],1+.17*grit),join)
    base*=(1-.32*curb-.126*puddle-.25*tracks-.2*crack)[...,None]
    h=.038*grit+.054*s+.09*wear+.31*big+.13*cell()-.65*edge-.49*join-.59*crack+.06*stripe
    rough=.36+.044*cell()+.038*s+.022*wear-.126*puddle-.094*path+.29*edge+.12*curb+.04*tracks
    save('Traffic',base,h,np.clip(rough,.12,.89),ao=1-.46*join-.21*crack,normal=.65)

def materials():
    grid(1024,1024)
    g=noise()
    pores=sat((-n(2)-.34*g-1.39)*2)
    joint=sat(1-abs((U+.125)%.25-.125)*450)
    q=1+.07*g+.048*n(5)+.07*n(56)+.06*n(6,95)-.28*pores-.23*joint
    save('Slab',rgb([128,122,111],q),.15*g+.28*n(3)-.7*pores-.9*joint,.78+.07*n(14))
    waves=U*450+1.8*n(6,158)+n(120,88)*3
    q=1+.056*g+.088*n(6,176)+.068*n(94,57)+.05*np.sin(waves)+.032*np.sin(1.5*waves)
    fade=sat(np.minimum(np.minimum(U,1-U),np.minimum(V,1-V))/.041)
    q=1+(q-1)*(.2+.8*fade)
    save('Oak',rgb([107,73,46],q),.08*g+.12*n(5,90),.305+.06*n(26)+.055*n(4,78))
    grid(512,512)
    for name,color,rough,metal in [
       ('Iron',[62,67,65],.37,.34),('Steel',[159,153,139],.34,.80),('Nickel',[194,184,159],.26,.87),
       ('Rubber',[29,30,28],.60,.03),('Bakelite',[34,29,26],.245,.04),('Ivory',[182,174,143],.37,.08),
       ('Oxblood',[135,42,27],.32,.12),('Olive',[78,87,75],.35,.2),('Cream',[207,183,126],.47,.05),
       ('Verde',[99,118,104],.38,.12),('Rust',[97,61,40],.58,.45),('Brass',[185,126,60],.32,.71),
       ('Raceway',[101,108,106],.435,.6),('Paper',[215,199,154],.69,.0)]:
        g=noise()
        s=n(2)
        scale=n(19)
        scratch=sat((n(45,1.05)+.37*g-1.76)*2)
        pitting=sat((n(4)+.48*g+.62*scale-2.62)*4)
        gloss=name in ['Bakelite','Nickel']
        m=1+.055*g+.036*s+.051*scale+.043*n(72)+.28*scratch
        if metal>.45: m+=n(1,27)*.045+n(7)*.048
        base=rgb(color,m)
        if metal>.1: base=mix(base,tint([87,47,23]),pitting*.87)
        h=.045*g+.04*s-.075*scratch-.38*pitting
        r=rough+.048*scale+.034*n(11,65)+.028*g+.088*scratch+.21*pitting
        save(name,base,h,np.clip(r,.105,.87),metal*(1-pitting*.75),normal=.5 if gloss else 1.)

def glass():
    grid(1024,1024)
    edge=sat(1-np.minimum(np.minimum(U,1-U),np.minimum(V,1-V))*12)
    haze=n(65)*.14+n(16)*.09+n(3,82)*.078+noise()*.051
    marks=Image.new('L',(W,H))
    pen=ImageDraw.Draw(marks)
    for _ in range(840):
        x,y=rng.uniform(0,1024,2)
        length=3+rng.exponential(16)
        a=rng.random()*2*math.pi
        pen.line((x,y,x+length*math.cos(a),y+length*math.sin(a)),int(rng.integers(36,169)),1)
    scratches=np.asarray(marks,dtype='f')/255
    dirt=sat(.07+.32*edge+haze*.34+scratches+.12*sat(n(3)+n(9)-1.73))
    save('Haze',rgb([117,126,116],.87+haze+.24*edge),haze*.1+scratches*.3,.115+.4*dirt,ao=dirt)

def font(px,mono=False):
    return ImageFont.truetype('C:/Windows/Fonts/DejaVu'+('SansMono' if mono else 'SansCondensed')+'-Bold.ttf',px)

def panel():
    grid(1024,1024)
    x,z=U*29,V*33
    g=noise()
    b=n(5)
    q=n(25)
    edge=np.minimum(np.minimum(x,29-x),np.minimum(z,33-z))
    edge=sat(1-edge/1.57)
    rust=sat((.67*q+.69*b+.48*n(2.5)+.31*g+edge*2.06+V**6*.5-2.47)*4)
    green=rgb([114,128,104],1+.045*g+.035*b+.038*n(85)+.033*q-.25*edge)
    base=mix(green,rgb([103,58,28],1+.17*g+.14*b),rust)
    mask=Image.new('L',(W,H))
    d=ImageDraw.Draw(mask)
    def mark(u,v,text,sz):
        d.text((u*W/29,v*H/33),text,fill=255,font=font(sz,True),anchor='mm')
    for i in range(41):
        a=math.radians(i*6-120)
        def pos(r): return (W*(16.1+r*math.sin(a))/29,H*(22.5-r*math.cos(a))/33)
        d.line([pos(2.52),pos(3.15 if i%4 else 3.45)],255,3 if i%4 else 5)
        if not i%4:
            d.text(pos(4.27),str(i//4),fill=255,font=font(32,True),anchor='mm')
    mark(24,25.95,'ВЫЗОВ',26)
    mark(17.45,15.35,'ЛИНИЯ',23)
    decal=np.asarray(mask,dtype='f')/255
    base=mix(base,tint([241,217,156]),decal*(1-rust))
    save('Call',base,.09*g+.075*b-.95*rust+.07*decal,np.clip(.345+.047*q+.048*n(120)+.03*g+.27*rust,.18,.8),.13+.24*rust)

def atlas():
    grid(2048,2048)
    img=Image.new('RGB',(W,H),'#655d4d')
    d=ImageDraw.Draw(img)
    areas={}
    left=top=0
    paper='#cdbf9c'
    ink='#302d25'
    white='#dfd5b2'
    green='#243833'
    red='#812f21'
    def block(key,x,y,w,h,color):
        nonlocal left,top
        left,top=x,y
        areas[key]=(x+3,y+3,w-6,h-6)
        d.rectangle((x,y,x+w-1,y+h-1),fill=color)
    def text(x,y,sz,t,col=ink,mono=False):
        d.text((left+x,top+y),t,fill=col,font=font(sz,mono),anchor='mm')
    def line(x,y,a,b,col=ink,k=2):
        d.line((left+x,top+y,left+a,top+b),fill=col,width=k)
    def border(w,h,m=13,col=ink):
        d.rectangle((left+m,top+m,left+w-m,top+h-m),outline=col,width=4)
    block('Post',0,0,1024,272,green)
    border(1024,272,14,white)
    text(170,130,211,'01',white)
    line(320,42,320,227,white,4)
    text(670,103,82,'ПРОХОДНАЯ',white)
    text(671,188,49,'СЛУЖБА РЕЖИМА',white,True)
    block('Restricted',1024,0,1024,272,paper)
    border(1024,272,14,red)
    text(512,86,97,'ПРОХОД ТОЛЬКО',red)
    text(512,187,95,'ПО ПРОПУСКАМ',red)
    block('Plate',0,272,768,174,'#a69c85')
    border(768,174)
    text(383,89,93,'№ 4278-В',ink,True)
    block('Route',768,272,768,174,green)
    border(768,174,13,white)
    text(384,87,83,'СЕКТОР  Б   →',white)
    block('Tag',1536,272,512,174,paper)
    text(256,89,119,'КП-01',ink,True)
    for i,title in enumerate(['ЖУРНАЛ   УЧЁТА','ГРАФИК   СМЕН','НАРЯД   № 041','ПАМЯТКА']):
        block('Form'+str(i),i*512,446,512,704,[paper,'#c6c4ab','#d6ceb2','#c8b78a'][i])
        text(256,63,42,title,red if i in (1,3) else ink)
        text(255,115,20,'ОТДЕЛ   ВНУТРЕННЕГО   КОНТРОЛЯ',ink,True)
        for j in range(17):
            h=159+j*28
            line(29,h,478,h,'#67604a',2)
            if j<15-i:
                text(95,h+14,19,'%02d:%02d'%((j+7)%24,(19+j*18)%60),ink,True)
                for k in range(3):
                    off=165+k*102
                    for p in range(6):
                        line(off+p*10,h+int(rng.integers(8,18)),off+p*10+int(rng.integers(8,26)),h+int(rng.integers(8,24)),'#37424b',2)
        for col in (29,153,256,359,478):
            line(col,159,col,607,'#67604a')
        d.ellipse((left+342,top+506,left+461,top+624),outline='#61556d',width=4)
        d.ellipse((left+349,top+513,left+454,top+618),outline='#61556d',width=2)
        text(399,568,26,'ОТК','#61556d')
        text(105,655,20,'ФОРМА  01-В')
    block('Clock',0,1150,664,664,'#c3b895')
    for i in range(60):
        a=i*math.pi/30
        def point(r): return (332+math.sin(a)*r,332-math.cos(a)*r)
        line(*point(261 if i%5==0 else 287),*point(304),ink,9 if i%5==0 else 3)
        if not i%5: text(*point(213),72,str(i//5 or 12))
    text(332,238,21,'КВАРЦ')
    block('Fire',664,1150,384,574,paper)
    border(384,574,11,red)
    text(192,78,79,'ОУ-5',red)
    text(192,153,30,'ОГНЕТУШИТЕЛЬ')
    for y in range(192,470,16):
        line(55,y,300+rng.integers(-30,20),y,ink,5)
    text(190,511,24,'ПРОВЕРЕН   09 / 93')
    block('Safety',1048,1150,488,574,red)
    border(488,574,14,white)
    d.rounded_rectangle([left+171,top+196,left+315,top+487],radius=36,fill=white)
    line(244,115,244,220,white,35)
    line(210,119,333,82,white,24)
    line(169,141,334,141,white,22)
    line(163,145,90,217,white,15)
    line(90,211,90,354,white,15)
    line(90,302,90,396,white,52)
    block('Number',1536,1150,512,574,'#b6b09d')
    text(256,284,369,'01',green)
    block('Office',0,1814,768,234,'#392e22')
    border(768,234,15,white)
    text(384,118,89,'ДЕЖУРНЫЙ',white)
    block('Dial',768,1814,768,234,'#252825')
    text(384,116,123,'ЛУЧ   12',white,True)
    block('ID',1536,1724,512,324,paper)
    border(512,324,13,red)
    text(256,77,57,'ПРОПУСК',red)
    text(317,183,33,'№ 0107',ink,True)
    d.rectangle((left+44,top+128,left+173,top+277),fill='#524b3c')
    d.ellipse((left+79,top+147,left+135,top+221),fill=paper)
    d.ellipse((left+57,top+215,left+156,top+268),fill=paper)
    line(210,253,449,253,ink,3)
    g=noise()
    a=np.asarray(img,dtype='f')*(1+.044*g+.053*n(34)+.032*n(6))[...,None]
    save('Print',a,.05*g,.54+.07*n(15))
    (OUT/'UV.json').write_text(json.dumps(areas))
    grid(1024,768)
    im=Image.new('RGB',(W,H),'#021b14')
    d=ImageDraw.Draw(im)
    for x in range(0,W,64): d.line([x,0,x,H],fill='#0b3624',width=2)
    for y in range(0,H,64): d.line([0,y,W,y],fill='#0b3624',width=2)
    d.text((54,61),'CH 01   /   36.40  MHz',font=font(43,True),fill='#71f598')
    d.text((54,641),'RX    2 mV           50 ms',font=font(39,True),fill='#51b47d')
    p=[]
    for x in range(25,1001):
        value=379+5*math.sin(x/21)+3*math.sin(x/9)
        for c in (232,565,898):
            value+=158*math.sin((x-c)*.089)*math.exp(-((x-c)/34)**2)
            value-=36*math.exp(-((x-c-108)/30)**2)
        p.append((x,value))
    for weight,color in [(16,'#115437'),(8,'#40a462'),(4,'#acffae')]:
        d.line(p,color,width=weight)
    a=np.asarray(im,dtype='f')*(1-.31*((U*2-1)**2+(V*2-1)**2)+.04*noise()+.13*np.sin(V*H*math.pi/2))[...,None]
    save('Scope',a,.006*noise(),.23+noise()*.01)

if __name__=='__main__':
    wall()
    paving()
    materials()
    panel()
    atlas()
    glass()

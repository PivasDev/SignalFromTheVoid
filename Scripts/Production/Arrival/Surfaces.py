"""Original, deterministic shop-floor materials. World markings are separate from localised words."""
from Run import LAB, ROOT, write
from PIL import Image, ImageDraw
import numpy as np
import cv2, math
OUT=LAB/'Textures'
OUT.mkdir(exist_ok=True)
rng=np.random.default_rng(8026)
fields={}
faces={}
def field(name,span,bc,rough,metal,h,depth=.9,ao=1):
    n=len(bc)
    def pixels(a): return np.clip(np.rint(a),0,255).astype('uint8')
    def stack(*a): return np.stack(np.broadcast_arrays(*a),-1)
    dx,dy=[(np.roll(h,1,i)-np.roll(h,-1,i))*depth for i in [1,0]]
    normal=stack(dx,dy,1.)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    maps={'BC':bc,'ORM':stack(np.broadcast_to(ao,h.shape)*255,rough,metal),'N':(normal+1)*127.5}
    for s,m in maps.items(): Image.fromarray(pixels(m)).save(OUT/f'T_{name}_{s}.png')
    fields[name]=dict(span=span,maps={s:dict(px=[n,n]) for s in maps})
def noise(n,r):
    return cv2.resize(rng.standard_normal((r,r)).astype('float32'),(n,n),interpolation=cv2.INTER_CUBIC)
def scars(n,count):
    s=np.zeros((n,n),np.float32)
    for _ in range(count):
        x,y=rng.integers(0,n,2)
        cv2.line(s,(x,y),(x+int(rng.normal()*n*.039),y+int(rng.normal()*n*.009)),float(rng.uniform(.1,1.)),int(rng.choice([1,1,2])))
    return s
def deck():
    n=1024
    y,x=np.mgrid[:n,:n].astype('float32')
    p=n/16
    dx,dy=x%p-p/2,y%p-p/2
    dy*=1-2*((x//p+y//p)%2)
    f=np.abs(dx+dy)/11+np.abs(dx-dy)/49
    ridges=np.clip(3.1*(1-f),0,1)
    grime=noise(n,12)*5+noise(n,61)*3+noise(n,n)*4
    damage=scars(n,1400)
    bc=67+grime+38*ridges+15*damage-14*np.exp(-abs(f-1.1)*7)
    field('Tread',80,bc[:,:,None]*[.96,1.,1.01],161-52*ridges+grime,98+74*ridges,
          2.3*ridges+.006*grime-.21*damage,.87,.94-.14*np.exp(-abs(f-1)*8))
def stains():
    # R brushed steel bloom, G scuffs along a rail, B paired trolley arcs
    n=1024
    y,x=np.mgrid[:n,:n].astype('float32')/n-.5
    g=noise(n,17)*.09+noise(n,158)*.085+noise(n,n)*.13
    r=np.hypot(x,y)
    flecks=scars(n,1600)
    a=(np.clip((.46-r)*4,0,1)*(.44+g+.73*flecks)+.25*np.exp(-((r-.28)*48)**2))
    b=np.clip((.48-abs(x))*6,0,1)*np.exp(-(y*5)**2)*(.44+g+flecks)
    r=np.hypot(x+.46,y-.47)
    c=sum(np.exp(-((r-w)*85)**2) for w in (.59,.79))*(.7+g*1.6)
    c*=np.clip((x+.45)*12,0,1)*np.clip((.47-y)*8,0,1)
    Image.fromarray(np.clip(np.stack([a,b,c],2)*255,0,255).astype('uint8')).save(OUT/'T_Contact_M.png')
    fields['Contact']=dict(span=64,maps={'M':dict(px=[n,n])})
def legends():
    n=2048
    im=Image.new('RGB',(n,n),(38,43,39))
    d=ImageDraw.Draw(im)
    paper='#dbcead'
    dark='#20342f'
    cream='#cec39f'
    red='#8e3323'
    def plate(key,x,y,w,h,c=dark,edge=cream):
        faces[key]=(x+3,y+3,w-6,h-6)
        d.rectangle((x,y,x+w-1,y+h-1),fill=c)
        if edge: d.rounded_rectangle((x+10,y+10,x+w-11,y+h-11),radius=10,outline=edge,width=4)
    plate('Check',0,0,1184,224)
    d.line((252,20,252,204),cream,4)
    plate('Lift',1184,0,864,224,'#23302e')
    plate('Home',0,224,1184,192,'#232e2b')
    plate('Dispatch',1184,224,864,192,red)
    plate('Rules',0,416,896,640,'#292e2c')
    d.rectangle((14,430,881,555),red)
    for v in (690,806,936): d.line((40,v,856,v),'#827960',2)
    plate('Data',896,416,704,388,'#262d2c')
    for v in (550,640,712): d.line((922,v,1572,v),'#787665',2)
    plate('Stop',1600,416,448,128,red)
    plate('Go',1600,544,448,128)
    plate('Call',1600,672,448,128)
    plate('Floor',896,804,704,252,'#1c2928')
    plate('Press',1600,804,448,128)
    plate('Bolt',1600,932,448,128,'#4d3626')
    plate('Duty',0,1056,1152,188)
    plate('Warning',1152,1060,896,184,red)
    plate('Sheet',0,1248,424,616,paper,'#6c5c46')
    for j in range(19):
        y=1366+23*j
        d.line((33,y,391,y),'#766957',1)
        for i in range(3):
            x=38+125*i
            d.line((x-7,y-23,x-7,y),'#766957',1)
            if j<15 and rng.random()>.16:
                for t in range(int(rng.integers(3,9))):
                    q=int(x+rng.integers(0,70))
                    d.line((q,y-11,q+12,y-int(rng.integers(7,17))),'#474b50',2)
    d.rectangle((33,1286,227,1307),'#5a5141')
    d.ellipse((263,1706,363,1806),outline=red,width=3)
    d.ellipse((272,1715,354,1797),outline=red,width=2)
    plate('Dial',424,1248,414,328,paper,'#342d21')
    for i in range(51):
        a=(i-25)*.032
        def t(r): return 632+math.sin(a)*r,1537-math.cos(a)*r
        d.line([t(245),t(210 if i%5==0 else 226)],red if i>=40 else '#271e18',4 if i%5==0 else 2)
    plate('Stripe',840,1248,1208,136,'#302d24',None)
    for i in range(850,1900,140):
        d.polygon([(i,1378),(i+68,1378),(i+155,1255),(i+87,1255)],'#d5983c')
    plate('Badge',840,1384,1208,244,'#323937')
    plate('Tab',424,1628,592,176,'#282d2b')
    plate('Push',1016,1628,488,176,red)
    plate('Line',1504,1628,544,176)
    plate('Service',424,1804,1624,240,'#263531')
    g=noise(n,53)*3+noise(n,600)*2+noise(n,n)*3
    scr=scars(n,1350)
    base=np.asarray(im,dtype='float32')+g[:,:,None]
    base+=(np.array([137,128,104])-base)*scr[:,:,None]*.7
    field('Legend',128,base,122+g+scr*40,26+scr*113,.004*g-.19*scr,.57)
    write(OUT/'Faces.json',faces)
if __name__=='__main__':
    deck()
    stains()
    legends()
    write(OUT/'Surfaces.json',fields)

"""Original periodic PBR fields, DirectX tangent normals and directional decal masks.
Run in the art venv, outside Blender and Unreal. All spans in cm.
"""
from pathlib import Path
import hashlib
import json
from math import sin, cos, pi
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[3] / 'Saved/Transit01/Textures'
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(19900408)
catalog = {}
cv2.setNumThreads(1)


def field(size):
    global w, h, u, v, x, y
    w, h = (size, size) if type(size) is int else size
    x, y = np.meshgrid(np.arange(w, dtype='f')+.5, np.arange(h, dtype='f')+.5)
    u, v = x/w, y/h


def n(s, t=None):
    a, b = max(2, round(w/s)), max(2, round(h/(t or s)))
    lattice = rng.standard_normal((b, a), dtype='f')
    return cv2.remap(lattice, u*a, v*b, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)


def noise():
    return rng.standard_normal((h,w), dtype='f')


def sat(f):
    return np.clip(f, 0, 1)


def col(rgb, q):
    return np.asarray(rgb, 'f') * np.asarray(q, 'f')[...,None]


def mix(a,b,f):
    return a + (np.asarray(b,'f')-a)*sat(f)[...,None]


def write(name, a):
    a = np.rint(np.clip(a,0,255)).astype('uint8')
    assert a.shape == (h,w,3)
    path = OUT/('T_'+name+'.png')
    Image.fromarray(a).save(path, compress_level=6)
    return dict(px=[w,h], sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                mean=np.round(a.mean((0,1))/255,4).tolist())


def normal(z):
    dx = (np.roll(z,1,1)-np.roll(z,-1,1))*.5
    dy = (np.roll(z,1,0)-np.roll(z,-1,0))*.5
    s = 127.5/np.sqrt(1+dx**2+dy**2)
    return np.stack([127.5+dx*s,127.5+dy*s,127.5+s],2)


def pbr(name, span, bc, z, rough, metal=0, ao=1, masks=None):
    print('Surface',name,span,flush=True)
    arr = np.stack(np.broadcast_arrays(ao,rough,metal,z)[:3],2)
    data = dict(BC=write(name+'_BC',bc), N=write(name+'_N',normal(z)),
                ORM=write(name+'_ORM',arr*255))
    if masks is not None:
        data['M']=write(name+'_M',np.stack(np.broadcast_arrays(*masks),2)*255)
    catalog[name]=dict(span=span, maps=data)


def mineral():
    field(1024)
    grit, sand, lump = noise(), n(2.3), n(7)
    pores = sat((-sand-.44*grit-1.53)*3.3)
    roller = .54*n(9,112)+.4*n(21,174)+.12*n(4,41)
    z = 320*(1-v)
    d = np.minimum(abs(z-106),abs(z-113))
    fuzz = grit*.10+sand*.13+lump*.14
    lower = sat((115.1-z)*5+fuzz)
    stripe = sat((1.04-d)*6+fuzz)
    base = 1+.045*grit+.045*sand+.027*lump+.026*n(71)+.044*roller-.13*pores
    dirt = sat(1-z/46 +.15*lump+.1*n(70))
    damp = sat(1-(320-z)/57+.10*lump+.09*roller)
    rub = sat((n(38,1.15)+.31*grit-1.4)*2)*sat(1-abs(z-81)/14)
    bc = mix(col([197,190,171],base),col([85,101,80],base), lower)
    bc = mix(bc,col([208,187,134],base),.93*stripe)
    bc *= (1-.21*dirt-.18*damp-.09*rub)[...,None]
    zmap = .065*grit+.122*sand+.11*lump+.05*roller-.28*pores+.105*stripe-.13*rub
    rough = .807-.405*lower+.06*lump+.034*roller+.062*sand+.19*dirt+.085*rub
    pbr('Wash',320,bc,zmap,sat(rough),ao=1-.31*pores,
        masks=(lower,sat(.85*dirt+.26*lower+.08*rub),sat(.75*damp+.48*dirt+.16*lower)))
    # Form boards, old shutter lines, pits and efflorescence.
    s = n(4)
    veins = n(7,92)
    pit = sat((-s-.65*sand-.43*grit-1.9)*3)
    seam = sat(1.3-np.abs((x+128)%256-128)*.96+.33*sand)
    stone = sat(n(13)+n(3)*.44-1.7)
    aggregate = 1+.064*grit+.058*lump+.038*s+.054*n(62)+.046*veins+.07*stone
    aggregate *= 1-.29*pit-.17*seam-.16*pores
    pbr('Cast',200,col([140,134,122],aggregate),.13*grit+.19*s+.11*lump-.65*pit-.40*pores-.43*seam,
        .76+.062*veins+.042*s+.046*lump,ao=1-.32*pores-.24*seam-.35*pit)


def porcelain():
    field(1024)
    g,s,a,b=noise(),n(2),n(14),n(47)
    def tiles():
        return rng.standard_normal((10,10),dtype='f')[(v*10).astype(int),(u*10).astype(int)]
    xx,yy=u*200,v*200
    d = np.minimum(np.abs((xx+10)%20-10),np.abs((yy+10)%20-10))
    d += .045*s+.023*g
    edge = sat((.68-d)*2.4)
    grout = sat((.29-d)*6)
    crack = edge*sat(1.47*a+.56*g+.31*s-1.45)
    tone, hue = tiles(), tiles()
    freckles = sat(1.55*s+.53*g-1.6)
    q = 1+.064*tone+.028*b+.034*a+.066*g+.052*s+.078*freckles+.014*n(47,1.35)
    bc = col([97,91,81],q)
    bc[:,:,0] += 2.7*hue
    bc[:,:,2] -= 3.75*hue
    bc = mix(bc,col([53,49,42],1+.12*g),grout)
    bc *= (1-.2*crack)[...,None]
    z = .036*g+.041*s+.084*a+.22*b+.19*tone-.62*edge-.67*grout-.54*crack
    pbr('Tile',200,bc,z,.358+.033*tone+.028*s+.032*a+.26*edge+.09*crack,
        ao=1-.46*grout-.32*crack)


def metals():
    for name, span, color, rough, metal, amp in [
        ('Steel',88,[164,162,153],.346,.95,1.0),
        ('Coat',83,[183,179,161],.321,0,.72),
        ('Rubber',37,[38,39,36],.694,0,.4),
        ('Resin',32,[175,164,139],.282,0,.36),
        ('Cord',43,[56,56,54],.399,0,.28)]:
        field(1024 if name in ('Steel','Coat') else 512)
        g, sand, medium = noise(), n(2.1), n(17)
        scratch = sat((n(63,1.15)+.32*g+.21*medium-1.82)*2.6)
        grit = sat((n(4)+.42*sand+.66*medium+.3*g-2.26)*3.2)
        ripple = n(1.6,48)
        q = 1+.045*g+.032*sand+.044*medium+.03*n(69)+.21*scratch*amp
        if name=='Steel': q+=.072*ripple+.077*n(8)
        if name=='Cord': q+=.023*ripple+.032*np.sin(y*2*pi/32)
        bc = col(color,q)
        if name=='Steel':
            bc=mix(bc,col([95,56,32],1+.13*g),grit*.93)
        if name=='Coat':
            bc=mix(bc,col([103,62,39],1+.09*g),grit*.72)
        z = (.058*g+.048*sand-.104*scratch-.38*grit+.051*ripple)*amp
        r = rough+.053*medium+.026*ripple+.027*g+.067*scratch+.27*grit*amp
        pbr(name,span,bc,z,np.clip(r,.125,.91),metal*(1-.93*grit),1-.19*grit)
    field(1024)
    g, s, haze=noise(), n(5,84), n(28)
    edge=sat(1-np.minimum.reduce([u,v,1-u,1-v])*9)
    streaks=sat(n(2.6,54)*.7+.31*haze-.59)
    scuff=sat(n(29,1.6)+.42*g-1.68)*sat(.74+.54*haze)
    smudge=sat(.046+.29*edge+.08*s+.025*g+.07*haze+.12*streaks+.23*scuff)
    pbr('Pane',140,col([137,149,136],.93+.079*s+.13*edge),.017*g+.032*s+.078*scuff,
        .106+.28*smudge,ao=1-.13*edge,masks=(smudge,edge,scuff))


def details():
    field(512)
    g=noise()
    p=sat(n(2.3)+.5*g-1.6)
    z=.084*g+.14*n(2.8)-.34*p+.09*n(9)
    catalog['Pores']=dict(span=20,maps={'N':write('Pores_N',normal(z))})
    field(1024)
    # R eroded edges / G gravity / B water. Macro period and panel length are coprime.
    g,s,stain=noise(),n(2.1),n(38)
    oxidation=sat(.5+.19*n(9)+.19*stain+.099*s+.045*g)
    streak=sat(.35+.209*n(5,61)+.154*n(17,146)+.082*n(1.8,23)+.056*s)
    puddle=sat(.36+.34*n(88)+.19*n(17)+.064*n(4)+.021*g)
    catalog['Aging']=dict(span=997,maps={'M':write('Aging_M',np.stack([oxidation,streak,puddle],2)*255)})
    field(1024)
    # A wall patch, a bifurcated seep and a broken edge. The outside is exactly transparent.
    fade=sat(1.02-np.maximum(abs(u-.5),abs(v-.5))*2.16)
    g,s,b=noise(),n(4),n(31)
    sx = u-.5-.033*n(94)-.015*b
    core = sat(1-abs(sx)*3.4)
    decay = sat(1.24-1.43*v+.15*n(11,91)+.079*s)
    runs = sat(1.37*core+.57*n(5,108)+.21*n(32,180)+.125*b+.055*g-.51)
    rust = sat((runs*decay*1.2+.23*s+.079*g)*sat(fade*5)) * sat(fade*9)
    stain=sat((.24*n(114)+.15*b+.07*s+.03*g+1.42*fade-.46)*2.7) * sat(fade*7)
    knocks=sat((.37*b+.49*n(13,9)+.31*s+.105*g+.91*fade-1.21)*4.7)*sat(fade*8)
    catalog['Leak']=dict(span=170,maps={'M':write('Leak_M',np.stack([rust,stain,knocks],2)*255)})
    # Floor: fractured ochre lane, twin wheel tracks, diamond-and-arrow industrial stencil.
    cross = abs(v-.5)
    local = sat(1.1-.79*n(15)-.56*n(3.3)-.22*g-.36*b)
    lane = sat((.022-cross)*111+g*.15)*local*sat(np.minimum(u,1-u)*41-.54)
    track = sat(1-abs(cross-.217+.007*np.sin(11*u))/.023+.33*s+.19*g)
    track *= sat(np.minimum(u,1-u)*11-1)*sat(.41+.3*b+.09*g)*sat(.29-cross)*10
    shape=Image.new('L',(w,h))
    pen=ImageDraw.Draw(shape)
    pen.polygon([(97,449),(604,449),(604,294),(949,512),(604,730),(604,575),(97,575)],255)
    arrow=np.asarray(shape,'f')/255*local
    catalog['Lane']=dict(span=200,maps={'M':write('Lane_M',np.stack([lane,sat(track),arrow],2)*255)})


if __name__=='__main__':
    mineral()
    porcelain()
    metals()
    details()
    from Stamps import markings
    plate = markings()
    field(2048)
    g=noise()
    wear=sat(.66*n(5)+.18*g+.36*n(33)-1.53)
    base=plate*(1+.037*g+.029*n(3)+.035*n(27)-.23*wear)[...,None]
    pbr('Index',128,base,.033*g-.19*wear,.41+.065*n(17)+.12*wear,ao=1-.2*wear)
    (OUT/'Surfaces.json').write_text(json.dumps(catalog,indent=2),encoding='utf8')

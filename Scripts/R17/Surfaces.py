"""Generate physical surface sources (sRGB base colour, DirectX tangent normal, linear ORM)."""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image, ImageDraw
import random

ROOT=Path(__file__).resolve().parents[2]/'Saved/R17/Textures'
ROOT.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(1784)
random.seed(17)
N=1024
Y,X=np.mgrid[0:N,0:N].astype('f')/N

def noise(w,h=None):
    h=h or w
    src=rng.standard_normal((h,w)).astype('f')
    return map_coordinates(src,[Y*h,X*w],order=3,mode='grid-wrap')

def sat(x):
    return np.clip(x,0.,1.)

def texture(name, rgb):
    pixels=np.array(np.clip(rgb,0,255),dtype=np.uint8)
    Image.fromarray(pixels).save(ROOT/("T_"+name+".tga"))

def tri(x):
    return x[...,None]

def marks(n, length):
    im=Image.new("L",(N,N))
    d=ImageDraw.Draw(im)
    for i in range(n):
        x,y=random.randrange(N),random.randrange(N)
        t=random.random()*6.28
        l=random.expovariate(2/length)
        d.line((x,y,x+np.cos(t)*l,y+np.sin(t)*l),random.randrange(35,245),1+int(i%20==1))
    return np.array(im)/255.

def surface(name, colour, height, rough, metal, occlusion):
    # Positive texture V points down on DirectX surfaces.
    dx=(np.roll(height,1,1)-np.roll(height,-1,1))*.5
    dy=(np.roll(height,1,0)-np.roll(height,-1,0))*.5
    normal=np.stack([dx,dy,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[...,None]
    texture(name+"_BC",colour)
    texture(name+"_N",(normal+1)*127.5)
    texture(name+"_ORM",np.stack([occlusion,rough,metal],-1)*255)
    print(name, colour.shape, np.mean(rough))

pore=noise(680)
micro=noise(333)
mid=noise(92)
coarse=noise(17)
cloud=noise(5)
drip=noise(100,6)*.46+noise(256,17)*.34+noise(27,4)*.63
chips=sat((micro+.6*mid+.4*coarse+.1*drip-1.68)*2.2)
dust=sat(.5+.25*cloud+.16*mid+.16*micro)
scratch=marks(460,47)
splotch=noise(48)
crack=sat((abs(noise(12)+.05*mid)+.01*micro)*64)
# Tile edge roll, moisture in tile seams, stone aggregate and scuffed wax.
for deck in (True,False):
    if deck:
        tiles=8
        warp=.00024*(pore+micro)+.00034*mid
        ax=np.abs(((X+warp)*tiles+.5)%1-.5)
        ay=np.abs(((Y+warp)*tiles+.5)%1-.5)
        grout=np.minimum(ax,ay)
        edge=sat((grout-.003)*52)
        mortar=sat((grout-.0025)*103)
        group=rng.uniform(-1,1,(tiles,tiles))[np.floor(Y*tiles).astype(int),np.floor(X*tiles).astype(int)]
        rubbed=sat(.25+.33*noise(8)+.13*mid+.08*micro)
        cut=marks(1700,38)
        height=edge*2.2+.15*mid+.083*pore+.07*micro-.32*cut-.4*chips
        stain=sat((splotch+mid*.42+coarse*.55+drip*.14-1.7)*1.3)
        colour=tri(1+group*.16+.053*mid+.05*cloud+.048*pore+.08*coarse-.3*stain)*[96,98,95]
        colour=colour*tri(.6+.4*mortar)+tri(chips*31+cut*44+15*(mortar-edge)+rubbed*12)
        surface("Tile",colour,height,.43+.25*(1-edge)+.066*mid+.04*micro-.19*rubbed+.14*cut, .055*mortar, .47+.53*edge-.26*chips)
    else:
        seam=sat(abs((X+.5)%1-.5+.00056*mid)*280)*sat(abs(Y-.51+.00042*mid)*340)
        scale=noise(108,3)+.6*noise(440,15)
        mould=sat(drip*.25+mid*.12+cloud*.23+coarse*.2+np.maximum(0,1-Y*5)*.44-.24)
        stain=sat((mid*.2+drip*.39+cloud*.35+micro*.23-.57)*1.2)
        damage=sat(.6*chips+.34*sat(scale-1.7)+.38*stain)
        paint=sat((Y-.609)*900+mid*1.5)
        stripe=sat((.009-abs(Y-.593))*900+.6*micro)
        chip=sat((micro*.39+mid*.6+coarse*.77+scale*.25+Y*1.35-2.1)*3)
        pigment=tri(1-paint)*[162,157,142]+tri(paint)*[83,115,104]
        pigment=pigment*(1-tri(stripe))+tri(stripe)*[134,74,40]
        pigment=pigment*(1-tri(chip))+tri(chip)*[132,124,111]
        colour=tri(1-.29*mould+.05*coarse+.04*splotch+.058*pore+.06*mid+.041*scale-.24*damage-.22*stain)*pigment
        height=.23*pore+.23*micro+.32*mid+.3*coarse-.64*damage+.19*scale-.9*chips+seam*1.3-.45*chip
        surface("Cast",colour*tri(.64+.36*seam),height,.83-.25*paint+.06*mid+.06*micro,.01*paint,.67+.33*seam-.37*chips)
# General equipment surface. Tint and metal response come from material instances.
wear=sat(scratch+.7*chips+.06*(1-crack))
base=tri(.83+.041*pore+.028*mid+.05*drip+.054*micro+.047*cloud+.05*coarse-.38*wear)*[237,238,235]
surface("Enamel",base+tri(wear)*[64,33,15],.06*pore+.06*micro+.03*mid-.62*scratch-.41*chips,
        .53+.076*mid+.065*micro+.057*cloud+.047*drip-.23*scratch,.46+.5*wear,1-.48*wear)
fabric=(np.cos(X*N*1.44)*np.cos(Y*N*1.44))
surface("Weave",tri(.8+.08*pore+.05*mid+.05*cloud+.06*coarse+.06*fabric)*[231,230,221],
        .16*pore+.36*fabric+.18*mid,.73+.07*mid+.05*pore,.0*mid,.88+.1*fabric)

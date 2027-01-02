"""Material samples for one pair of field gloves. Generate from scratch in Blender."""
from pathlib import Path
from math import tau
import numpy as np
from OfficerSurface import png, Form

OUT=Path(__file__).resolve().parents[3]/'Saved/Descent56/Hands'
DYES={
    'pigskin':('745238',.70), 'welt':('55402f',.57), 'palm':('463830',.52), 'pad':('292925',.55),
    'oil':('211f1a',.42), 'tab':('cc8337',.56), 'thread':('d7b87d',.73), 'grip':('31312e',.64),
    'twill':('304746',.81), 'band':('222e2b',.77), 'reflect':('c3c4a3',.49), 'safety':('b7602c',.68),
    'brass':('ac885c',.33), 'gunmetal':('605b50',.41), 'inner':('151918',.86), 'knit':('313a37',.83)
}
TILE={k:(i%4,i//4) for i,k in enumerate(DYES)}


def textiles():
    OUT.mkdir(exist_ok=True,parents=True)
    rng=np.random.default_rng(411)
    maps={k:np.empty((2048,2048,3),dtype=np.uint8) for k in ('BC','N','ORM')}
    v,u=np.mgrid[0:512,0:512]*tau/512
    for name,(color,rough) in DYES.items():
        rgb=np.array(list(bytes.fromhex(color)))[None,None,:]/255.
        metal=.86 if name in ('gunmetal','brass') else 0
        grain=rng.standard_normal(u.shape)
        pressure=np.cos(8.*u-5*v+np.cos(8*v))+np.sin(2*u+3*v)
        if name in ('twill','band','safety','reflect','knit'):
            across=74*u if name=='knit' else 133*u+1.23*np.sin(28*v)
            knit=(np.sin(across)*np.cos(121*v)+.55*np.sin(across+121*v))
            shade=1.+.034*grain+.065*knit+.018*pressure
            bump=.129*knit+.031*grain
            if name=='knit':
                shade+=.11*np.sin(across)
                bump+=.16*np.sin(across)
        elif name in ('grip','pad'):
            tread=np.maximum(np.sin(39*u+41*v),np.sin(39*u-41*v))
            shade=1.+.12*tread+.059*grain+.01*pressure
            bump=.11*tread+.043*grain
        elif metal:
            shade=1.+rng.normal(0,.088,(512,1))+.051*grain
            bump=.48*shade
        else:
            # Pebbled grain and short creases across the stretched leather.
            fold=np.maximum(0.,np.sin(9*v+2.64*np.sin(u)+np.cos(4*u))-.86)
            ridges=np.cos(63*u+np.sin(91*v))*np.sin(58*v+np.sin(46*u))
            shade=1.+.057*grain+.054*pressure+.073*ridges-.64*fold
            bump=.059*grain+.127*ridges-.81*fold
        gy,gx=np.gradient(bump)
        normal=np.stack((-gx,-gy,np.ones_like(u)),axis=-1)
        normal/=np.linalg.norm(normal,axis=-1)[...,None]
        orm=np.stack((.963+.016*pressure,rough+.036*grain+.04*pressure,np.full_like(u,metal)),axis=-1)
        i,j=TILE[name]
        for k,values in [('BC',rgb*shade[...,None]),('N',.5+.5*normal),('ORM',orm)]:
            maps[k][j*512:j*512+512,i*512:i*512+512,:]=np.uint8(np.rint(values.clip(0,1)*255))
    for k,data in maps.items():
        png(OUT/('T_Hands_'+k+'.png'),data)


class Fabric(Form):
    def __init__(self):
        super().__init__(False)
        self.regions={}
        self.last=0

    def triangle(self,indices,coords,color,smooth=True):
        self.faces.append(indices)
        x,y=TILE[color]
        self.uv.extend([((x+.05+.90*u)/4,1.-(y+.95-.9*v)/4) for u,v in coords])
        self.smooth.append(smooth)

    def label(self,key):
        self.regions[key]=(self.last,len(self.verts))
        self.last=len(self.verts)

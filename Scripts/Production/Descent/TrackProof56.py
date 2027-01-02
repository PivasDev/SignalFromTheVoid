"""World boot contact test on both FBX LODs, driven by Unreal's compressed travel tracks."""
from pathlib import Path
import math
import sys
import json
import numpy as np
import bpy

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import SkinProof56
from Footwork56 import Motion, world, TRACKS

OUT=SkinProof56.OUT


def motion_checks(mesh):
    xyz,evaluate,clips=SkinProof56.load('Officer',mesh,'CompressedTravel.json')
    spec=json.loads((OUT/'Officer/Tracks.json').read_text(encoding='utf8'))
    still=json.loads((OUT/'Officer/Compressed.json').read_text(encoding='utf8'))['clips']
    result={}
    soles={}
    for s in (-1,1):
        for y,dx in ((7.,.37),(-20.,-.37)):
            wanted=np.array([s*(9.6+dx),y,0.])
            dev=np.linalg.norm(xyz-wanted,axis=1)
            assert dev.min()<.001
            soles[s,y]=int(dev.argmin())
    for leg,name in TRACKS.items():
        clip=clips[name]
        m=Motion(leg,spec[name]['route'])
        assert len(clip['samples'])==m.frames*4+1 and clip['step']==4
        errors=[]
        depth=0.
        boundaries=[]
        heights=[]
        for i,sample in enumerate(clip['samples']):
            f=i/clip['step']
            pts=evaluate(sample)
            low=float(pts[:,2].min())
            depth=min(low,depth)
            heights.append(float(pts[:,2].max()))
            xy,yaw=m.pose(f)
            frame=[]
            for side in (-1,1):
                for edge in m.support(side,f):
                    position=pts[soles[side,edge]]
                    goal=m.sole(side,f,edge)
                    error=math.dist((*world(xy,yaw,position),position[2]),(*goal,0.))
                    frame.append((error,side,edge,f))
            assert frame,(leg,f,'no supporting foot')
            errors.extend(frame)
            if i==0 or i==len(clip['samples'])-1:
                other=evaluate(still[m.initial if not i else m.final]['samples'][0])
                boundaries.append(float(np.linalg.norm(pts-other,axis=1).max()))
        worst=max(errors)
        info=dict(samples=len(clip['samples']),hz=120,contacts=len(errors),driftCm=round(worst[0],5),
                  floorCm=round(depth,5),heightCm=list(map(lambda x:round(x,3),(min(heights),max(heights)))),
                  joinsCm=[round(x,5) for x in boundaries])
        print('SFV56',mesh,leg,info,'worst',worst,flush=True)
        result[name]=info
        assert depth>-.36 and worst[0]<.45 and max(boundaries)<.38,(mesh,leg,info)
    return result


if __name__=='__main__':
    assert bpy.app.background and __debug__
    proof={mesh:motion_checks(mesh) for mesh in ('SK_Officer','SK_Officer_LOD1')}
    (OUT/'TrackProof.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    print('SFV56 PASS world foot contacts')

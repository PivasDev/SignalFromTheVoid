"""Apply Unreal's compressed tracks to the source vertices. Blender, after Compressed56 all."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import Hands56
from OfficerMotion import phase

OUT=HERE.parents[2]/'Saved/Descent56'
MIRROR=M.Diagonal((1,-1,1,1))


def transform(row):
    x,y,z,qx,qy,qz,w,sx,sy,sz=row
    return MIRROR @ M.LocRotScale(V((x,y,z)),Q((w,qx,qy,qz)),V((sx,sy,sz))) @ MIRROR


def load(kit, mesh, sequence='Compressed.json'):
    Hands56.setup()
    bpy.ops.import_scene.fbx(filepath=str(OUT/kit/(mesh+'.fbx')),use_anim=False)
    skin,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert np.max(np.abs(np.array(skin.matrix_world)-np.eye(4)))<1.e-4,skin.matrix_world
    src=json.loads((OUT/kit/sequence).read_text(encoding='utf8'))
    xyz=np.ones((len(skin.data.vertices),4),np.float64)
    refs={k:transform(v).inverted() for k,v in src['reference'].items()}
    by_bone={k:[] for k in refs}
    for v in skin.data.vertices:
        xyz[v.index,:3]=v.co
        for g in v.groups:
            by_bone[skin.vertex_groups[g.group].name].append((v.index,g.weight))
    groups={}
    for name,pairs in by_bone.items():
        if not pairs:
            continue
        indices=np.array([i for i,_ in pairs])
        weights=np.array([w for _,w in pairs])
        groups[name]=(indices,xyz[indices]*weights[:,None])

    def evaluate(sample):
        out=np.zeros((len(xyz),3))
        for bone,(indices,verts) in groups.items():
            change=transform(sample[bone]) @ refs[bone]
            out[indices]+=verts@np.array(change)[:3].T
        return out
    return xyz[:,:3].copy(),evaluate,src['clips']


def boots(mesh):
    xyz,evaluate,clips=load('Officer',mesh)
    result={}
    for name,clip in clips.items():
        walk=name in ('Investigate','Return')
        contacts=[]
        lowest=0.
        search=[]
        anchors={}
        drift=0.
        for i,sample in enumerate(clip['samples']):
            t=i/clip['step']
            pts=evaluate(sample)
            lowest=min(lowest,float(pts[:,2].min()))
            drift=max(drift,float(np.linalg.norm(sample['root'][:3])))
            if name=='Search':
                tip=pts[pts[:,1].argmin()]
                search.append(float(tip[1]+64.))
                assert abs(tip[0])<8. and abs(tip[2]-119)<5.,tip
            for sign in (-1,1):
                u=phase(name,t,sign)
                for y,dx,begin,end in ((7,.37,0,11),(-20,-.37,3,17)):
                    if walk and not (begin<=u<=end):
                        continue
                    key=(sign,y)
                    if key not in anchors:
                        ref=np.array([sign*(9.6+dx),y,0.])
                        index=int(np.linalg.norm(xyz-ref,axis=1).argmin())
                        assert np.linalg.norm(xyz[index]-ref)<.001
                        anchors[key]=(index,pts[index].copy())
                    index,rest=anchors[key]
                    target=np.array([sign*(8.08+dx),y-34.+u*140/30.,0.]) if walk else rest
                    contacts.append(float(np.linalg.norm(pts[index]-target)))
        info=dict(samples=len(clip['samples']),hz=clip['step']*30,contacts=len(contacts),
                  errorCm=round(max(contacts),5),minZcm=round(lowest,5),rootDriftCm=round(drift,5))
        if search:
            info['speakerGapCm']=[round(min(search),4),round(max(search),4)]
        print(mesh,name,info,flush=True)
        result[name]=info
        assert drift<.005 and lowest>-.24 and max(contacts)<.33 and (not search or min(search)>.1),info
    return result


def play_fingers(axes):
    data=json.loads(axes.read_text(encoding='utf8'))
    Hands56.setup()
    device=Hands56.device()
    Hands56.setup()
    _,_,m,_=Hands56.geometry()
    xyz,evaluate,clips=load('Hands','SK_Hands')
    assert np.max(np.abs(xyz-np.array(m.verts)))<.001
    refs={k:transform(v).inverted() for k,v in data['reference'].items()}
    report={}
    for row in data['frames']:
        name=row['action']
        t=row['sample']
        clip=clips[name]
        pts=evaluate(clip['samples'][t*clip['step']])
        actual={k:transform(v) @ refs[k] for k,v in row['knobs'].items()}
        hits,gaps=Hands56.compare(device,m,[V(p) for p in pts],name,t,actual)
        assert not hits,(row['view'],t,hits)
        group=report.setdefault(row['view'],dict(samples=0,intersections=0))
        group['samples']+=1
        check=[]
        if name=='Turn' and 10<=t<=29:
            check=[gaps['thumb_R_Wheel'],gaps['index_R_Wheel']]
        if name=='Press' and 14<=t<=16:
            check=[gaps['thumb_R_Record']]
        if check:
            low,high=group.get('tipGapCm',(1.,0.))
            group['tipGapCm']=[round(min(low,*check),5),round(max(high,*check),5)]
            assert max(check)<.14,(name,t,check)
    print('SFV56 in-game axes',report)
    assert set(report)=={'Scan','Tune','Record','Trace','Line','Lowered'}
    return report


def fingers():
    Hands56.setup()
    device=Hands56.device()
    Hands56.setup()
    _,_,m,_=Hands56.geometry()
    xyz,evaluate,clips=load('Hands','SK_Hands')
    assert len(xyz)==len(m.verts)
    assert np.max(np.abs(xyz-np.array(m.verts)))<.001,'FBX reorders vertices'
    report={}
    for name,clip in clips.items():
        contact=[]
        clashes=[]
        for i,sample in enumerate(clip['samples']):
            t=i/clip['step']
            pts=evaluate(sample)
            hits,gaps=Hands56.compare(device,m,[V(p) for p in pts],name,t)
            if hits:
                clashes.append((t,sorted(hits)))
            if name=='Turn' and 10<=t<=29:
                contact.extend([gaps['thumb_R_Wheel'],gaps['index_R_Wheel']])
            if name=='Press' and 14<=t<=16:
                contact.append(gaps['thumb_R_Record'])
        row=dict(samples=len(clip['samples']),hz=clip['step']*30,intersections=len(clashes))
        if contact:
            row['tipGapCm']=[round(min(contact),4),round(max(contact),4)]
        print('Hands',name,row,clashes[:3],flush=True)
        assert not clashes and (not contact or max(contact)<.14)
        report[name]=row
    return report


if __name__=='__main__':
    assert bpy.app.background and __debug__
    report={k:boots(k) for k in ('SK_Officer','SK_Officer_LOD1')}
    report['SK_Hands']=fingers()
    if '--' in sys.argv:
        folder=OUT/('Walk-'+sys.argv[sys.argv.index('--')+1])
        assert folder.resolve().parent==OUT
        report['play']=play_fingers(folder/'Axes.json')
        (folder/'SkinProof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    (OUT/'SkinProof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('SFV56 PASS compressed skin')

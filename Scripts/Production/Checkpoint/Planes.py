"""Read-only world-space coplanar face audit of the packed master. Run with Blender -b -P."""
import bpy, os, json, math
from collections import defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[3]
lab=root/'Saved/Post01'
lab.mkdir(exist_ok=True,parents=True)
src=Path(os.getenv('POST_MASTER',root/'ArtSource/Production/Checkpoint/Post01.blend'))
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
planes=defaultdict(list)
hulls=[]
flags=[]
errors=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH': continue
    world=ob.matrix_world
    if ob.name.startswith('UCX_'):
        # UCX pivots follow their parent. Measure world bounds, not object origins.
        verts=[world@v.co for v in ob.data.vertices]
        axes=list(zip(*verts))
        p=[round((min(v)+max(v))*.5,3) for v in axes]
        p[1]*=-1
        size=[round(max(v)-min(v),3) for v in axes]
        hulls.append([ob.name,p,size])
        x,y,z=p
        w,d,h=size
        if z+h/2>1 and z-h/2<178 and abs(y)<d/2+34 and x+w/2>660 and x-w/2<1780:
            flags.append([ob.name,'crosses walking lane',p,size])
        if min(size)>100 or max(size)>650:
            flags.append([ob.name,'oversize',p,size])
        continue
    me=ob.data
    assert len(me.uv_layers)>=2
    for layer in me.uv_layers:
        assert all(math.isfinite(v) for pt in layer.data for v in pt.uv)
    verts=[world@v.co for v in me.vertices]
    for face in me.polygons:
        n=world.to_3x3()@face.normal
        if n.length<.9 or face.area<1e-7: errors.append([ob.name,face.index])
        if face.area<.1: continue
        k=max(range(3),key=lambda i:abs(n[i]))
        d=n.dot(verts[face.vertices[0]])
        pts=[(verts[i][(k+1)%3],verts[i][(k+2)%3]) for i in face.vertices]
        x,y=zip(*pts)
        key=(k,*[round(v,4) for v in n],round(d,2))
        planes[key].append((min(x),max(x),min(y),max(y),ob.name,me.materials[face.material_index].name,face.index,pts))
def overlaps(a,b):
    # Separating axis test for convex parts. Irregular outlines reported as candidates.
    for p,q in ((a,b),(b,a)):
        for (x,y),(u,v) in zip(p,p[1:]+p[:1]):
            l=math.hypot(u-x,v-y)
            if l<.0001: continue
            def proj(r): return [(i*(v-y)-j*(u-x))/l for i,j in r]
            s,t=proj(p),proj(q)
            if min(max(s),max(t))-max(min(s),min(t))<.005: return False
    return True
rows=[]
for (k,nx,ny,nz,d),items in planes.items():
    n=(nx,ny,nz)
    items.sort()
    for i,a in enumerate(items):
        for j in range(i+1,len(items)):
            b=items[j]
            if b[0]>=a[1]-.005: break
            x1,x2=b[0],min(a[1],b[1])
            y1,y2=max(a[2],b[2]),min(a[3],b[3])
            if y2<=y1 or not overlaps(a[-1],b[-1]): continue
            p=[0.,0.,0.]
            p[(k+1)%3]=(x1+x2)*.5
            p[(k+2)%3]=(y1+y2)*.5
            p[k]=(d-sum(u*v for u,v in zip(p,n)))/n[k]
            p[1]*=-1
            rows.append([round((x2-x1)*(y2-y1),3),[round(x,2) for x in p],a[4:7],b[4:7],[nx,-ny,nz]])
rows.sort(reverse=True)
portals=[r for r in rows if r[0]>1 and 'SM_Portals' in (r[2][0],r[3][0]) and 1<r[1][2]<240]
(lab/'Planes.json').write_text(json.dumps(dict(overlapBounds=rows,invalid=errors,ucx=hulls,
    reviewCollision=flags,reviewPortals=portals),indent=1))
print('Review collision',flags,'portals',len(portals))
print('Candidates',len(rows),'bad faces',len(errors))
for row in rows[:32]: print(row)

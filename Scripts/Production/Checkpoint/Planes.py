"""Read-only world-space coplanar face audit of the packed master. Run with Blender -b -P."""
import bpy, os, json, math
from collections import defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[3]
lab=root/'Saved/Post01'
src=Path(os.getenv('POST_MASTER',root/'ArtSource/Production/Checkpoint/Post01.blend'))
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
planes=defaultdict(list)
hulls=[]
errors=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH': continue
    world=ob.matrix_world
    if ob.name.startswith('UCX_'):
        hulls.append([ob.name, [round(v,3) for v in world.translation],list(ob.dimensions)])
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
(lab/'Planes.json').write_text(json.dumps(dict(overlapBounds=rows,invalid=errors,ucx=hulls),indent=1))
print('Candidates',len(rows),'bad faces',len(errors))
for row in rows[:32]: print(row)

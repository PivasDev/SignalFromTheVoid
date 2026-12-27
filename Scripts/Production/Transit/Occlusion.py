"""Bake an optional, map-specific floor contact decal. No footprints in shared tiles.
Cast cosine-weighted rays against the actual arranged triangles. Moving door excluded.
"""
import bpy,math,sys,json,hashlib,struct,zlib
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from Run import LAB
bpy.ops.wm.open_mainfile(filepath=str(LAB/'TransitHall.blend'),load_ui=False)
pts=[]
faces=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.get('module') in ('Floor','Pane') or ob.get('role') in ('Door','Handle'): continue
    if min((ob.matrix_world@V(v)).z for v in ob.bound_box)>90: continue
    base=len(pts)
    pts.extend(ob.matrix_world@v.co for v in ob.data.vertices)
    faces.extend(tuple(base+k for k in t.vertices) for t in ob.data.loop_triangles)
bvh=BVHTree.FromPolygons(pts,faces,all_triangles=True)
width,height=1024,512
data=np.zeros((height,width),np.float32)
samples=48
rays=[]
for i in range(samples):
    z=math.sqrt((i+.5)/samples)
    r=math.sqrt(1-z*z)
    a=i*2.39996322973
    rays.append(V((r*math.cos(a),r*math.sin(a),z)))
for j in range(height):
    y=(j+.5)*2-312
    if y<-201 or y>601: continue
    for i in range(width):
        x=(i+.5)*2-124
        if x<0 or x>1800 or (y>200 and not 400<=x<=1000): continue
        origin=V((x,-y,.19))
        if bvh.find_nearest(origin,87)[0] is None: continue
        occ=0.
        for ray in rays:
            d=bvh.ray_cast(origin,ray,88)[3]
            if d is not None:
                occ+=.58*math.exp(-d/14.)+.42*max(0.,1.-d/88.)**1.6
        data[j,i]=min(1.,occ*2.13/samples)
for k in (0,1):
    data=data*.62+.19*(np.roll(data,1,k)+np.roll(data,-1,k))
mask=np.rint(255*data).astype('uint8')
def chunk(t,body):
    return struct.pack('>I',len(body))+t+body+struct.pack('>I',zlib.crc32(t+body))
rgb=np.repeat(mask,3,axis=1)
raw=b''.join(b'\0'+line.tobytes() for line in rgb)
image=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,8))+chunk(b'IEND',b'')
out=LAB/'Contact'
out.mkdir(exist_ok=True)
(out/'T_Transit_M.png').write_bytes(image)
(out/'Bake.json').write_text(json.dumps(dict(px=[width,height],sha256=hashlib.sha256(image).hexdigest(),
    layout=hashlib.sha256((LAB/'Layout.json').read_bytes()).hexdigest(),traces=samples,cm=2,limit=88,triangles=len(faces)),indent=2))
print('Transit AO',len(pts),len(faces),int(mask.max()),mask.mean())

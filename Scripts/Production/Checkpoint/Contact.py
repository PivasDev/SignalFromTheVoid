"""Bake short range, light-independent visibility for the broad faces of the checkpoint."""
import math
import bpy, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

SIZE=2048
# Rectangle, bottom left in Blender, right/up, projected dimensions, max distance.
planes=[
 ((6,6,948,498),(800,290,0),(1,0,0),(0,0,1),600,320,64),
 ((6,518,948,498),(1400,-290,0),(-1,0,0),(0,0,1),600,320,64),
 ((6,1030,948,498),(1390,300,0),(0,-1,0),(0,0,1),600,320,64),
 ((6,1542,948,498),(810,-300,0),(0,1,0),(0,0,1),600,320,64),
 ((981,6,610,610),(800,-300,0),(1,0,0),(0,1,0),600,600,67),
 ((981,628,610,610),(800,300,320),(1,0,0),(0,-1,0),600,600,85),
 ((981,1250,960,496),(800,610,0),(1,0,0),(0,0,1),600,320,56),
 ((981,1760,773,277),(820,385,80),(1,0,0),(0,1,0),350,125,32),
 ((1608,12,348,392),(985.5,280.075,135.5),(1,0,0),(0,0,1),29,33,10),
 ((1608,418,403,102),(819,259,102),(1,0,0),(0,1,0),162,42,26),
 ((1608,536,403,102),(1019,259,102),(1,0,0),(0,1,0),162,42,26),
]
def assign(obj):
    me=obj.data
    uv=me.uv_layers.new(name='Contact',do_init=False)
    blank=(2027/SIZE,37/SIZE)
    for loop in uv.data: loop.uv=blank
    me.uv_layers.active_index=0
    me.uv_layers[0].active_render=True
    if obj.name not in ('SM_Fabric','SM_Intercom','SM_Desk','SM_Sash','SM_Returns'): return
    for (x,y,w,h),p,u,v,width,height,_ in planes:
        p,u,v=V(p),V(u),V(v)
        normal=u.cross(v)
        for face in me.polygons:
            d=face.center-p
            if abs(d.dot(normal))>.018 or normal.dot(face.normal)<.999: continue
            if not (0<=d.dot(u)<=width and 0<=d.dot(v)<=height): continue
            for j in face.loop_indices:
                off=me.vertices[me.loops[j].vertex_index].co-p
                uv.data[j].uv=((x+off.dot(u)*w/width)/SIZE,(y+off.dot(v)*h/height)/SIZE)

def bake(path, samples=26):
    verts,faces=[],[]
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        if not obj.name.startswith('SM_') or obj.name in ('SM_Windows','SM_Emergency','SM_Fluorescence'): continue
        off=len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(i+off for i in f.vertices) for f in obj.data.polygons)
    tree=BVHTree.FromPolygons(verts,faces)
    cast=tree.ray_cast
    img=np.ones((SIZE,SIZE),dtype=np.float32)
    for (x,y,w,h),p,u,v,width,height,reach in planes:
        p,u,v=V(p),V(u),V(v)
        normal=u.cross(v)
        step=u*(width/w)
        # Stratified cosine hemisphere, deterministic golden angle.
        dirs=[]
        for j in range(samples):
            t=(j+.5)/samples
            a=j*2.399963
            dirs.append((u*math.cos(a)+v*math.sin(a))*math.sqrt(t)+normal*math.sqrt(1-t))
        for r in range(h):
            q=p+v*((r+.5)*height/h)+normal*.093+step*.5
            for i in range(w):
                total=0.
                for ray in dirs:
                    dist=cast(q,ray,reach)[3]
                    if dist is not None: total+=(1-dist/reach)**1.55
                img[y+r,x+i]=max(.115,1.-1.32*total/samples)
                q+=step
        print('Baked contact',p,w,h,flush=True)
    # Small reconstruction filter.
    for _ in range(2):
        img=(4*img+np.roll(img,1,0)+np.roll(img,-1,0)+np.roll(img,1,1)+np.roll(img,-1,1))/8
    ao=bpy.data.images.new('T_PostContact',width=SIZE,height=SIZE,alpha=False,float_buffer=False,is_data=True)
    ao.colorspace_settings.name='Non-Color'
    rgba=np.ones((SIZE,SIZE,4),dtype='f')
    rgba[:,:,:3]=img[:,:,None]
    ao.pixels.foreach_set(rgba.ravel())
    ao.filepath_raw=str(path)
    ao.file_format='PNG'
    ao.save()
    ao.use_fake_user=True

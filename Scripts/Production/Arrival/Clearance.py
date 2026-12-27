"""Reopen the delivered library, sweep both visual door skins and check slide clearances."""
from pathlib import Path
import sys,bpy, math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from Run import ART,LAB,read,write
p=ART if '--delivery' in sys.argv else LAB
bpy.ops.wm.open_mainfile(filepath=str(p/'Arrival01.blend'),load_ui=False)
scene=bpy.context.scene
scene.frame_set(1)
models=read(p/'Modules.json')['assets']
layout=read(p/'Layout.json')
assert len([o for o in scene.objects if o.type=='MESH'])==len(layout['items'])
assert all(o.scale==V((1,1,1)) for o in scene.objects if o.type=='MESH')
for k,data in models.items():
    src=bpy.data.objects['SM_'+k]
    assert len(src.data.uv_layers)==2
    assert len(src.data.loop_triangles)==data['lods'][0]['tri']
    assert len([c for c in src.children if c.name.startswith('UCX_')])==len(data['hulls'])
    for tag,point in data['sockets'].items():
        loc=bpy.data.objects[k+'_'+tag].location
        assert (loc-V((point[0],-point[1],point[2]))).length<.002
images=[i for i in bpy.data.images if i.source=='FILE' and i.users]
missing=[i.name for i in images if not i.packed_file]
assert not missing,missing
def bvh(ob,y=0):
    mat=ob.matrix_world.copy()
    mat.translation.y-=y
    return BVHTree.FromPolygons([mat@v.co for v in ob.data.vertices],[tuple(t.vertices) for t in ob.data.loop_triangles],all_triangles=True)
fixed={k:bvh(scene.objects[k+'_01']) for k in ['LiftFrame','LiftLining','LiftDoorGear','LandingLintel','LiftDial','LiftConsole']}
report=dict(meshes=len(models),images=len(images),placed=len(layout['items']),samples=65,contacts={},margin={})
for key,sgn in [('LiftLeft',-1),('LiftRight',1)]:
    ob=scene.objects[key+'_01']
    for i in range(65):
        b=bvh(ob,sgn*i*63/64)
        for k,stat in fixed.items():
            n=len(b.overlap(stat))
            if n:
                rec=report['contacts'].setdefault(key+'/'+k,[i,i,0])
                rec[1]=i
                rec[2]=max(rec[2],n)
    vertices=[ob.matrix_world@v.co for v in ob.data.vertices if v.co.z<220.51]
    report['margin'][key]=dict(front=round(min(q.x for q in vertices)-186.2,4),
                              back=round(204-max(q.x for q in vertices),4),
                              sill=round(min(q.z for q in vertices)-1.14,4))
# Probe both LODs along the exposed opening. A second face here flickers even
# when capsule sweeps and clearances are correct. Blender's Y is mirrored.
report['liners']=[]
for suffix in ('','_LOD1'):
    for s in (-1,1):
        faces=[]
        for part in ('LiftFrame','LiftDoorGear','LandingLintel'):
            me=bpy.data.objects['SM_'+part+suffix].data
            world=scene.objects[part+'_01'].matrix_world
            for face in me.polygons:
                if abs(face.normal.y)<.9999: continue
                pts=[world@me.vertices[i].co for i in face.vertices]
                if max(abs(p.y+60*s) for p in pts)>.01: continue
                if min(p.z for p in pts)>215 or max(p.z for p in pts)<5: continue
                mat=me.materials[face.material_index].name
                assert part=='LiftDoorGear' and mat=='MI_Nickel',(part,mat,suffix,s)
                faces.append(round(sum(p.x for p in pts)/len(pts),1))
        assert len(faces)==2 and min(faces)<190<max(faces),faces
        report['liners'].append(dict(lod=int(bool(suffix)),y=s*60,centres=sorted(faces)))
write(LAB/'Clearance.json',report)
print('ARRIVAL sweep',report,flush=True)
assert not report['contacts'] and all(min(r.values())>0 for r in report['margin'].values())

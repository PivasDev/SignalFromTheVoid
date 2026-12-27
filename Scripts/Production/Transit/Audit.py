"""Regression tests for the saved master, not the in-memory build."""
import sys
import bpy,bmesh,json,math,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'Kit')]
from Verify import charts
from Mesh import LAB,ROOT,mirror,old
from mathutils import Vector as V

SOURCE=ROOT/'ArtSource/Production/Transit' if '--source' in sys.argv else LAB
spec=json.loads((SOURCE/'Modules.json').read_text(encoding='utf8'))
bpy.ops.wm.open_mainfile(filepath=str(SOURCE/'TransitKit.blend'),load_ui=False)
scene=bpy.context.scene
assert abs(scene.unit_settings.scale_length-.01)<1e-6
expected={'T_'+kind+'_'+code+'.png':t['sha256'] for kind,field in spec['fields'].items() for code,t in field['maps'].items()}
assert set(expected)=={img.name for img in bpy.data.images if img.name.startswith('T_')}
for path,digest in expected.items():
    image=bpy.data.images[path]
    assert image.packed_file and hashlib.sha256(image.packed_file.data).hexdigest()==digest,path
    assert hashlib.sha256((SOURCE/'Textures'/path).read_bytes()).hexdigest()==digest,path

report=dict(textures=len(expected),objects={},triangles=0,tests=0)
failures=[]
for key,entry in spec['assets'].items():
    name='SM_'+key
    base=bpy.data.objects[name]
    for i,item in enumerate(entry['lods']):
        ob=bpy.data.objects[name+('_LOD1' if i else '')]
        try:
            me=ob.data
            assert len(me.loop_triangles)==item['tri']
            if key=='Leaf':
                # Check each side of the actual mesh, including the gaps between the slats.
                from mathutils.bvhtree import BVHTree
                tree=BVHTree.FromPolygons([v.co for v in me.vertices],[f.vertices[:] for f in me.polygons])
                for side in (-1,1):
                    for z in range(52,77,2):
                        hit=tree.ray_cast(V((side*25,-63,z)),V((-side,0,0)))[2]
                        expected_slot='MI_Dark' if z%4==0 else 'MI_Coat'
                        assert hit is not None and me.materials[me.polygons[hit].material_index].name==expected_slot, (ob.name,side,z)
                print('TRANSIT grille checked',ob.name,'both faces, 7 slats and 6 gaps each')
            assert tuple(ob.scale)==(1.,1.,1.) and ob.rotation_euler.to_matrix().is_identity
            if not i:
                assert base.asset_data and len([c for c in base.children if c.type=='MESH'])==len(entry['hulls'])
                for j,(p,size) in enumerate(entry['hulls']):
                    col=bpy.data.objects['UCX_'+name+'_%02d'%j]
                    assert col.parent==ob and (sum((V(pt) for pt in col.bound_box),V())*.125-mirror(p)).length<.001
                    assert (col.dimensions-V(size)).length<.001
                for tag,coord in entry['sockets'].items():
                    socket=bpy.data.objects[key+'_'+tag]
                    assert socket.parent==ob and (socket.location-mirror(coord)).length<.001
            bm=bmesh.new()
            bm.from_mesh(me)
            assert all(e.is_contiguous for e in bm.edges if e.is_manifold)
            assert len([f for f in bm.faces if not all(e.is_manifold for e in f.edges)])==item['labels']
            assert all(f.normal.length>.999 for f in bm.faces)
            assert all(abs(v.vector.length-1)<.001 for v in me.corner_normals)
            assert me.color_attributes.get('Wear') and bm.calc_volume(signed=True)>0
            # FBX export triangulates. Test the same topology in a temporary data block.
            triangulated=me.copy()
            bmesh.ops.triangulate(bm,faces=list(bm.faces))
            bm.to_mesh(triangulated)
            bm.free()
            me=triangulated
            charts(me)
            # Tangent-space validity and projected texel density on broad primary faces.
            me.calc_tangents(uvmap='Surface')
            assert all(l.tangent.length>.98 and abs(l.tangent.dot(l.normal))<.002 for l in me.loops)
            me.free_tangents()
            densities={}
            for f in me.loop_triangles:
                if f.area<10 or max(abs(n) for n in f.normal)<.999: continue
                mat=item['slots'][f.material_index]
                source=spec['materials'][mat]['source']
                if not source or source in ('Index','Pane'): continue
                a,b,c=[me.uv_layers[0].data[j].uv.copy() for j in f.loops]
                rho=math.sqrt(abs((b-a).cross(c-a))/(2*f.area))
                ref=spec['fields'][source]
                assert abs(rho*ref['span']-1)<.002,(ob.name,mat,f.index,rho)
                densities[mat]=round(rho*ref['maps']['BC']['px'][0],3)
            report['objects'][ob.name]=dict(triangles=item['tri'],uv=2,pxPerCm=densities,bevels=item['bevels'])
            report['triangles']+=item['tri']
            report['tests']+=1
        except Exception as ex:
            import traceback
            traceback.print_exc()
            failures.append([ob.name,str(ex)])
report['failures']=failures
(LAB/'BlenderCheck.json').write_text(json.dumps(report,indent=2))
assert not failures,failures
print('TRANSIT readback PASS',report['tests'],report['triangles'],len(expected))

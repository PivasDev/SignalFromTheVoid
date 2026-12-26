"""Open the checked-in master, including all packed texture sources and collision proxies."""
import bpy, json
from pathlib import Path

root=Path(__file__).resolve().parents[3]
source=root/'ArtSource/Production/Checkpoint'
data=json.loads((source/'Post01.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(source/'Post01.blend'),load_ui=False)
assert abs(bpy.context.scene.unit_settings.scale_length-.01)<1.e-5
maps=set()
for key,record in data['meshes'].items():
    obj=bpy.data.objects[key]
    assert len(obj.data.uv_layers)>=2
    assert [s.material.name for s in obj.material_slots]==record['slots']
    assert sum(len(f.vertices)-2 for f in obj.data.polygons)==record['tri']
    assert sum(1 for c in obj.children if c.name.startswith('UCX_'))==record['hulls']
    assert max(abs(x-y) for x,y in zip([obj.location.x,-obj.location.y,obj.location.z],record['at']))<.02
    for slot in obj.material_slots:
        for node in slot.material.node_tree.nodes:
            if node.type=='TEX_IMAGE':
                assert node.image.packed_file and node.image.packed_file.size>0,(key,node.image.name)
                maps.add(node.image.name)
assert len(maps)==3*len(data['maps']),len(maps)
assert bpy.data.images['T_PostContact'].packed_file
print('Verified master:',len(data['meshes']),'assemblies,',len(maps)+1,'packed PBR sources including contact')

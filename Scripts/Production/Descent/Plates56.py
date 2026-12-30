"""Material-space FText cells on authored enamel, in UE centimetres."""
import bpy
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'Checkpoint')]
import Signs56
import Export56
OUT = HERE.parents[2] / 'Saved/Descent56/Source'


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = .01
    ink = bpy.data.materials.new('MI_Stencil')
    (OUT/'FBX').mkdir(parents=True, exist_ok=True)
    for name, (_, origin, signs) in Signs56.GROUPS.items():
        vertices, uv, faces = [], [], []
        ox, oy, oz = origin
        for key,x,y,z,yaw,w,h in signs:
            index = Signs56.INDEX[key]
            a = math.radians(yaw)
            faces.append(tuple(range(len(vertices),len(vertices)+4)))
            for u, v in ((0,0),(1,0),(1,1),(0,1)):
                vertices.append((x-ox+math.sin(a)*w*(u-.5), oy-y+math.cos(a)*w*(u-.5), z-oz+h*(v-.5)))
                columns, rows = Signs56.COLUMNS, Signs56.ROWS
                uv.append(((index%columns+u)/columns, 1-(index//columns+1-v)/rows))
        me = bpy.data.meshes.new(name)
        me.from_pydata(vertices,[],faces)
        me.materials.append(ink)
        layer = me.uv_layers.new(name='Surface')
        for k, loop in enumerate(me.loops):
            layer.data[k].uv = uv[loop.vertex_index]
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        path = OUT/'FBX'/(name+'.fbx')
        if path.exists():
            path.unlink()
        Export56.export(obj, OUT)
    print('SFV56 PASS placards', len(Signs56.GROUPS))


if __name__ == '__main__':
    build()

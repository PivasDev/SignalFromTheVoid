"""Create linked, editable Blender modules and one pivot-relative FBX per LOD."""
from pathlib import Path
import bpy
import math
import sys
import json
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from Mesh import LAB,BAKE,fields,palette,setup,Module,info,modules,mirror,GROUPS
import Frame
import Mechanics
import Services
import Control


def make_collection(scene,name):
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


def move_to(ob,group):
    for c in ob.users_collection: c.objects.unlink(ob)
    group.objects.link(ob)


def build():
    setup()
    scene=bpy.context.scene
    groups={k:make_collection(scene,k+' · '+name) for k,name in GROUPS.items()}
    lows=make_collection(scene,'LOD1 · Simplified')
    lows.hide_render=True
    registry={}
    for i,(key,fn) in enumerate(modules.items()):
        print('Preparing',key,flush=True)
        m=Module(key)
        fn(m)
        obj,data=m.finish()
        meta=info[key]
        record=dict(**meta,lods=[data],hulls=m.hulls,sockets=m.sockets)
        registry[key]=record
        obj.location=(i%7*535,-(i//7)*560,0)
        obj['purpose']=meta['purpose']
        obj['anchor']=meta['pivot']
        obj['source_id']='SFV-017'
        obj.asset_mark()
        obj.asset_data.description=meta['title']+' · '+meta['purpose']
        obj.asset_data.author='Signal From The Void'
        for tag in ('Ch01',meta['group'],key): obj.asset_data.tags.new(tag)
        for tag,v in m.sockets.items():
            socket=bpy.data.objects.new(key+'_'+tag,None)
            socket.empty_display_type='ARROWS'
            socket.empty_display_size=5
            socket.parent=obj
            socket.location=mirror(v)
            socket.rotation_euler[2]=-math.radians(v[3])
            groups[meta['group']].objects.link(socket)
            socket.hide_set(True)
        for o in [obj,*obj.children]:
            if o.type=='MESH': move_to(o,groups[meta['group']])
            if o!=obj: o.hide_set(True)
        if meta['lod']:
            low=Module(key,True)
            fn(low)
            alt,ld=low.finish()
            assert ld['tri']<data['tri'],(key,data,ld)
            assert set(ld['slots'])<=set(data['slots']),(key,'extra slot in LOD1')
            record['lods'].append(ld)
            alt.location=obj.location.copy()
            move_to(alt,lows)
            alt.hide_set(True)
        print(key,[d['tri'] for d in record['lods']],len(m.hulls),flush=True)
    lows.hide_viewport=True
    manifest=dict(units='cm',groups=GROUPS,assets=registry,materials=palette,fields=fields)
    (LAB/'Modules.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    bpy.context.view_layer.update()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(LAB/'TransitKit.blend'),compress=True)
    print('MODULES READY',len(registry),flush=True)


if __name__=='__main__': build()

"""Blender export in cm. Keep the Transit geometry conventions and its UV / UCX exporter."""
import bpy,sys,math
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'Transit')]
from Run import LAB,ROOT,read,write
# The kit initialises its export directory on import.
(ROOT/'Saved/Transit01').mkdir(exist_ok=True)
import Mesh as kit
from Palette import palette,mat
import Cabin, Landing
kit.old.FBX=LAB/'FBX'
kit.old.FBX.mkdir(exist_ok=True)
kit.marks=read(LAB/'Textures/Faces.json')
spec=read(LAB/'Textures/Surfaces.json')
kit.fields.update(spec)
mat('Panel','Coat',(.46,.58,.534),-.013,detail=.32,wear=.94)
mat('Blade','Coat',(.215,.297,.30),-.028,detail=.23,wear=.98)
mat('Buff','Steel',(.93,.97,.96),-.19,detail=.18,wear=.48)
mat('Tread','Steel',(.94,.97,.97),-.03,detail=.34,wear=.69)
kit.setup()
# The same print atlas and deck relief as in the engine. Live FText is applied by UE.
for key,src in [('Index','Legend'),('Tread','Tread')]:
    palette[key]['source']=src
    for node in kit.materials[key].node_tree.nodes:
        if node.type!='TEX_IMAGE': continue
        suffix=node.image.name.rsplit('_',1)[-1]
        node.image=bpy.data.images.load(str(LAB/'Textures'/('T_'+src+'_'+suffix)),check_existing=True)
        if suffix!='BC.png': node.image.colorspace_settings.name='Non-Color'
registry={}
def group(title):
    g=bpy.data.collections.new(title)
    bpy.context.scene.collection.children.link(g)
    return g
def move(ob,g):
    for c in list(ob.users_collection):c.objects.unlink(ob)
    g.objects.link(ob)
    if ob.parent: ob.hide_set(True)
far=group('LOD1')
groups={k:group(k) for k in ['ST','AP','Mechanism']}
for i,(key,fn) in enumerate(kit.modules.items()):
    print('Building',key,flush=True)
    m=kit.Module(key)
    fn(m)
    ob,record=m.finish()
    meta=kit.info[key]
    g=groups[meta['group']]
    registry[key]=dict(**meta,lods=[record],hulls=m.hulls,sockets=m.sockets)
    ob.location=(i%5*850,-(i//5)*850,0)
    ob['pivot']=meta['pivot']
    ob['purpose']=meta['purpose']
    ob.asset_mark()
    ob.asset_data.description=meta['title']+' · '+meta['purpose']
    ob.asset_data.author='Signal From The Void'
    for name,p in m.sockets.items():
        s=bpy.data.objects.new(key+'_'+name,None)
        g.objects.link(s)
        s.empty_display_type='ARROWS'
        s.empty_display_size=6
        s.parent=ob
        s.location=kit.mirror(p)
        s.rotation_euler[2]=-math.radians(p[3])
    for item in [ob,*ob.children]: move(item,g)
    if meta['lod']:
        lo=kit.Module(key,True)
        fn(lo)
        alt,data=lo.finish()
        assert data['tri']<record['tri'] and set(data['slots'])<=set(record['slots']),(key,data,record)
        registry[key]['lods'].append(data)
        alt.location=ob.location
        move(alt,far)
    print(key,[a['tri'] for a in registry[key]['lods']],flush=True)
far.hide_viewport=far.hide_render=True
used={s for item in registry.values() for s in item['lods'][0]['slots']}
write(LAB/'Modules.json',dict(units='cm',assets=registry,materials={k:palette[k] for k in sorted(used)},fields=spec))
bpy.context.scene.name='01 · Arrival parts'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(LAB/'Parts.blend'),compress=True)

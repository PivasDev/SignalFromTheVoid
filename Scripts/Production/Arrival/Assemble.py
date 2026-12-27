"""Full editable ST/AP assembly and indexed review cameras. Packed textures, no external relinking."""
from pathlib import Path
import sys,math,bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from Run import ART,LAB,read
data=read(LAB/'Layout.json')
lights=read(LAB/'Lights.json') if (LAB/'Lights.json').exists() else []
bpy.ops.wm.open_mainfile(filepath=str(LAB/'Parts.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.data.scenes.new('02 · Спуск')
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.unit_settings.length_unit='CENTIMETERS'
scene.render.resolution_x=2560
scene.render.resolution_y=1440
scene.render.resolution_percentage=100
scene.render.fps=30
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.world=bpy.data.worlds.new('Shaft')
scene.world.color=(.001,.0013,.0017)
groups={}
def group(key):
    if key not in groups:
        groups[key]=bpy.data.collections.new(key)
        scene.collection.children.link(groups[key])
    return groups[key]
def basis(p):return Vector((p[0],-p[1],p[2]))
meshes={}
for name,file in [('Transit','Transit/TransitKit.blend'),('Post','Checkpoint/Post01.blend')]:
    keys=sorted({'SM_'+r['key'] for r in data['items'] if r['lib']==name})
    with bpy.data.libraries.load(str(ART.parent/file),link=False) as (src,dst):
        assert not set(keys)-set(src.objects),(name,set(keys)-set(src.objects))
        dst.objects=keys.copy()
    for k,item in zip(keys,dst.objects):
        meshes[name,k[3:]]=item.data
        item.use_fake_user=False
        if item.asset_data:item.asset_clear()
for r in data['items']:
    key=r['key']
    mesh=bpy.data.objects['SM_'+key].data if r['lib']=='Arrival' else meshes[r['lib'],key]
    ob=bpy.data.objects.new(r['id'],mesh)
    x=r['at'][0]
    zone='ST' if x<200 else 'AP' if x<800 else 'CP' if x<=1400 else 'TR'
    group(zone+' · '+r['lib']).objects.link(ob)
    ob.location=basis(r['at'])
    ob.rotation_euler[2]=-math.radians(r['yaw'])
    ob['role']=r['tag']
    ob['source']=key
    for p in data['points']:
        if p['owner']!=r['id']:continue
        point=bpy.data.objects.new(p['id'],None)
        group('UsePoints').objects.link(point)
        point.empty_display_type='ARROWS'
        point.empty_display_size=8
        point.location=basis(p['at'])
        point.rotation_euler[2]=-math.radians(p['yaw'])
    if r['tag']=='Night':ob.hide_render=True
    if r['tag']=='Move':
        for frame,a in [(1,0),(25,0),(69,1),(105,1)]:
            if key in ('LiftLeft','LiftRight'):
                ob.location=basis(r['at'])+basis((0,a*(63 if key=='LiftRight' else -63),0))
            if key=='LiftKey':
                ob.location=basis(r['at'])+basis((.9 if frame==25 else 0,0,0))
            ob.keyframe_insert(data_path='location',frame=frame)
        if key in ('LatchRod','LatchKnob','LandingBar'):
            ob.location=basis(r['at'])+basis((0,130 if key=='LandingBar' else 11,0))
            ob.keyframe_insert(data_path='location',frame=145 if key=='LandingBar' else 118)
for entry in lights:
    key=entry['label']
    kind='AREA' if entry['rect'] else 'SPOT' if entry['aim'] else 'POINT'
    inf=bpy.data.lights.new(key,kind)
    ob=bpy.data.objects.new(key,inf)
    group('Light '+entry['group']).objects.link(ob)
    ob.location=basis(entry['p'])
    inf.color=entry['color']
    inf.energy=entry['cd']*(322 if kind=='AREA' else 555)
    if entry['aim']: ob.rotation_euler=(basis(entry['aim'])-ob.location).to_track_quat('-Z','Y').to_euler()
    if kind=='AREA':
        inf.shape='RECTANGLE'
        inf.size=max(entry['rect'])
        inf.size_y=min(entry['rect'])
    else:inf.shadow_soft_size=entry['size']
    if kind=='SPOT':inf.spot_size=math.radians(2*entry['cone'])
group('Light Night').hide_render=True
for i,(key,p,t) in enumerate([('First',(0,0,160),(800,0,160)),('Sill',(200,0,160),(780,0,131)),
        ('Reverse',(737,-29,160),(196,6,136)),('Console',(91,96,160),(161,108,133))]):
    cam=bpy.data.cameras.new(key)
    cam.lens=18
    cam.sensor_width=36
    cam.clip_start=3
    cam.clip_end=6500
    ob=bpy.data.objects.new('Eye_'+key,cam)
    group('Eyes').objects.link(ob)
    ob.location=basis(p)
    ob.rotation_euler=(basis(t)-ob.location).to_track_quat('-Z','Y').to_euler()
    if i==0:scene.camera=ob
scene.frame_end=165
bpy.context.window.scene=scene
scene.frame_set(74)
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.clip_start=1.
            space.clip_end=20000.
            space.region_3d.view_perspective='CAMERA'
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.color_type='TEXTURE'
bpy.context.view_layer.update()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(LAB/'Arrival01.blend'),compress=True)
print('ARRIVAL packed',len(data['items']),len(lights))

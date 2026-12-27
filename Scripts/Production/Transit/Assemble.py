"""The control corridor as an editable scene referencing the real kit datablocks."""
import bpy,math,sys,json
from pathlib import Path
from mathutils import Vector as V
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from Mesh import LAB,mirror
data=json.loads((LAB/'Layout.json').read_text())
lights=json.loads((LAB/'Lights.json').read_text()) if (LAB/'Lights.json').exists() else []
bpy.ops.wm.open_mainfile(filepath=str(LAB/'TransitKit.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
source=bpy.context.scene
scene=bpy.data.scenes.new('02 · Transit smoke test')
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.unit_settings.length_unit='CENTIMETERS'
scene.render.resolution_x=2560
scene.render.resolution_y=1440
scene.render.resolution_percentage=100
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.world=bpy.data.worlds.new('Transit interior')
scene.world.color=(.001,.0014,.0015)
groups={}
def group(key):
    if key not in groups:
        groups[key]=bpy.data.collections.new('TR · '+key)
        scene.collection.children.link(groups[key])
    return groups[key]
for r in data['items']:
    key=r['key']
    master=bpy.data.objects['SM_'+key]
    ob=bpy.data.objects.new(r['id'],master.data)
    group(r['zone']).objects.link(ob)
    ob.location=mirror(r['at'])
    ob.rotation_euler[2]=-math.radians(r['yaw'])
    ob['module']=key
    ob['role']=r['tag']
    for n,slot in enumerate(ob.material_slots):
        previous=slot.material.name[3:]
        if previous in r['swap']:
            slot.link='OBJECT'
            slot.material=bpy.data.materials['MI_'+r['swap'][previous]]
for light in lights:
    p=mirror(light['p'])
    t='AREA' if light['rect'] else 'SPOT' if light['aim'] else 'POINT'
    info=bpy.data.lights.new(light['label'],t)
    obj=bpy.data.objects.new(light['label'],info)
    group(light['group']).objects.link(obj)
    obj.location=p
    info.color=light['color']
    info.energy=light['cd']*(322 if t=='AREA' else 555)
    if light['aim']:
        obj.rotation_euler=(mirror(light['aim'])-p).to_track_quat('-Z','Y').to_euler()
    if t=='AREA':
        info.shape='RECTANGLE'
        info.size=max(light['rect'])
        info.size_y=min(light['rect'])
    else:
        info.shadow_soft_size=light['size']
    if t=='SPOT': info.spot_size=math.radians(light['cone']*2)
    obj.hide_render=light['group']=='Night'
for n,(key,p,t) in enumerate([
            ('Main',(292,-46,160),(786,71,151)),('Observation',(428,-29,160),(699,206,166)),
            ('Pressure',(809,112,160),(578,-159,147)),('Return',(1294,36,160),(736,-48,149)),
            ('Crouch',(292,-46,100),(786,71,125)),('Top',(900,200,3100),(900,200,0))]):
    cam=bpy.data.cameras.new(key)
    cam.lens=18
    cam.sensor_width=36
    cam.clip_start=3
    cam.clip_end=6000
    ob=bpy.data.objects.new('TR_'+key,cam)
    group('Eyes').objects.link(ob)
    ob.location=mirror(p)
    ob.rotation_euler=(mirror(t)-mirror(p)).to_track_quat('-Z','Y').to_euler()
    marker=scene.timeline_markers.new(key,frame=n+1)
    marker.camera=ob
    if not n: scene.camera=ob
scene.frame_end=6
bpy.context.window.scene=scene
bpy.context.view_layer.update()
scene.frame_set(1)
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
bpy.ops.wm.save_as_mainfile(filepath=str(LAB/'TransitHall.blend'),compress=True)
print('TRANSIT scene',len(data['items']),len(lights))

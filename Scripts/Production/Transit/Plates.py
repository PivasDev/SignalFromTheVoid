"""Catalogue views of the actual packed datablocks. Staging only, never saved to the kit."""
import bpy,sys,json,os,math
from pathlib import Path
from mathutils import Vector as V
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from Run import LAB
destination=LAB/'Plates'
destination.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(LAB/'TransitKit.blend'),load_ui=False)
scene=bpy.data.scenes.new('Plates')
bpy.context.window.scene=scene
scene.render.engine='CYCLES'
scene.cycles.samples=int(os.getenv('PLATE_SAMPLES','20'))
scene.cycles.max_bounces=4
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=6
try:
    opt=bpy.context.preferences.addons['cycles'].preferences
    opt.compute_device_type='OPTIX'
    opt.refresh_devices()
    for d in opt.devices: d.use=d.type=='OPTIX'
    if any(d.use for d in opt.devices): scene.cycles.device='GPU'
except Exception as error:
    print('CPU rendering',error)
scene.render.resolution_x=640
scene.render.resolution_y=464
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.world=bpy.data.worlds.new('Sky')
scene.world.color=(.19,.22,.27)
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
cam=bpy.data.objects.new('Sheet',bpy.data.cameras.new('Ortho'))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type='ORTHO'
cam.data.ortho_scale=3.06
def aim(ob,target):
    ob.rotation_euler=(V(target)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(name,p,size,color,power):
    src=bpy.data.lights.new(name,'AREA')
    src.energy=power
    src.color=color
    src.shape='DISK'
    src.size=size
    ob=bpy.data.objects.new(name,src)
    scene.collection.objects.link(ob)
    ob.location=V(p)
    aim(ob,(0,0,0))
light('Softbox',(2.5,-3,4),3.8,(1.,.91,.74),410)
light('Fill',(3.1,3,.4),3,(.74,.87,1.),194)
light('Rim',(-2,.9,2.8),2.5,(.74,.88,1.),515)
light('Bounce',(.5,3,-1),2.2,(.9,.83,.71),52)
bpy.ops.mesh.primitive_plane_add(size=180)
back=bpy.context.object
mat=bpy.data.materials.new('Slate')
mat.diffuse_color=(.074,.099,.109,1)
mat.use_nodes=True
surface=mat.node_tree.nodes.get('Principled BSDF')
surface.inputs['Base Color'].default_value=(.043,.056,.062,1)
surface.inputs['Roughness'].default_value=.93
surface.inputs['Specular IOR Level'].default_value=.14
back.data.materials.append(mat)
# A frontal view for legible plates, end-on for flanges, lateral bias for runs.
assets=json.loads((LAB/'Modules.json').read_text(encoding='utf8'))['assets']
for key in (os.getenv('PLATE_LIST','').split() or assets):
    mesh=bpy.data.objects['SM_'+key].data
    obj=bpy.data.objects.new('View',mesh)
    scene.collection.objects.link(obj)
    direction=(1,.49,.28)
    if key=='Pane':
        shader=obj.material_slots[0].material.node_tree.nodes
        next(n for n in shader if n.type=='MIX_SHADER').inputs[0].default_value=.34
    if key.startswith(('Pipe','Duct')) or key in ('Rail','RailEnd','Tray','Bundle','Return','Elbow','Terminal','Trapeze','Tie'):
        direction=(.7,1,.54)
    if key in ('Diagram','Danger','PowerPlate','TransitPlate','PostPlate','Section','Wheel'): direction=(1,.21,.12)
    if key in ('Floor','Ceiling','Sill'): direction=(1,.74,.98)
    if key in ('Pane','Corner'): direction=(1,-.81,.35)
    if key in ('Fluorescent','GuardLamp'): direction=(1,.54,-.51)
    if key.startswith('Skirt'): direction=(.87,1,.49)
    if key=='Lever': direction=(1,.94,.7)
    if key in ('Drop','Tap','Box','Sleeve','Cleat'): direction=(1,.68,.56)
    cam.location=V(direction).normalized()*9
    aim(cam,(0,0,0))
    rot=cam.rotation_euler.to_matrix()
    view=rot.transposed()
    pts=[view@v.co for v in mesh.vertices]
    a,b=[V([f(p[i] for p in pts) for i in range(3)]) for f in (min,max)]
    scale=min(2.7/(b.x-a.x),1.87/(b.y-a.y))
    obj.scale=(scale,)*3
    obj.location=-(rot@((a+b)*.5))*scale
    if direction[2]>0:
        back.location=V((0,0,min(v.co.z for v in mesh.vertices)*scale+obj.location.z-.001))
        back.rotation_euler=(0,0,0)
    else:
        back.rotation_euler=cam.rotation_euler
        back.location=-cam.location.normalized()*(1.3+(b.z-a.z)*scale/2.)
    scene.render.filepath=str(destination/(key+'.png'))
    print('PLATE',key,scene.cycles.device,flush=True)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(obj,do_unlink=True)

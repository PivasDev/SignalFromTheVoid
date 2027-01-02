"""Optional CPU-only contact sheets. Run Officer56.py with -- --preview."""
from math import pi

import bpy
from mathutils import Vector

from OfficerSurface import OUT


def preview(rig,body,actions):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 5
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 6
    world = bpy.data.worlds.new('Studio')
    world.color = (.236,.267,.301)
    scene.world = world
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.type = 'ORTHO'
    cam.data.clip_end = 4000
    def photo(name,w,h,width,center,arm):
        cam.location = Vector(center)+Vector(arm)
        cam.rotation_euler = (-Vector(arm)).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale = width
        scene.render.resolution_x,scene.render.resolution_y = w,h
        scene.render.filepath = str(OUT/(name+'.png'))
        bpy.ops.render.render(write_still=True)

    def lamp(pos,energy,diameter,color):
        bpy.ops.object.light_add(type='AREA',location=pos)
        obj = bpy.context.object
        obj.rotation_euler = (Vector((0,0,124))-obj.location).to_track_quat('-Z','Y').to_euler()
        obj.data.energy = energy
        obj.data.shape = 'DISK'
        obj.data.size = diameter
        obj.data.color = color
    lamp((-180,-350,410),2900000,285,(1,.82,.67))
    lamp((213,-293,212),1790000,231,(.69,.84,1))
    lamp((20,156,312),3200000,196,(.82,.91,1))
    def take(name,frame):
        rig.animation_data.action = actions[name]
        rig.animation_data.action_slot = actions[name].slots[0]
        scene.frame_set(frame)
        bpy.context.view_layer.update()
    take('Idle',0)
    photo('Portrait',820,720,43,(0,0,161),(94,-436,8))
    def strip(name,poses,w=109):
        body.hide_render = True
        copies=[]
        for i,(state,frame,yaw) in enumerate(poses):
            take(state,frame)
            evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = bpy.data.meshes.new_from_object(evaluated)
            obj = bpy.data.objects.new(state,mesh)
            scene.collection.objects.link(obj)
            obj.location = ((i-(len(poses)-1)/2)*w,0,0)
            obj.rotation_euler.z = yaw*pi/180
            copies.append(obj)
        photo(name,len(poses)*380,round(380*188/w),len(poses)*w,(0,0,88),(0,-600,6))
        for obj in copies:
            bpy.data.objects.remove(obj,do_unlink=True)
    strip('States',[('Idle',17,0),('Investigate',4,68),('Challenge',24,0),
                    ('Intercept',14,0),('Search',18,63),('Return',13,129)],w=112)
    strip('Walk',[('Investigate',i,90) for i in [0,5,9,13,17,20,23,26]])
    strip('Gestures',[('Challenge',i,0) for i in [0,6,9,13,17,21]]+[('Search',56,0),('Intercept',51,47)])

"""Build and verify the original Chapter 01 duty officer using Blender 5.3.1.

Start in the project root, no input .blend required.
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python Scripts/Production/Descent/Officer56.py
Append -- --preview for four optional CPU inspection sheets.
"""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import OfficerBody
import OfficerHead
from OfficerMotion import CLIPS, FPS, SIDES, SPEED, animate, skeleton
from OfficerSurface import OUT, Form, shade, surfaces


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    scene.render.fps = FPS
    scene.render.fps_base = 1.
    scene.frame_start = 0
    scene.frame_end = CLIPS['Idle']
    scene.frame_set(0)
    return scene


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.context.view_layer.update()


def export(name,objects,animation=False):
    select(objects)
    path = OUT/(name+'.fbx')
    result = bpy.ops.export_scene.fbx(
        filepath=str(path),use_selection=True,object_types={'ARMATURE'} if animation else {'ARMATURE','MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,global_scale=1.,
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,add_leaf_bones=False,
        use_armature_deform_only=False,armature_nodetype='NULL',path_mode='STRIP',
        bake_anim=animation,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,
        bake_anim_use_all_bones=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    assert result=={'FINISHED'} and path.stat().st_size>0, path
    assert str(OUT).encode('utf-8') not in path.read_bytes(), 'Absolute source path in FBX'


def export_clip(scene,rig,action,frames):
    # An armature-only FBX carries no skin bind matrices. Blender writes
    # the current pose as its default transform, so evaluate the rest pose
    # OUTSIDE the take. Keep that key out of the editable action as well.
    temporary = action.copy()
    rig.animation_data.action = temporary
    rig.animation_data.action_slot = temporary.slots[0]
    for b in rig.pose.bones:
        b.matrix_basis = Matrix.Identity(4)
        b.keyframe_insert('rotation_quaternion',frame=-1,group=b.name)
        if b.name=='pelvis' or b.name.startswith('lid'):
            b.keyframe_insert('location',frame=-1,group=b.name)
    scene.frame_end = frames
    scene.frame_set(-1)
    export(action.name,[rig],True)
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.data.actions.remove(temporary)


def geometry(lod,rig,mat):
    m = Form(lod)
    OfficerBody.torso(m)
    for s,k in SIDES:
        OfficerBody.leg(m,s,k)
        OfficerBody.arm(m,s,k)
    OfficerHead.portrait(m)
    obj = m.build(rig,mat)
    assert len(m.faces)<=(15000 if lod else 35000)
    assert len(obj.material_slots)==1 and len(obj.data.uv_layers)==1
    assert min(p.area for p in obj.data.polygons)>1.e-7
    span = m.verts[m.shoulder[1]].x-m.verts[m.shoulder[0]].x
    low = [min(v[i] for v in m.verts) for i in range(3)]
    high = [max(v[i] for v in m.verts) for i in range(3)]
    assert low[2]==0 and high[2]==176 and span==48
    return obj,dict(mesh=obj.name,vertices=len(m.verts),triangles=len(m.faces),slots=['M_Officer'],
                    max_influences=max(map(len,m.weights)),shoulder_span_cm=span,min_cm=low,max_cm=high)


def manifest(rig,lods):
    bones = [dict(name=b.name,parent=b.parent.name if b.parent else None,
                  head_cm=list(b.head_local),tail_cm=list(b.tail_local)) for b in rig.data.bones]
    states = {}
    for name,n in CLIPS.items():
        walk = name in ('Investigate','Return')
        states[name] = dict(file='A_Officer_'+name+'.fbx',frame_range=[0,n],samples=n+1,
                            duration_s=n/FPS,loop=name!='Challenge',speed_cm_s=SPEED if walk else 0)
    states['Challenge'].update(raise_frames=[2,20],hold_frames=[20,60])
    return dict(authoring='Blender '+bpy.app.version_string,units='cm',fps=FPS,root_motion=False,
                forward='-Y',up='Z',root='root',bones=bones,lods=lods,clips=states,
                material=dict(name='M_Officer',size=[2048,2048],BC='sRGB',N='DirectX, no flip in UE',
                              ORM='linear, R AO, G roughness, B metal'),
                ue=dict(convert_scene=True,force_front_x_axis=False,uniform_scale=1,mesh_forward='+Y',
                        relative_yaw_deg=-90,relative_z_from_capsule_center_cm=-88,
                        anchors={
                            'Ch01.Staff.Post':dict(floor_cm=[2880,180,0],actor_yaw=-90,mesh_yaw=-180),
                            'Ch01.Staff.Block':dict(floor_cm=[3120,0,0],actor_yaw=180,mesh_yaw=90),
                            'Ch01.Staff.Listen':dict(floor_cm=[1800,40,0],actor_yaw=-90,mesh_yaw=-180)},
                        travel='Face the velocity. Advance clip time by horizontal distance in cm / 140. '
                               'Offset by half a cycle if switching Investigate to Return in stride.',
                        turn='Keep post yaw during Challenge. The upper body faces the inspection lane. Hold 20 or loop 20..60. '
                             'At Listen face the speaker. Do not rotate or translate the root bone.',
                        restore='Set the matching pose directly. Skip the Challenge lift during restoration.'))


def build():
    scene = scene_setup()
    OUT.mkdir(parents=True,exist_ok=True)
    surfaces()
    # FBX must carry just the slot. Referencing even one Image Texture
    # here adds Blender's absolute local path alongside the relative one.
    mat = bpy.data.materials.new('M_Officer')
    rig = skeleton()
    meshes = [geometry(lod,rig,mat) for lod in (0,1)]
    data = manifest(rig,[info for obj,info in meshes])
    for obj,info in meshes:
        export(obj.name,[rig,obj])
        print('Officer mesh',info,flush=True)
    shade(mat)
    body,lower = (obj for obj,info in meshes)
    lower.hide_render = True
    lower.hide_set(True)
    actions = {}
    for name,n in CLIPS.items():
        act = actions[name] = animate(rig,name)
        export_clip(scene,rig,act,n)
    rig.animation_data.action = actions['Idle']
    rig.animation_data.action_slot = actions['Idle'].slots[0]
    scene.frame_end = CLIPS['Idle']
    scene.frame_set(0)
    select([rig,body])
    bpy.context.preferences.filepaths.save_version = 0
    for im in bpy.data.images:
        if im.source=='FILE' and im.name.startswith('T_Officer_'):
            im.pack()
            im.filepath = '//'+im.name
            for packed in im.packed_files:
                packed.filepath = im.filepath
    assert bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Officer.blend'),compress=True)=={'FINISHED'}
    if '--preview' in sys.argv:
        from OfficerPreview import preview
        preview(rig,body,actions)
    return data


def main():
    data = build()
    from OfficerCheck import verify
    scene_setup()
    data['readback'] = verify(data)
    (OUT/'Officer.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print('SFV56 PASS Officer FBX',len(data['bones']),'bones',len(data['clips']),'states',flush=True)


if __name__=='__main__':
    main()

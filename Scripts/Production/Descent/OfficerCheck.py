"""Exercise all animation FBX takes on both separately imported meshes."""
import bpy
import numpy as np
from mathutils import Vector

from OfficerMotion import FPS, SIDES, SPEED, phase
from OfficerSurface import OUT


def read(name,bones,with_mesh):
    path = OUT/(name+'.fbx')
    result = bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False,anim_offset=0.)
    assert result=={'FINISHED'}
    objects = list(bpy.context.selected_objects)
    assert sorted(o.type for o in objects)==(['ARMATURE','MESH'] if with_mesh else ['ARMATURE'])
    rig = next(o for o in objects if o.type=='ARMATURE')
    assert set(rig.data.bones.keys())=={b['name'] for b in bones}
    error = 0.
    for b in bones:
        actual = rig.data.bones[b['name']]
        assert (actual.parent.name if actual.parent else None)==b['parent']
        error = max(error,(rig.matrix_world @ actual.head_local-Vector(b['head_cm'])).length)
    assert error<.002, (name,'bind cm',error)
    return rig,next((o for o in objects if o.type=='MESH'),None),error


class Skin:
    def __init__(self,lod,bones):
        rig,mesh,self.bind_error = read(lod['mesh'],bones,True)
        self.rig,self.mesh = rig,mesh
        self.rig.animation_data_create()
        assert len(mesh.data.polygons)==lod['triangles'] and len(mesh.data.vertices)==lod['vertices']
        assert len(mesh.data.uv_layers)==1 and len(mesh.material_slots)==1
        assert mesh.material_slots[0].name.split('.')[0]=='M_Officer'
        assert mesh.find_armature()==rig
        self.co = np.empty((len(mesh.data.vertices),3),np.float32)
        mesh.data.vertices.foreach_get('co',self.co.ravel())
        for vertex in mesh.data.vertices:
            assert 0<len(vertex.groups)<=lod['max_influences']
            assert abs(sum(g.weight for g in vertex.groups)-1)<1.e-4
        for expected,actual in [(lod['min_cm'],self.co.min(0)),(lod['max_cm'],self.co.max(0))]:
            assert np.max(np.abs(actual-expected))<.001
        self.points = {}
        for s,k in SIDES:
            for y in (7,-20):
                expected = (s*(9.6+(.37 if y==7 else -.37)),y,0.)
                dist = np.linalg.norm(self.co-expected,axis=1)
                assert dist.min()<.0001
                self.points[k,y] = dist.argmin()

    def attach(self,animation):
        target = self.rig.animation_data
        target.action = animation.action
        target.action_slot = animation.action_slot
        self.fixed = {}

    def sample(self,state,frame,walk,stats):
        mesh = self.mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh.data.vertices.foreach_get('co',self.co.ravel())
        stats['min_z_cm'] = min(stats['min_z_cm'],float(self.co[:,2].min()))
        stats['max_z_cm'] = max(stats['max_z_cm'],float(self.co[:,2].max()))
        if state=='Search':
            # Staff.Listen Y=40, speaker contact plane Y=-24, facing -Y.
            i = self.co[:,1].argmin()
            gap = 64.+float(self.co[i,1])
            assert 0<gap<4 and abs(self.co[i,0])<8 and abs(self.co[i,2]-119)<5
            stats['speaker_clearance_min_cm'] = min(stats.get('speaker_clearance_min_cm',999.),gap)
            stats['speaker_clearance_max_cm'] = max(stats.get('speaker_clearance_max_cm',0.),gap)
        for s,k in SIDES:
            t = phase(state,frame,s)
            for y in (7,-20):
                p = mesh.matrix_world @ Vector(self.co[self.points[k,y]])
                if walk:
                    if not (0<=t<=11 if y==7 else 3<=t<=17):
                        continue
                    p.y -= t*SPEED/FPS
                    target = Vector((s*(8.08+(.37 if y==7 else -.37)),y-34,0.))
                else:
                    target = self.fixed.setdefault((k,y),p.copy())
                key = 'contact_error_cm' if frame==int(frame) else 'interpolated_contact_error_cm'
                stats[key] = max(stats[key],(p-target).length)
                stats['contact_samples'] += 1


def measure(skins,rig,name,info):
    scene = bpy.context.scene
    assert scene.render.fps/scene.render.fps_base==FPS
    animation = rig.animation_data
    assert tuple(animation.action.frame_range)==tuple(info['frame_range'])
    for skin in skins:
        skin.attach(animation)
    walk = info['speed_cm_s']!=0
    steps = 4 if walk else 1
    stats = dict(contact_samples=0,contact_error_cm=0.,interpolated_contact_error_cm=0.,min_z_cm=999.,
                 max_z_cm=0.,max_root_drift_cm=0.,samples_per_frame=steps)
    pose = skins[0].rig.pose.bones
    start = None
    for i in range(info['frame_range'][1]*steps+1):
        scene.frame_set(i//steps,subframe=(i%steps)/steps)
        if i==0:
            start = np.array([b.matrix for b in pose])
        drift = (skins[0].rig.matrix_world @ pose['root'].head).length
        stats['max_root_drift_cm'] = max(stats['max_root_drift_cm'],drift)
        assert pose['root'].matrix_basis.to_quaternion().angle<.001
        for skin in skins:
            skin.sample(name,i/steps,walk,stats)
        if name=='Challenge' and i==20:
            hand = pose['hand_r']
            palm = (hand.matrix @ hand.bone.matrix_local.inverted()).to_3x3() @ Vector((1,0,0))
            assert palm.y<-.93 and hand.head.z>140
    if info['loop']:
        stats['loop_max_matrix_delta'] = float(np.max(np.abs(start-np.array([b.matrix for b in pose]))))
        assert stats['loop_max_matrix_delta']<.005,stats
    print('Officer readback',name,stats,flush=True)
    assert stats['max_root_drift_cm']<.001 and stats['contact_error_cm']<.003
    assert stats['min_z_cm']>-.08 and stats['interpolated_contact_error_cm']<.08
    return stats


def verify(data):
    skins = [Skin(lod,data['bones']) for lod in data['lods']]
    checks = dict(lod_count=len(skins),max_bind_error_cm=max(s.bind_error for s in skins),states={},
                  support=dict(heel_frames=[0,11],toe_frames=[3,17],stride_cm=140,
                               Investigate={'right':0,'left':15},Return={'right':15,'left':0}),
                  method='Blender FBX import, same action slot on both LODs. For walking, subtract '
                         '140 cm/s times phase time from skinned heel and toe Y. Measure 3D error '
                         'from fixed contacts at 30 Hz and between frames at 120 Hz.')
    for name,info in data['clips'].items():
        rig,_,err = read('A_Officer_'+name,data['bones'],False)
        checks['max_bind_error_cm'] = max(checks['max_bind_error_cm'],err)
        checks['states'][name] = measure(skins,rig,name,info)
    return checks

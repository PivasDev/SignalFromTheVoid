"""Rigged first-person sleeves. Build and verify against the exact D-17 FBX in Blender 5.3."""
from math import cos,sin,pi,tau,radians
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector as V, Matrix as M
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import Gloves56 as gloves
from Workwear56 import OUT,Fabric,textiles
from VectorArt56 import PIVOTS

CLIPS={'Lowered':30,'Raised':30,'Turn':40,'Press':30}
FPS=30


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=.01
    s.unit_settings.length_unit='CENTIMETERS'
    s.render.fps=FPS
    s.render.fps_base=1.
    s.frame_start=0
    s.frame_set(0)
    return s


def skeleton():
    data=bpy.data.armatures.new('Hands')
    rig=bpy.data.objects.new('Armature',data)
    bpy.context.collection.objects.link(rig)
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name,parent,head,tail in gloves.BONES:
        b=data.edit_bones.new(name)
        b.head=head
        b.tail=tail
        if parent:
            b.parent=data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    assert all(b.length>.05 for b in data.bones)
    return rig


def write_fbx(name,rig,obj=None):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    if obj:
        obj.select_set(True)
    bpy.context.view_layer.update()
    path=OUT/(name+'.fbx')
    assert path.resolve()==path
    ok=bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,axis_forward='-Y',axis_up='Z',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,add_leaf_bones=False,
        use_armature_deform_only=False,armature_nodetype='NULL',path_mode='STRIP',apply_unit_scale=True,
        bake_anim=obj is None,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,
        bake_anim_use_all_bones=True,bake_anim_step=1.,bake_anim_simplify_factor=0.)
    assert ok=={'FINISHED'} and str(OUT).encode('utf-8') not in path.read_bytes()


def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def travel(action,t):
    # Return translation in the device frame, index rotation and pressure.
    rest=V((2.4,-1.13,-8.6))
    if action=='Turn':
        engage=smooth(t/10.)*(1.-smooth((t-29.)/11.))
        wheel=-18.+38.*smooth((t-10.)/19.)
        return rest*(1.-engage)+V((0,-1.58*sin(engage*pi),0)),wheel*engage,wheel,0.
    if action=='Press':
        # The right thumb passes in front of the wheel before contacting REC.
        engage=smooth(t/12.)*(1.-smooth((t-18.)/12.))
        pressure=smooth((t-10.)/4.)*(1.-smooth((t-16.)/4.))
        trigger=V((-3.83,-.176+.22*pressure,-1.94))
        return rest.lerp(trigger,engage)+V((0,-1.62*sin(pi*engage),0)),0.,20.,pressure
    return rest+(V((1.13,-.86,-1.5)) if action=='Lowered' else V()),0.,-18.,0.


def about(p,angle):
    return M.Translation(p) @ M.Rotation(-radians(angle),4,'Y') @ M.Translation(-V(p))


def act(rig,action,t):
    slide,angle,_,_=travel(action,t)
    right=M.Translation(slide) @ about(PIVOTS['Wheel'],angle)
    for side in ('L','R'):
        b=rig.pose.bones['wrist_'+side]
        mat=right if side=='R' else M.Identity(4)
        b.matrix=mat @ b.bone.matrix_local
        # Small wrinkle of the sleeve independent of the contact pads.
        s=rig.pose.bones['sleeve_'+side]
        sign=1 if side=='R' else -1
        s.rotation_quaternion=M.Rotation(radians(sign*1.17*sin(tau*t/CLIPS[action])),3,'Y').to_quaternion()
    curl=smooth(t/10.)*(1.-smooth((t-20.)/10.)) if action=='Press' else 0.
    # Rotate the unused index out toward the palm while the thumb presses REC.
    idx=rig.pose.bones['index_R']
    idx.rotation_quaternion=M.Rotation(radians(curl*18.),3,'X').to_quaternion()
    bpy.context.view_layer.update()


def animate(rig,name):
    rig.animation_data_create()
    action=bpy.data.actions.new('A_Hands_'+name)
    action.use_fake_user=True
    rig.animation_data.action=action
    for t in range(-1,CLIPS[name]+1):
        for bone in rig.pose.bones:
            bone.matrix_basis=M.Identity(4)
        if t>=0:
            act(rig,name,t)
        for bone in rig.pose.bones:
            bone.keyframe_insert('rotation_quaternion',frame=t,group=bone.name)
            if bone.name.startswith('wrist_'):
                bone.keyframe_insert('location',frame=t,group=bone.name)
    s=bpy.context.scene
    s.frame_end=CLIPS[name]
    s.frame_set(-1)
    write_fbx(action.name,rig)
    return action


def geometry():
    gloves.BONES[:]=gloves.BASE_BONES
    m=Fabric()
    gloves.support(m)
    gloves.sleeve(m,'L')
    gloves.operate(m)
    gloves.sleeve(m,'R')
    rig=skeleton()
    obj=m.build(rig,bpy.data.materials.new('M_Hands'))
    obj.name=obj.data.name='SK_Hands'
    bpy.context.view_layer.update()
    print('Gloves:',len(m.faces),'triangles',len(rig.data.bones),'bones',flush=True)
    assert min(p.area for p in obj.data.polygons)>1.e-8
    assert len(rig.data.bones)==27
    assert len(m.faces)<=24000 and len(obj.material_slots)<=2
    low=[min(v[i] for v in m.verts) for i in range(3)]
    high=[max(v[i] for v in m.verts) for i in range(3)]
    meta=dict(mesh=obj.name,vertices=len(m.verts),triangles=len(m.faces),slots=['M_Hands'],
              max_influences=max(map(len,m.weights)),min_cm=low,max_cm=high)
    bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,
                head_cm=list(b.head_local),tail_cm=list(b.tail_local)) for b in rig.data.bones]
    clips={k:dict(file='A_Hands_'+k+'.fbx',samples=t+1,duration_s=t/FPS,frame_range=[0,t]) for k,t in CLIPS.items()}
    return rig,obj,m,dict(fps=FPS,units='cm',root_motion=False,lods=[meta],bones=bones,clips=clips)


def device():
    src=OUT.parent/'Vector/SK_Vector.fbx'
    bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False)
    mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert max(abs(v-w) for v,w in zip(mesh.dimensions,(10,5,18)))<.01
    vertices=[v.co.copy() for v in mesh.data.vertices]
    group=[mesh.vertex_groups[v.groups[0].group].name for v in mesh.data.vertices]
    pieces={}
    for name in PIVOTS:
        selected=[i for i,g in enumerate(group) if g==name]
        indices=dict(zip(selected,range(len(selected))))
        polygons=[[indices[k] for k in f.vertices] for f in mesh.data.polygons if f.vertices[0] in indices]
        pieces[name]=([vertices[i] for i in selected],polygons)
    return pieces


def clashes(part,obj,m,name,t):
    g=bpy.context.evaluated_depsgraph_get()
    body=obj.evaluated_get(g)
    verts=[v.co for v in body.data.vertices]
    return compare(part,m,verts,name,t)


def compare(part,m,verts,name,t,actual=None):
    tree=BVHTree.FromPolygons(verts,m.faces,all_triangles=True)
    _,_,angle,press=travel(name,t)
    adjust={'Wheel':about(PIVOTS['Wheel'],angle),'Record':M.Translation((0,.22*press,0)),
            'Range':M.Translation((0,0,1.04))}
    if actual is not None:
        assert set(actual)==set(part)-{'root'}
        adjust=actual
    hits=set()
    contact={}
    for k,(v,p) in part.items():
        w=[adjust[k] @ point for point in v] if k in adjust else v
        shape=BVHTree.FromPolygons(w,p,all_triangles=True)
        for tri,_ in tree.overlap(shape):
            idx=m.faces[tri][0]
            key=next(label for label,(a,b) in m.regions.items() if a<=idx<b)
            hits.add(key+' vs '+k)
        if k in ('Wheel','Record'):
            for tip in ('thumb_R','index_R'):
                a,b=m.regions[tip]
                contact[tip+'_'+k]=min(shape.find_nearest(pt)[-1] for pt in verts[a:b])
    return hits,contact


def test_mesh(rig,obj,m,part,half=False):
    worst={}
    results={}
    for name,length in CLIPS.items():
        contacts=[]
        inc=.5 if half else 1.
        for n in range(round(length/inc)+1):
            t=n*inc
            act(rig,name,t)
            hits,contacts_now=clashes(part,obj,m,name,t)
            for key in hits:
                worst.setdefault(name+' '+key,[]).append(t)
            if name=='Turn' and 10<=t<=29:
                contacts.append([contacts_now['thumb_R_Wheel'],contacts_now['index_R_Wheel']])
            if name=='Press' and 14<=t<=16:
                contacts.append([contacts_now['thumb_R_Record']])
        if contacts:
            results[name]=[np.min(contacts,axis=0).tolist(),np.max(contacts,axis=0).tolist()]
    print('contacts cm',results,flush=True)
    for reason,times in sorted(worst.items()):
        print('overlap',reason,times[0],times[-1],len(times),flush=True)
    assert not worst,'Case or control penetration'
    return results


def main():
    if not bpy.app.background or not __debug__:
        raise RuntimeError('Run headless with assertions enabled')
    setup()
    part=device()
    s=setup()
    rig,obj,m,spec=geometry()
    spec['gaps_cm']=test_mesh(rig,obj,m,part,'--check' not in sys.argv)
    if '--check' in sys.argv:
        return
    textiles()
    for b in rig.pose.bones:
        b.matrix_basis=M.Identity(4)
    write_fbx(obj.name,rig,obj)
    for name in CLIPS:
        animate(rig,name)
    (OUT/'Hands.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf8')
    print('SFV56 PASS Hands',len(spec['bones']),'bones',len(spec['clips']),'clips')


if __name__=='__main__':
    main()

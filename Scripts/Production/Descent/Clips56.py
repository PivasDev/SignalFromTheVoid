"""Import and re-evaluate native hands and staff motions. Blender uses 30 samples/s."""
import json
import math
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import Mode56
import Rig56 as r

FPS=30
ext=u.AnimPoseExtensions


def metadata(kit):
    spec=json.loads((r.OUT/kit/(kit+'.json')).read_text(encoding='utf8'))
    assert spec['fps']==FPS and spec['units']=='cm' and not spec['root_motion']
    assert [b['name'] for b in spec['bones'] if not b['parent']]==['root']
    if kit=='Officer':
        assert spec['lods'][0]['triangles']<=35000 and spec['lods'][1]['triangles']<=15000
        assert set(spec['clips'])=={'Idle','Investigate','Challenge','Intercept','Search','Return'}
        assert spec['lods'][0]['shoulder_span_cm']==48
        assert all(m['max_cm'][2]==176 and m['min_cm'][2]==0 for m in spec['lods'])
    else:
        assert kit=='Hands' and spec['lods'][0]['triangles']<=24000
    return spec


def mesh(kit):
    spec=metadata(kit)
    body=r.import_mesh(kit,[r.skin(kit,r.palette(kit))])
    if len(spec['lods'])==2:
        path=r.OUT/kit/(r.classes[kit]+'_LOD1.fbx')
        assert path.is_file() and path.resolve()==path
        assert r.editor.import_lod(body,1,str(path))==1
        r.save(body)
    check_mesh(kit,spec)


def check_mesh(kit,spec):
    high=spec['lods'][0]
    dims=[b-a for a,b in zip(high['min_cm'],high['max_cm'])]
    ref=r.verify(kit,high['slots'],dims,len(spec['lods']))
    assert set(ref)=={item['name'] for item in spec['bones']},list(ref)
    for bone in spec['bones']:
        x,y,z=bone['head_cm']
        origin=ref[bone['name']].translation.to_tuple()
        assert math.dist((x,-y,z),origin)<.025,(bone,origin)


def clip_name(kit,action):
    return 'DA_'+kit+'_'+action


def clip(kit,name,info):
    dest=r.path_for(kit)
    path=r.OUT/kit/info['file']
    label=clip_name(kit,name)
    skeleton=r.asset(dest+'/DA_'+kit+'Skeleton')
    options=u.FbxImportUI()
    options.set_editor_properties(dict(import_mesh=False,import_as_skeletal=True,create_physics_asset=False,
        import_animations=True,import_materials=False,import_textures=False,automated_import_should_detect_type=False,
        mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION,original_import_type=u.FBXImportType.FBXIT_ANIMATION,
        skeleton=skeleton,override_animation_name=label))
    options.anim_sequence_import_data.set_editor_properties(dict(convert_scene=True,convert_scene_unit=True,
        force_front_x_axis=False,import_bone_tracks=True,import_custom_attribute=False,custom_sample_rate=FPS,
        use_default_sample_rate=True,animation_length=u.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME))
    seq=r.importer(path,dest+'/Motion',u.AnimSequence,options,label)
    assert seq.get_skeleton()==skeleton
    seq.set_editor_property('enable_root_motion',False)
    r.save(seq)
    r.save(skeleton)
    return seq


def sample(seq,f):
    opts=u.AnimPoseEvaluationOptions()
    return seq.get_anim_pose_at_frame(f,opts)


def check_clip(kit,name,info):
    dest=r.path_for(kit)
    seq=r.asset(dest+'/Motion/'+clip_name(kit,name))
    assert seq.get_skeleton()==r.asset(dest+'/DA_'+kit+'Skeleton')
    assert not seq.get_editor_property('enable_root_motion')
    r.source(seq,r.OUT/kit/info['file'])
    assert abs(seq.get_play_length()-info['duration_s'])<.0005,(name,seq.get_play_length(),info)
    frames=info['samples']-1
    assert u.AnimationLibrary.get_num_frames(seq)==frames,(name,frames,u.AnimationLibrary.get_num_frames(seq))
    ref=r.bones(r.asset(dest+'/'+r.classes[kit]))
    moving=set()
    roots=[]
    for f in range(frames+1):
        p=sample(seq,f)
        space=u.AnimPoseSpaces.WORLD
        assert set(map(str,ext.get_bone_names(p)))==set(ref)
        root=ext.get_bone_pose(p,'root',space)
        roots.append(root.translation.to_tuple())
        assert math.dist(root.translation.to_tuple(),(0.,0.,0.))<.005,(name,f,root)
        assert abs(abs(sum(a*b for a,b in zip(root.rotation.to_tuple(),ref['root'].rotation.to_tuple())))-1.)<.00001
        for bone in ref:
            pose=ext.get_bone_pose(p,bone,space)
            assert all(math.isfinite(x) for x in pose.translation.to_tuple())
            if math.dist(pose.translation.to_tuple(),ref[bone].translation.to_tuple())>.1:
                moving.add(bone)
    assert moving,(kit,name)
    print('SFV56 clip',kit,name,frames,'frames',len(moving),'moving bones, root locked')


def tracks():
    from Footwork56 import TRACKS
    info=json.loads((r.OUT/'Officer/Tracks.json').read_text(encoding='utf8'))
    assert {v['leg']:k for k,v in info.items()}==TRACKS
    return info


def main():
    Mode56.guard()
    kit,step=os.environ['SFV_DESCENT_STEP'].split('-',1)
    assert kit in ('Hands','Officer') and step in ('mesh','motion','verify','all','tracks','check-tracks')
    spec=metadata(kit)
    if step in ('mesh','all'):
        mesh(kit)
    else:
        check_mesh(kit,spec)
    if step!='mesh':
        if step.endswith('tracks'):
            assert kit=='Officer'
            spec['clips']=tracks()
        for name,info in spec['clips'].items():
            if step not in ('verify','check-tracks'):
                clip(kit,name,info)
            check_clip(kit,name,info)
    print('SFV56 PASS clips',kit,step)


if __name__=='__main__':
    main()

"""Read back compressed UE 5.6.1 bone transforms for the offline contact tests."""
import json
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import Clips56
import Rig56 as r
import Mode56


def transform(t):
    return [*t.translation.to_tuple(),*t.rotation.to_tuple(),*t.scale3d.to_tuple()]


def poses(kit,tracks=False):
    spec=Clips56.metadata(kit)
    Clips56.check_mesh(kit,spec)
    if tracks:
        assert kit=='Officer'
        spec['clips']=Clips56.tracks()
    dest=r.path_for(kit)
    mesh=r.asset(dest+'/'+r.classes[kit])
    reference={k:transform(v) for k,v in r.bones(mesh).items()}
    options=u.AnimPoseEvaluationOptions()
    options.set_editor_properties(dict(evaluation_type=u.AnimDataEvalType.COMPRESSED,
        optional_skeletal_mesh=mesh,should_retarget=True,extract_root_motion=False,evaluate_curves=False))
    result=dict(reference=reference,clips={})
    ext=u.AnimPoseExtensions
    clips={k:r.asset(dest+'/Motion/'+Clips56.clip_name(kit,k)) for k in spec['clips']}
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world,'Editor.AsyncAssetCompilationFinishAll')
    for name,row in spec['clips'].items():
        seq=clips[name]
        steps=4 if row.get('speed_cm_s') else (2 if kit=='Hands' else 1)
        samples=[]
        for i in range((row['samples']-1)*steps+1):
            t=min(i/(steps*spec['fps']),seq.get_play_length())
            pose=seq.get_anim_pose_at_time(t,options)
            assert set(reference)==set(map(str,ext.get_bone_names(pose)))
            samples.append({k:transform(ext.get_bone_pose(pose,k,u.AnimPoseSpaces.WORLD)) for k in reference})
        repeat=seq.get_anim_pose_at_time(0.,options)
        assert samples[0]=={k:transform(ext.get_bone_pose(repeat,k,u.AnimPoseSpaces.WORLD)) for k in reference},name
        result['clips'][name]=dict(step=steps,samples=samples)
        print('SFV56 compressed',kit,name,len(samples),'samples')
    target='CompressedTravel.json' if tracks else 'Compressed.json'
    (r.OUT/kit/target).write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf8')


if __name__=='__main__':
    Mode56.guard()
    import os
    if os.environ.get('SFV_DESCENT_STEP')=='travel':
        poses('Officer',True)
    else:
        for subject in ('Hands','Officer'):
            poses(subject)
    print('SFV56 PASS compressed poses')

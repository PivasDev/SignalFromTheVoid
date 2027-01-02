"""Create native visual actors with movable, non-colliding components."""
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import Mode56
import Rig56 as r

sub=u.get_engine_subsystem(u.SubobjectDataSubsystem)
data=u.SubobjectDataBlueprintFunctionLibrary
bl=u.BlueprintEditorLibrary


def blueprint(path,parent=u.Actor):
    if r.lib.does_asset_exist(path):
        result=r.asset(path)
    else:
        folder,name=path.rsplit('/',1)
        factory=u.BlueprintFactory()
        factory.set_editor_property('parent_class',parent)
        result=r.tools.create_asset(name,folder,u.Blueprint,factory)
        assert result,path
    return result


def component(bp,name,cls):
    handles=sub.k2_gather_subobject_data_for_blueprint(bp)
    for handle in handles:
        info=data.get_data(handle)
        if data.is_root_actor(info):
            continue
        obj=data.get_object_for_blueprint(info,bp)
        if isinstance(obj,cls) and obj.get_name().removesuffix('_GEN_VARIABLE')==name:
            return obj
    params=u.AddNewSubobjectParams(parent_handle=handles[0],new_class=cls,blueprint_context=bp)
    handle,reason=sub.add_new_subobject(params)
    assert data.is_handle_valid(handle),str(reason)
    assert sub.rename_subobject(handle,u.Text(name)),name
    obj=data.get_object_for_blueprint(data.get_data(handle),bp)
    assert isinstance(obj,cls),name
    return obj


def visible_only(c):
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('can_ever_affect_navigation',False)
    c.set_editor_property('generate_overlap_events',False)
    c.set_cast_shadow(False)


def bind_motion(bp,kit,names):
    """Keep hard references on the placed BP so all actions travel with its mesh."""
    initial=u.get_default_object(bp.generated_class())
    motion=bl.get_object_reference_type(u.AnimSequence)
    root=r.path_for(kit)+'/Motion/DA_'+kit+'_'
    fields={'Pose'+name:r.asset(root+name) for name in names}
    missing=[]
    for field in fields:
        try:
            initial.get_editor_property(field)
        except Exception:
            missing.append(field)
    for field in missing:
        assert bl.add_member_variable(bp,field,motion),field
    bl.compile_blueprint(bp)
    prototype=u.get_default_object(bp.generated_class())
    for field,clip in fields.items():
        assert isinstance(clip,u.AnimSequence)
        prototype.set_editor_property(field,clip)
        assert prototype.get_editor_property(field)==clip
    r.save(bp)


def vector():
    path=r.path_for('Vector')
    bp=blueprint(path+'/BP_Vector')
    c=component(bp,'Receiver',u.PoseableMeshComponent)
    visible_only(c)
    c.set_skinned_asset_and_update(r.asset(path+'/SK_Vector'))
    hands=r.path_for('Hands')
    if r.lib.does_asset_exist(hands+'/SK_Hands'):
        gloves=component(bp,'Gloves',u.SkeletalMeshComponent)
        visible_only(gloves)
        gloves.set_skinned_asset_and_update(r.asset(hands+'/SK_Hands'))
        gloves.override_animation_data(r.asset(hands+'/Motion/DA_Hands_Lowered'),True,False,0.,1.)
        gloves.set_visibility(False)
        bind_motion(bp,'Hands',('Lowered','Raised','Turn','Press'))
    else:
        bl.compile_blueprint(bp)
        r.save(bp)
    print('SFV56 PASS BP_Vector')


def officer():
    path=r.path_for('Officer')
    bp=blueprint(path+'/BP_Duty')
    c=component(bp,'Uniform',u.SkeletalMeshComponent)
    visible_only(c)
    c.set_skinned_asset_and_update(r.asset(path+'/SK_Officer'))
    c.set_cast_shadow(True)
    c.override_animation_data(r.asset(path+'/Motion/DA_Officer_Idle'),True,True,0.,1.)
    c.set_relative_rotation(u.Rotator(yaw=-90),False,True)
    from Footwork56 import TRACKS
    names=['Idle','Investigate','Challenge','Intercept','Search','Return']
    if r.lib.does_asset_exist(path+'/Motion/DA_Officer_ToGate'):
        names.extend(TRACKS.values())
    bind_motion(bp,'Officer',names)
    print('SFV56 PASS BP_Duty')


if __name__=='__main__':
    Mode56.guard()
    {'vector':vector,'officer':officer}[os.environ['SFV_DESCENT_STEP']]()

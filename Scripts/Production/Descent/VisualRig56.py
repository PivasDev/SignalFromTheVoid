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


def vector():
    path=r.path_for('Vector')
    bp=blueprint(path+'/BP_Vector')
    c=component(bp,'Receiver',u.PoseableMeshComponent)
    visible_only(c)
    c.set_skinned_asset_and_update(r.asset(path+'/SK_Vector'))
    bl.compile_blueprint(bp)
    r.save(bp)
    print('SFV56 PASS BP_Vector')


if __name__=='__main__':
    Mode56.guard()
    {'vector':vector}[os.environ['SFV_DESCENT_STEP']]()

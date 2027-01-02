"""Separate the painted ceiling of room 214 from the woven wallpaper."""
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from Mode56 import guard, CHAPTER
from PostFinish56 import instance, asset

MAP = CHAPTER + '/L_Descent'
MATS = CHAPTER + '/Housing/Materials'
CEILING = MATS + '/MI_HomeCeiling'
PARENT = CHAPTER + '/Transit/Materials/MI_Cast'
VALUES = dict(RoughnessBias=.12, Relief=.26, DetailStrength=.18, Wear=.12, Repeat=2.)
TINT = (1.15, 1.12, 1.06)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)


def shell():
    actor, = [a for a in actors.get_all_level_actors() if a.get_actor_label() == 'HS_Flat214_01']
    component = actor.static_mesh_component
    slot = component.get_material_index('MI_Plaster')
    assert slot >= 0
    return component, slot


def verify_loaded():
    component, slot = shell()
    result = asset(CEILING)
    assert component.get_material(slot) == result
    for name, value in VALUES.items():
        assert abs(u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(result, name)-value) < .001
    walls = component.get_material_index('MI_Paperwall')
    assert walls >= 0 and component.get_material(walls) == asset(MATS+'/MI_Paperwall')


def apply_loaded():
    component, slot = shell()
    previous = list(component.get_materials())
    material = instance(CEILING, PARENT, VALUES, TINT)
    assert previous[slot] in (asset(MATS+'/MI_Paperwall'), material)
    component.set_material(slot, material)
    after = list(component.get_materials())
    assert len(previous) == len(after)
    assert all(a == b for i,(a,b) in enumerate(zip(previous,after)) if i != slot)
    verify_loaded()


if __name__ == '__main__':
    guard()
    assert levels.load_level(MAP)
    step = os.environ.get('SFV_DESCENT_STEP')
    if step == 'apply':
        apply_loaded()
        assert levels.save_current_level()
    elif step == 'verify':
        verify_loaded()
    else:
        raise ValueError(step)
    print('SFV56 PASS HomeFinish', step)

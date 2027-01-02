"""Localized finishing pass for the active Post 04 in L_Descent, UE 5.6.1."""
import json
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from Mode56 import guard, CHAPTER

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'Saved/Descent56'
MAP = CHAPTER + '/L_Descent'
DEST = CHAPTER + '/Checkpoint/Materials'
TRANSIT = CHAPTER + '/Transit/Materials'
ARRIVAL = CHAPTER + '/Arrival/Materials'
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
assets = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary

GLASS = DEST + '/MI_PostGlass'
TRACK = DEST + '/MI_PostTrack'
COUNTER = DEST + '/MI_PostCounter'
PANES = ('AP_Pane_02', 'AP_Pane_03')
GLASS_VALUES = dict(Film=.34, Opacity=.040, Relief=.60)
TRACK_VALUES = dict(Density=.30, Roughness=.60)
COUNTER_VALUES = dict(RoughnessBias=.14, DetailStrength=.32, Repeat=3., MetalScale=.90)
LIGHTS = {'Left window return': 21., 'Post seal return': 7., 'Contact lamp': 2.8}
# The two shelf contacts are local to the exposed steel lip, not to the evidence.
DECALS = (
    ('Post wear dock', ARRIVAL+'/MI_RailWear', (1020., -229., 102.), 0., (.45, 4.8, 24.)),
    ('Post wear return', ARRIVAL+'/MI_RailWear', (1135., -229., 102.), 5., (.45, 4.8, 22.)),
    ('Post traffic dock', TRACK, (1004., -112., 0.), 8., (1.3, 43., 78.)),
    ('Post traffic return', TRACK, (1139., -119., 0.), -14., (1.3, 43., 67.)),
)


def vector(v):
    return [round(float(x), 3) for x in (v.x, v.y, v.z)]


def by_label():
    result = {}
    for actor in actors.get_all_level_actors():
        result.setdefault(actor.get_actor_label(), []).append(actor)
    return result


def unique(index, name):
    matches = index.get(name, [])
    assert len(matches) == 1, (name, len(matches))
    return matches[0]


def asset(path):
    item = assets.load_asset(path)
    assert item, path
    return item


def instance(path, parent, values, tint=None):
    original = asset(parent)
    if assets.does_asset_exist(path):
        item = asset(path)
        assert item.get_editor_property('parent') == original.get_editor_property('parent'), path
    else:
        item = assets.duplicate_asset(parent, path)
        assert item, path
    mel.update_material_instance(item)
    for name, value in values.items():
        mel.set_material_instance_scalar_parameter_value(item, name, value)
        assert abs(mel.get_material_instance_scalar_parameter_value(item, name)-value) < .001, (path, name)
    if tint is not None:
        mel.set_material_instance_vector_parameter_value(item, 'Tint', u.LinearColor(*tint, 1.))
        actual = mel.get_material_instance_vector_parameter_value(item, 'Tint')
        assert max(abs(a-b) for a,b in zip((actual.r, actual.g, actual.b), tint)) < .001, path
    mel.update_material_instance(item)
    assert assets.save_loaded_asset(item, False), path
    return item


def snapshot(index):
    tagged = {}
    for group in index.values():
        for actor in group:
            for tag in actor.tags:
                key = str(tag)
                if key.startswith('Ch01.') or key == 'Lift':
                    p = actor.get_actor_location()
                    r = actor.get_actor_rotation()
                    tagged[key] = [*vector(p), round(r.pitch, 3), round(r.yaw, 3), round(r.roll, 3)]
    lights = sum(isinstance(actor, u.Light) for group in index.values() for actor in group)
    return dict(anchors=tagged, lights=lights, actors=sum(map(len, index.values())))


def verify_loaded(require_contact=True):
    index = by_label()
    for path, values in ((GLASS, GLASS_VALUES), (TRACK, TRACK_VALUES), (COUNTER, COUNTER_VALUES)):
        m = asset(path)
        for name, value in values.items():
            assert abs(mel.get_material_instance_scalar_parameter_value(m, name)-value) < .001, (path, name)
    assert unique(index, 'Wicket lip').static_mesh_component.get_material(0) == asset(COUNTER)
    for name in PANES:
        pane = unique(index, name)
        c = pane.static_mesh_component
        assert c.get_material(0) == asset(GLASS), name
    for name, intensity in LIGHTS.items():
        if name == 'Contact lamp' and not require_contact and name not in index:
            continue
        actor = unique(index, name)
        component = actor.get_component_by_class(u.LightComponent)
        assert abs(component.get_editor_property('intensity')-intensity) < .001, name
        assert not component.get_editor_property('cast_shadows'), name
    for name, material, pos, yaw, size in DECALS:
        actor = unique(index, name)
        c = actor.get_component_by_class(u.DecalComponent)
        assert c.get_editor_property('decal_material') == asset(material), name
        assert vector(actor.get_actor_location()) == list(pos), name
        assert vector(c.get_editor_property('decal_size')) == list(size), name
        assert abs(actor.get_actor_rotation().yaw-yaw) < .01, name
        assert not actor.get_actor_enable_collision(), name
    return snapshot(index)


def apply_loaded(require_contact=True):
    index = by_label()
    before = snapshot(index)
    glass = instance(GLASS, TRANSIT+'/MI_Pane', GLASS_VALUES)
    instance(TRACK, TRANSIT+'/MI_Wheelmark', TRACK_VALUES, (.035, .030, .025))
    counter = instance(COUNTER, TRANSIT+'/MI_Steel', COUNTER_VALUES, (.70, .73, .68))
    lip = unique(index, 'Wicket lip').static_mesh_component
    assert lip.get_material(0) in (asset(DEST+'/MI_Steel'), counter)
    lip.set_material(0, counter)
    for name in PANES:
        c = unique(index, name).static_mesh_component
        assert c.get_material(0) in (asset(TRANSIT+'/MI_Pane'), glass), name
        c.set_material(0, glass)
    for name, intensity in LIGHTS.items():
        if name == 'Contact lamp' and not require_contact and name not in index:
            continue
        component = unique(index, name).get_component_by_class(u.LightComponent)
        assert not component.get_editor_property('cast_shadows'), name
        component.set_editor_property('intensity', intensity)
    added = 0
    for name, material, pos, yaw, size in DECALS:
        if name in index:
            actor = unique(index, name)
            assert isinstance(actor, u.DecalActor), name
        else:
            actor = actors.spawn_actor_from_class(u.DecalActor, u.Vector(*pos),
                                                 u.Rotator(yaw=yaw, pitch=-90.), transient=False)
            actor.set_actor_label(name)
            actor.set_folder_path('B03 Checkpoint/Surface')
            added += 1
        actor.set_actor_location(u.Vector(*pos), False, True)
        actor.set_actor_rotation(u.Rotator(yaw=yaw, pitch=-90.), False)
        actor.set_actor_enable_collision(False)
        c = actor.get_component_by_class(u.DecalComponent)
        c.set_editor_properties(dict(decal_material=asset(material), decal_size=u.Vector(*size),
                                     fade_screen_size=.0005, sort_order=2))
    after = verify_loaded(require_contact)
    assert before['anchors'] == after['anchors'], 'Action anchors changed'
    assert before['lights'] == after['lights'], 'Light-source count changed'
    assert after['actors'] == before['actors']+added, 'Unexpected actor count'
    return dict(before=before, after=after, added=added)


if __name__ == '__main__':
    guard()
    assert levels.load_level(MAP)
    step = os.environ.get('SFV_DESCENT_STEP')
    if step == 'apply':
        result = apply_loaded()
        assert levels.save_current_level()
        (OUT / 'PostFinishApply.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    elif step == 'verify':
        result = verify_loaded()
    else:
        raise ValueError(step)
    print('SFV56 PASS post finish', step)

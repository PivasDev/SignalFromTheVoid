"""Rebuild L_Descent from the authored art sources and the chapter contract."""
import json
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import CheckAnchors
import Mode56
import Transit56

BASE = Mode56.CHAPTER
LEVEL = BASE + '/L_Descent'
ART = ROOT / 'ArtSource/Production'
ARRIVAL = BASE + '/Arrival'
TRANSIT = BASE + '/Transit'
POST = BASE + '/Checkpoint'
OUT = ROOT / 'Saved/Descent56'
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
assets = u.EditorAssetLibrary
maps = u.EditorLoadingAndSavingUtils
vec = u.Vector
loaded = {}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def asset(path):
    if path not in loaded:
        loaded[path] = assets.load_asset(path)
    assert loaded[path], path
    return loaded[path]


def spawn(cls, xyz, name, tag='', yaw=0, folder='', rot=None):
    a = actors.spawn_actor_from_class(cls, vec(*xyz), rot or u.Rotator(yaw=yaw), transient=False)
    assert a, name
    a.set_actor_label(name)
    if tag:
        a.set_editor_property('tags', [tag] if isinstance(tag, str) else tag)
    if folder:
        a.set_folder_path(folder)
    return a


def static(name, path, xyz, yaw=0, solid=True, tag='', folder='', shadow=True, move=False):
    a = spawn(u.StaticMeshActor, xyz, name, tag, yaw, folder)
    c = a.static_mesh_component
    assert c.set_static_mesh(asset(path))
    c.set_mobility(u.ComponentMobility.MOVABLE if move else u.ComponentMobility.STATIC)
    c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
    c.set_editor_property('can_ever_affect_navigation', solid)
    c.set_cast_shadow(shadow)
    return a


def box(name, xyz, dimensions, material, solid=True, tag='', folder='Fittings', yaw=0, shadow=True, move=False):
    a = static(name, '/Engine/BasicShapes/Cube', xyz, yaw, solid, tag, folder, shadow, move)
    a.set_actor_scale3d(vec(*(s/100 for s in dimensions)))
    a.static_mesh_component.set_material(0, asset(material))
    return a


def tr(name, key, xyz, yaw=0, solid=None, folder='B04 Office', tag='', move=False):
    if solid is None:
        solid = bool(modules[key]['hulls'])
    return static(name, TRANSIT+'/Meshes/SM_'+key, xyz, yaw, solid, tag, folder,
                  key not in ('Pane', 'Fluorescent', 'GuardLamp', 'Bundle', 'Drop'), move)


def light(name, xyz, cd, tint, radius, aim=None, rect=None, shadow=False, group='Day', size=11, spec=1., cone=64):
    rotation = (vec(*aim) - vec(*xyz)).rotator() if aim else u.Rotator()
    cls = u.RectLight if rect else u.SpotLight if aim else u.PointLight
    source = spawn(cls, xyz, name, group, folder='Light/'+group, rot=rotation)
    c = source.get_component_by_class(u.LightComponent)
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_editor_properties(dict(intensity_units=u.LightUnits.CANDELAS, intensity=float(cd),
        attenuation_radius=radius, cast_shadows=shadow, specular_scale=spec,
        shadow_bias=.36, shadow_slope_bias=.47, contact_shadow_length=.053 if shadow else 0.,
        shadow_resolution_scale=1.))
    c.set_light_color(u.LinearColor(*tint, 1))
    if rect:
        c.set_editor_properties(dict(source_width=rect[0], source_height=rect[1]))
    else:
        c.set_editor_property('source_radius', size)
        if aim:
            c.set_editor_properties(dict(inner_cone_angle=cone*.53, outer_cone_angle=cone))
    c.set_visibility(group != 'Night')
    return source


def setup(world, stage):
    settings = world.get_world_settings()
    mode = assets.load_blueprint_class(BASE+'/BP_DescentMode')
    assert mode and str(u.get_default_object(mode).get_editor_property('chapter_id')) == 'Ch01'
    settings.set_editor_property('default_game_mode', mode)
    player = spawn(u.PlayerStart, (0, 0, 94), 'B01 Lift', 'Lift')
    player.set_editor_property('player_start_tag', 'Lift')
    for key, (x, y, z, yaw) in CheckAnchors.read_spec(stage).items():
        mark = spawn(u.TargetPoint, (x, y, z), key, key, yaw, 'Actions/'+key.split('.')[1])
        mark.set_actor_enable_collision(False)
        mark.set_actor_hidden_in_game(True)
    # Identical framing, tone curve and world-space AO to Arrival/Lighting.py.
    volume = spawn(u.PostProcessVolume, (200, 0, 160), 'Chapter exposure', folder='Light')
    pp = u.PostProcessSettings()
    for key, value in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,
        auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=-2.62,
        vignette_intensity=.29, bloom_intensity=.52, scene_fringe_intensity=0., film_grain_intensity=0.,
        ambient_occlusion_radius_in_ws=True, ambient_occlusion_radius=45., ambient_occlusion_intensity=.82,
        ambient_occlusion_power=1.6, ambient_occlusion_bias=2.1, ambient_occlusion_mip_blend=.5,
        ambient_occlusion_quality=85., motion_blur_amount=0., film_toe=.49, film_slope=.848).items():
        pp.set_editor_property('override_'+key, True)
        pp.set_editor_property(key, value)
    volume.set_editor_properties(dict(unbound=True, settings=pp))


def verify(stage):
    world = maps.load_map(LEVEL)
    spec = CheckAnchors.read_spec(stage)
    check = CheckAnchors.check_world(u, world, spec)
    assert not check['errors'], check
    placed = actors.get_all_level_actors()
    volume, = [a for a in placed if isinstance(a, u.PostProcessVolume)]
    pp = volume.get_editor_property('settings')
    assert pp.get_editor_property('auto_exposure_method') == u.AutoExposureMethod.AEM_MANUAL
    assert abs(pp.get_editor_property('auto_exposure_bias') + 2.62) < .001
    meshes, lights, decals = {}, [], []
    for actor in placed:
        label = actor.get_actor_label()
        if isinstance(actor, u.StaticMeshActor):
            c = actor.static_mesh_component
            assert c.static_mesh and all(c.get_material(i) for i in range(c.get_num_materials())), label
            assert label not in meshes, label
            meshes[label] = dict(mesh=c.static_mesh.get_name(), xyz=actor.get_actor_location().to_tuple(),
                                 yaw=actor.get_actor_rotation().yaw, solid=c.get_collision_enabled().value in (1, 3))
            if c.mobility == u.ComponentMobility.MOVABLE:
                assert not meshes[label]['solid'], label
        elif isinstance(actor, u.Light):
            lights.append(label)
        elif isinstance(actor, u.DecalActor):
            decals.append(label)
    assert len(meshes) > 180 and len(decals) >= 33
    (OUT / f'{stage}-placed.json').write_text(json.dumps(dict(meshes=meshes, lights=lights, decals=decals,
          check=check), indent=2, ensure_ascii=False)+'\n', encoding='utf8')
    if stage == 'full':
        import Navigation56
        report = Navigation56.verify(world)
        (OUT/'Navigation.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
        print('SFV56 navigation readback', report['routes'])
    print('SFV56 readback', stage, len(meshes), 'meshes', len(lights), 'lights', len(decals), 'decals')


def build(stage):
    import Entrance56
    import Signs56
    world = maps.new_blank_map(False)
    setup(world, stage)
    from types import SimpleNamespace
    b = SimpleNamespace(**globals())
    Entrance56.place(b, stage)
    Signs56.place(b, stage)
    if stage != 'entry':
        Transit56.place(b, stage)
    if stage == 'full':
        import Navigation56
        import Rooms56
        Rooms56.place(b)
        Navigation56.place(b)
        import PostFinish56
        PostFinish56.apply_loaded()
        import HomeFinish56
        HomeFinish56.apply_loaded()
        import AudioLayout56
        AudioLayout56.apply_loaded()
    assert maps.save_map(world, LEVEL)
    if stage == 'full':
        world = maps.load_map(LEVEL)
        report = Navigation56.rebuild(world)
        assert maps.save_map(world, LEVEL)
        print('SFV56 navigation built', report['routes'])


modules = read(ART/'Transit/Modules.json')['assets']
if __name__ == '__main__':
    Mode56.guard()
    step = os.environ.get('SFV_DESCENT_STEP')
    stage = step.split('-')[-1]
    if stage not in CheckAnchors.COUNTS:
        raise ValueError(step)
    if step.startswith('audit-'):
        verify(stage)
    else:
        build(stage)
    print('SFV56 PASS map', step)

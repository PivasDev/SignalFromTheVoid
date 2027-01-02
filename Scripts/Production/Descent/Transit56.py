"""Native Transit source import and B05/B06 placement in the caller's open L_Descent."""
import json
from pathlib import Path
import sys

import unreal as u


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / 'ArtSource/Production/Transit'
BASE = '/Game/SFV/Production/Chapter01/Transit'

import PowerLayout56


def _read(file):
    return json.loads((SOURCE / file).read_text(encoding='utf-8'))


def _helpers():
    # The standalone kits share short module names. Isolate Transit from any
    # already-loaded Arrival/Checkpoint code in this same editor process.
    if not __debug__ or not u.SystemLibrary.get_engine_version().startswith('5.6.1'):
        raise RuntimeError('Transit requires UE 5.6.1 with Python assertions enabled')
    names = ('Run', 'Shaders', 'UnrealKit', 'Stage')
    previous = {name: sys.modules.pop(name) for name in names if name in sys.modules}
    sys.path.insert(0, str(HERE.parent / 'Transit'))
    try:
        import Run
        Run.LAB = SOURCE
        import UnrealKit
        import Stage
        return UnrealKit, Stage
    finally:
        sys.path.pop(0)
        for name in names:
            sys.modules.pop(name, None)
        sys.modules.update(previous)


class _MeshAPI:
    """Resolve the 5.6 EScriptCollisionShapeType spelling only inside this importer."""
    def __getattr__(self, name):
        if name == 'ScriptingCollisionShapeType' and hasattr(u, 'ScriptCollisionShapeType'):
            return u.ScriptCollisionShapeType
        return getattr(u, name)


class _Readback:
    """5.6 may return False for a parameter equal to the inherited value.
    Require the actual parameter and read its resolved value back for every write.
    """
    def __getattr__(self, attr):
        edit = u.MaterialEditingLibrary
        if not attr.startswith('set_material_instance_') or not attr.endswith('_parameter_value'):
            return getattr(edit, attr)
        kind = attr.split('_')[3]

        def set_value(mi, key, value):
            getattr(edit, attr)(mi, key, value)
            resolved = getattr(edit, attr.replace('set_', 'get_', 1))(mi, key)
            if kind == 'texture':
                return resolved == value
            if kind == 'scalar':
                return abs(resolved - value) < 1e-4
            return all(abs(getattr(resolved, c)-getattr(value, c)) < 1e-4 for c in 'rgba')
        return set_value


def import_assets():
    """Write native textures, shaders, instances, meshes, LODs and sockets to BASE."""
    kit, _ = _helpers()
    # UE 5.6's PNG Interchange factory records full workstation filenames.
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.PNG 0')
    spec = _read('Modules.json')
    spec['assets'].pop('Metre')  # Lab-only scale fixture.
    # UnrealKit.surfaces also rewrites the lab's Instances.json. Use its texture
    # settings and graph builder directly to leave the checked-in source read-only.
    maps = {}
    spec['fields']['Transit'] = dict(span=2048, maps={'M': _read('Contact/Bake.json')})
    for key, field in spec['fields'].items():
        maps[key] = {}
        for suffix in field['maps']:
            folder = 'Contact' if key == 'Transit' else 'Textures'
            path = SOURCE / folder / f'T_{key}_{suffix}.png'
            tex = kit.take(path, BASE + '/Textures', u.Texture2D)
            tex.set_editor_properties(dict(
                compression_settings=kit.compression[suffix], srgb=suffix == 'BC',
                flip_green_channel=False, never_stream=False,
                mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
            assert kit.save(tex, False), path
            maps[key][suffix] = tex
    kit.Shaders.mel = _Readback()
    instances = kit.Shaders.build(BASE, spec, maps)
    kit.u = _MeshAPI()
    kit.meshes(BASE, spec)
    for key, asset in spec['assets'].items():
        mesh = kit.load(BASE + '/Meshes/SM_' + key)
        count = (kit.reader.get_simple_collision_count if key in ('Floor', 'Ceiling')
                 else kit.reader.get_convex_collision_count)
        assert count(mesh) == len(asset['hulls']), (key, count(mesh), len(asset['hulls']))
    print('Transit56 imported', len(spec['assets']), 'meshes,', len(instances), 'instances', flush=True)


def ground():
    """The source-kit ground is local to the lab and includes its closed-off rooms."""
    lib = u.EditorAssetLibrary
    mel = u.MaterialEditingLibrary
    tools = u.AssetToolsHelpers.get_asset_tools()
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.PNG 0')
    source = HERE.parents[2]/'Saved/Descent56/Source/Textures/T_TransitFeet_M.png'
    task = u.AssetImportTask()
    task.set_editor_properties(dict(filename=str(source), destination_path=BASE+'/Textures',
                                    automated=True, save=False, replace_existing=True))
    tools.import_asset_tasks([task])
    tex, = task.get_objects()
    assert [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()] == [2048, 1024]
    tex.set_editor_properties(dict(compression_settings=u.TextureCompressionSettings.TC_MASKS, srgb=False,
                                    flip_green_channel=False, never_stream=False))
    assert lib.save_loaded_asset(tex, False)
    path, name = BASE+'/Materials', 'MI_TransitFeet'
    material = lib.load_asset(path+'/'+name) if lib.does_asset_exist(path+'/'+name) else (
        tools.create_asset(name, path, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()))
    mel.set_material_instance_parent(material, lib.load_asset(path+'/MI_Ground'))
    mel.set_material_instance_texture_parameter_value(material, 'Contact', tex)
    mel.set_material_instance_vector_parameter_value(material, 'Center', u.LinearColor(2300, 400, 0, 1))
    mel.update_material_instance(material)
    assert lib.save_loaded_asset(material, False)
    assert mel.get_material_instance_texture_parameter_value(material, 'Contact') == tex
    assert mel.get_material_instance_vector_parameter_value(material, 'Center').g == 400


def place(b, stage):
    """Use one UE world, one exposure volume and the existing, post-owned seam."""
    from Power56 import furnish
    layout = _read('Layout.json')
    lights = _read('Lights.json')
    origin = layout['originUE']
    assert len(lights) == 30
    rows = list(PowerLayout56.parts(stage))
    assert len(rows) == len({row['id'] for row in rows})
    for row in rows:
        key, xyz, name, tag = row['key'], row['at'], row['id'], row['tag']
        folder = 'B06 Power' if xyz[1] > 305 else 'B05 Transit'
        if xyz[0] > 2810:
            folder = 'B09 Junction'
        moving = tag in ('Door', 'Handle', 'Gate05', 'Gate10', 'Wheel10', 'Door07', 'Handle07')
        solid = bool(b.modules[key]['hulls']) and not moving
        tags = [key, 'Transit'] + ([tag] if tag else [])
        actor = b.tr('TR_'+name, key, xyz, row['yaw'], solid, folder, tags, moving)
        if 'scale' in row:
            actor.set_actor_scale3d(b.vec(*row['scale']))
        c = actor.static_mesh_component
        c.set_receives_decals(key in ('Floor', 'Wall180', 'Join', 'Observation', 'Portal', 'Wall80', 'Corner'))
        if key in ('Leaf', 'Wheel'):
            c.set_forced_lod_model(1)
        for src, dst in row['swap'].items():
            slot = c.get_material_index('MI_' + src)
            assert slot >= 0, (key, src)
            c.set_material(slot, b.asset(BASE + '/Materials/MI_' + dst))

    # Each kit frame is 126 x 222 cm. Recess each 18 mm sill and inset its liners.
    trim = BASE + '/Materials/MI_Iron'
    for x, y, axis in ((2300, 300, 1), (2700, -100, 1), (2800, 100, 0), (3200, 0, 0)):
        for side in (-1, 1):
            xyz = [x, y, 110]
            xyz[1-axis] += side * 61.5
            size = [3., 3., 220.]
            size[axis] = 19.8
            b.box(f'Jamb liner {x} {side}', xyz, size, trim, folder='B05 Transit/Liners')
        size = [126., 126., 2.]
        size[axis] = 19.8
        b.box(f'Head liner {x}', (x, y, 221), size, trim, folder='B05 Transit/Liners')

    for i, row in enumerate(layout['decals']):
        point = [a+d for a, d in zip(row['at'], origin)]
        key = row['key']
        if key == 'Ground':
            key = 'TransitFeet'
            point = [2300, 400, 0]
        if key == 'Rust' and point[0] == 1474:
            point[1] -= 13
        if key == 'Chip' and point[0] == 1539:
            point[1] -= 13
        if key == 'Wheelmark' and point[0] == 1890:
            point[0] = 1940
        if key == 'Chip' and point[0] == 1493:
            point[0] = 1508
        a = b.spawn(u.DecalActor, point, f'TR Mark {i:02} {key}', folder='B05 Transit/Surface',
                    rot=u.Rotator(yaw=row['yaw'], pitch=row['pitch']))
        a.get_component_by_class(u.DecalComponent).set_editor_properties(dict(
            decal_material=b.asset(BASE+'/Materials/MI_'+key), decal_size=b.vec(*row['size']),
            fade_screen_size=.0005, sort_order=row['priority']))

    # The amber board lamps move with the operating face and stay on under reserve.
    edits = {'Switchboard': ((2202, 570, 271), (2125, 570, 47)),
             'Amber meter wash': ((2167, 563, 180), None),
             'Inside bounce': ((1828, 619, 143), None)}
    for light in lights:
        label = light.pop('label')
        for field in ('p', 'aim'):
            if light[field]:
                light[field] = [a+d for a, d in zip(light[field], origin)]
        if label in edits:
            light['p'], light['aim'] = edits[label]
        if stage=='full' and label=='Lock':
            # Keep the fill away from the stop gesture and the extended hand.
            light.update(p=(2950,44,208),cd=19.,size=47)
        b.light('TR '+label, light.pop('p'), light.pop('cd'), light.pop('color'), **light)
    furnish(b, stage)
    print('SFV56 Transit', len(layout['items']), 'source instances,', len(PowerLayout56.SEAM),
          'shared with checkpoint,', len(rows), 'kit parts,', len(layout['decals']), 'decals,', len(lights), 'lights')

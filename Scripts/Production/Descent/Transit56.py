"""Native Transit source import and B05/B06 placement in the caller's open L_Descent."""
import json
from pathlib import Path
import sys

import unreal as u


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / 'ArtSource/Production/Transit'
BASE = '/Game/SFV/Production/Chapter01/Transit'

# CP Fabric and Portals already provide both skins, the 120 x 220 cm liner and sill.
# Keep the wall-mounted plate, lamp and cable terminal on the east skin at X=1410.
CP_SEAM = {
    'Corner_01', 'Corner_03', 'Join_19', 'Wall180_15',
    'Portal_03', 'Jamb_03', 'Sill_03', 'Leaf_03', 'Lever_03',
    'Skirt100_01', 'Skirt117_01', 'Skirt17_01',
}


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


def place(box):
    """Place once in an open world. Return new actors keyed by their editor labels."""
    kit, stage = _helpers()
    spec = _read('Modules.json')['assets']
    origin = stage.plan['originUE']
    assert origin == [1400, 100, 0]
    created = {}
    spawn_local = stage.spawn  # Uses EditorActorSubsystem, never loads/saves a map.

    def spawn(kind, p, label, yaw=0, tag='', rot=None):
        label = 'TR_' + label.replace(' ', '_')
        at = [a + b for a, b in zip(origin, p)]
        actor = spawn_local(kind, at, label, yaw, tag, rot)
        actor.set_folder_path('B06 Power' if at[1] > 305 else 'B05 Transit')
        if tag == 'Night':
            actor.set_actor_hidden_in_game(True)
        created[label] = actor
        return actor

    for row in stage.plan['items']:
        if row['id'] in CP_SEAM:
            continue
        key = row['key']
        assert row['at'][0] > 0, row['id']
        at = row['at'].copy()
        if row['id'] in ('Leaf_01','Lever_01'):
            # Offset the hinge and its attached lever together to clear the
            # 120 cm passage even with the open slab's 69 mm pivot offset.
            at[0] -= 6.0
        if row['id'] == 'Sill_01':
            # Recess the complete 18 mm steel threshold in the floor. Keep the
            # tread and its original UCX proud by 3 mm rather than a full step.
            at[2] -= 1.5
        actor = spawn(u.StaticMeshActor, at, row['id'], row['yaw'], row['tag'])
        if row['id'] == 'Grille_01':
            actor.set_editor_property('tags',['Ch01.Transit.Speaker'])

        c = actor.static_mesh_component
        assert c.set_static_mesh(kit.load(BASE + '/Meshes/SM_' + key)), row['id']
        movable = row['tag'] in ('Door', 'Handle')
        c.set_mobility(u.ComponentMobility.MOVABLE if movable else u.ComponentMobility.STATIC)
        solid = bool(spec[key]['hulls'])
        c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
        c.set_editor_property('can_ever_affect_navigation', solid)
        c.set_cast_shadow(key not in ('Pane', 'Fluorescent', 'GuardLamp', 'Bundle', 'Drop'))
        c.set_receives_decals(key in ('Floor', 'Wall180', 'Join', 'Observation', 'Portal', 'Wall80', 'Corner'))
        for src, dst in row['swap'].items():
            slot = c.get_material_index('MI_' + src)
            assert slot >= 0, (key, src)
            c.set_material(slot, kit.load(BASE + '/Materials/MI_' + dst))

    # Fit the 126 x 222 kit frame to the same 120 x 220 clear opening as CP.
    # Return faces stop short of the hinge, leaving the open leaf unobstructed.
    trim = BASE + '/Materials/MI_Iron'
    for side in (-1, 1):
        box(f'PW jamb liner {side}', (2300 + side*61.5, 300, 110),
            (3, 19.8, 220), trim, folder='B06 Power')
    box('PW head liner', (2300, 300, 221), (126, 19.8, 2), trim, folder='B06 Power')

    for index, row in enumerate(stage.plan['decals']):
        # The lab's Ground sheet contains the removed door and uses lab-world XY.
        if row['key'] == 'Ground':
            continue
        rot = u.Rotator(yaw=row['yaw'], pitch=row['pitch'])
        at = row['at'].copy()
        # Keep the first tyre track and wall chips entirely on the Transit side.
        if row['key'] == 'Wheelmark' and at[0] == 490:
            at[0] = 540
        if row['key'] == 'Chip' and at[0] == 93:
            at[0] = 108
        actor = spawn(u.DecalActor, at, f"Mark_{index:02d}_{row['key']}", rot=rot)
        decal = actor.get_component_by_class(u.DecalComponent)
        decal.set_editor_properties(dict(
            decal_material=kit.load(BASE + '/Materials/MI_' + row['key']),
            decal_size=u.Vector(*row['size']), fade_screen_size=.0005, sort_order=row['priority']))

    # Stage.lamp computes each direction in local space, then calls spawn.
    # Reuse only the local emitters, including the hidden Night group.
    stage.spawn = spawn
    for light in _read('Lights.json'):
        stage.lamp(light.pop('label'), **light)
    print('Transit56 placed', len(created), 'actors', flush=True)
    return created

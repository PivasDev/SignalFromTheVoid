"""Native Post56 import and second-process readback. Only for a disposable Saved/Post56/Lab*."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = ROOT / 'Saved/Post56'
LAB = BASE / os.environ['POST56_LAB']
SOURCE = BASE / os.environ['POST56_EXPORT']
STEP = os.environ['POST56_STEP']
IMPORT = LAB / 'Import'
CONTACT = BASE / 'Contact56/T_PostContact.png'
CONTACT_SHA = 'f91f13a5b6f8ae31fde7130ee72655e24614b93473210f5c054848b123024e6a'
DEST = '/Game/SFV/Production/Chapter01/Checkpoint'
LEVEL = DEST + '/QA/L_Post56'

# Never save assets in the team project, in the template or in the 5.9 archive.
def guard():
    def actual(file):
        return Path(u.Paths.convert_relative_path_to_full(file)).resolve()

    if (not __debug__ or not re.fullmatch(r'Lab[A-Za-z0-9_]{0,20}', LAB.name)
            or LAB.parent != BASE or SOURCE.parent != BASE or SOURCE.name not in ('Frame', 'Original', 'Sealed')
            or STEP not in ('import', 'verify')
            or actual(u.Paths.get_project_file_path()) != LAB / 'Post56.uproject'
            or actual(u.Paths.project_content_dir()) != LAB / 'Content'
            or not u.SystemLibrary.get_engine_version().startswith('5.6.1-44394996+')):
        raise RuntimeError('Wrong Post56 location, engine or action')
    if STEP == 'import' and (LAB / 'Content/SFV').exists():
        raise RuntimeError('Use a fresh lab for import')
    for path in (LAB / 'Content', LAB / 'Saved', IMPORT, SOURCE):
        if path.resolve() != path or any(p.resolve() != p for p in path.rglob('*')):
            raise RuntimeError('Redirected path: ' + str(path))


guard()
assert CONTACT.resolve() == CONTACT and hashlib.sha256(CONTACT.read_bytes()).hexdigest() == CONTACT_SHA
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / 'QA'))
import ImportLab as lib

lib.u = u  # Reuse only the shared asset task and graph helpers.
data = json.loads((SOURCE / 'Source.json').read_text(encoding='utf-8'))
assert data['blendSHA256'] == '23ca4064725623c7de1b3d4fa2f985ecfaadf222aeecb3adaff2c676d21af748'
assert data.get('windowCollision') == ('frame' if SOURCE.name != 'Original' else None)
assert data.get('sideDoorCollision') == ('frame' if SOURCE.name == 'Sealed' else None)
assert set(data['meshes']) == {'SM_Fabric', 'SM_Returns', 'SM_Portals', 'SM_Sash', 'SM_Windows'}
assert data['contact'] == 'Textures/T_PostContact.png' and data['meter']['name'] == 'SM_Meter'
assert len(data['maps']) == 16
for subject, paths in data['maps'].items():
    assert re.fullmatch(r'[A-Za-z0-9]+', subject)
    assert paths == {key: f'Textures/T_{subject}_{key}.png' for key in ('BC', 'N', 'ORM')}

mel = u.MaterialEditingLibrary
assets = u.EditorAssetLibrary
reader = u.get_default_object(u.StaticMeshEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
compression = u.TextureCompressionSettings
channels = {'BC': compression.TC_DEFAULT, 'N': compression.TC_NORMALMAP, 'ORM': compression.TC_MASKS}
report = dict(engine=u.SystemLibrary.get_engine_version(), source=SOURCE.name, contactSHA256=CONTACT_SHA,
              materials={}, instances={}, meshes={}, textures={})


def local_input(rel):
    # UAssetImportData makes game imports portable when they live under ProjectDir.
    # Keep the mirror outside Content and leave the Blender output untouched.
    path = IMPORT / rel
    src = CONTACT if rel == data['contact'] else SOURCE / rel
    if STEP == 'import' and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, path)
    assert path.is_file() and path.read_bytes() == src.read_bytes(), rel
    return path


def check_filename(asset, path):
    meta = asset.get_editor_property('asset_import_data')
    original = u.Paths.convert_relative_path_to_full(meta.get_first_filename())
    assert Path(original).resolve() == path, (asset.get_name(), original)


def texture(rel, key):
    path = local_input(rel)
    directory = DEST + '/Textures'
    if STEP == 'import':
        tex = lib.import_asset(path, directory, u.Texture2D)
        tex.set_editor_properties(dict(srgb=key == 'BC', compression_settings=channels[key],
                                       flip_green_channel=False, never_stream=rel == data['contact']))
        assert assets.save_loaded_asset(tex, False), rel
    else:
        tex = assets.load_asset(directory + '/' + path.stem)
    check_filename(tex, path)
    size = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    png = path.read_bytes()[:24]
    assert size == [int.from_bytes(png[i:i+4], 'big') for i in (16, 20)], (path.name, size)
    assert tex.srgb == (key == 'BC') and tex.compression_settings == channels[key], rel
    assert not tex.get_editor_property('flip_green_channel')
    assert tex.get_editor_property('mip_gen_settings') != u.TextureMipGenSettings.TMGS_NO_MIPMAPS
    assert tex.get_editor_property('never_stream') == (rel == data['contact'])
    report['textures'][path.stem] = dict(size=size, srgb=tex.srgb, compression=channels[key].name)
    return tex


def materials():
    maps = {name: {key: texture(path, key) for key, path in paths.items()}
            for name, paths in data['maps'].items()}
    contact = texture(data['contact'], 'ORM')
    prop = u.MaterialProperty
    if STEP == 'import':
        surface = lib.master(DEST, 'M_Surface', report, maps['Plaster'])
        bc = mel.get_material_property_input_node(surface, prop.MP_BASE_COLOR)
        uv = mel.create_material_expression(surface, u.MaterialExpressionTextureCoordinate, -1040, -700)
        uv.set_editor_property('coordinate_index', 1)
        shade = mel.create_material_expression(surface, u.MaterialExpressionTextureSample, -780, -700)
        shade.set_editor_properties(dict(texture=contact, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS))
        mix = mel.create_material_expression(surface, u.MaterialExpressionMultiply, -250, -300)
        assert mel.connect_material_expressions(uv, '', shade, 'UVs')
        assert mel.connect_material_expressions(bc, '', mix, 'A')
        assert mel.connect_material_expressions(shade, 'R', mix, 'B')
        assert mel.connect_material_property(mix, '', prop.MP_BASE_COLOR)
        assert assets.save_loaded_asset(surface, False)
        glass = lib.master(DEST, 'M_WiredGlass', report, maps['Haze'])
        glass.set_editor_properties(dict(
            blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
            translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING))
        dirt = mel.get_material_property_input_node(glass, prop.MP_ROUGHNESS)
        opacity = mel.create_material_expression(glass, u.MaterialExpressionMultiply, -210, 390)
        opacity.set_editor_property('const_b', .45)
        assert mel.connect_material_expressions(dirt, 'R', opacity, 'A')
        assert mel.connect_material_property(opacity, '', prop.MP_OPACITY)
        assert assets.save_loaded_asset(glass, False)
    else:
        surface, glass = [assets.load_asset(DEST + '/Materials/' + k) for k in ('M_Surface', 'M_WiredGlass')]
    assert glass.get_editor_property('blend_mode') == u.BlendMode.BLEND_TRANSLUCENT
    assert mel.get_num_material_expressions(surface) == 6 and mel.get_num_material_expressions(glass) == 4
    assert isinstance(mel.get_material_property_input_node(glass, prop.MP_OPACITY), u.MaterialExpressionMultiply)
    assert isinstance(mel.get_material_property_input_node(surface, prop.MP_BASE_COLOR), u.MaterialExpressionMultiply)
    # A NullRHI commandlet has no compiled shader resource. Read the saved graph itself.
    bc, shade = mel.get_inputs_for_material_expression(
        surface, mel.get_material_property_input_node(surface, prop.MP_BASE_COLOR))
    assert str(bc.get_editor_property('parameter_name')) == 'BC'
    assert shade.get_editor_property('texture') == contact
    uv = mel.get_inputs_for_material_expression(surface, shade)[0]
    assert isinstance(uv, u.MaterialExpressionTextureCoordinate)
    assert uv.get_editor_property('coordinate_index') == 1
    result = {}
    for subject, textures in maps.items():
        name = 'MI_' + subject
        parent = glass if subject == 'Haze' else surface
        if STEP == 'import':
            item = u.AssetToolsHelpers.get_asset_tools().create_asset(
                name, DEST + '/Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(item, parent)
            for channel, tex in textures.items():
                # UE 5.6.1 MaterialEditingLibrary.cpp leaves bResult false even after
                # setting the texture. Verify the actual value here and after reload.
                mel.set_material_instance_texture_parameter_value(item, channel, tex)
            mel.update_material_instance(item)
            assert assets.save_loaded_asset(item, False), name
        else:
            item = assets.load_asset(DEST + '/Materials/' + name)
        assert item.get_editor_property('parent') == parent, name
        for channel, tex in textures.items():
            assert mel.get_material_instance_texture_parameter_value(item, channel) == tex, name
        result[name] = item
    return result


def meshes(mats):
    opts = u.FbxImportUI()
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if STEP == 'import':
        # Preserve the explicit slots, transforms, artist normals, UV0/UV1 and UCX.
        u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
        opts.set_editor_properties(dict(import_mesh=True, import_as_skeletal=False, import_materials=False,
                                        import_textures=False, automated_import_should_detect_type=False,
                                        mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
        opts.static_mesh_import_data.set_editor_properties(dict(
            combine_meshes=True, auto_generate_collision=False, one_convex_hull_per_ucx=True,
            generate_lightmap_u_vs=False, build_nanite=False, reorder_material_to_fbx_order=True,
            normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    result = {}
    for name, spec in {**data['meshes'], 'SM_Meter': data['meter']}.items():
        meter = name == 'SM_Meter'
        directory = DEST + ('/QA' if meter else '/Meshes')
        if STEP == 'import':
            mesh = lib.import_asset(local_input('FBX/' + name + '.fbx'), directory, u.StaticMesh, opts)
            for i, entry in enumerate(mesh.get_editor_property('static_materials')):
                if not meter:
                    mesh.set_material(i, mats[str(entry.material_slot_name)])
            # UV1 stores contact shading. This dynamic-light fixture never uses baked lighting.
            mesh.set_editor_property('light_map_coordinate_index', 0)
            assert assets.save_loaded_asset(mesh, False), name
        else:
            mesh = assets.load_asset(directory + '/' + name)
        check_filename(mesh, local_input('FBX/' + name + '.fbx'))
        settings = reader.get_lod_build_settings(mesh, 0)
        assert not settings.recompute_normals and not settings.generate_lightmap_u_vs, name
        assert not mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
        assert mesh.get_num_lods() == 1 and mesh.get_editor_property('light_map_coordinate_index') == 0
        slots = [str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
        if not meter:
            # Slot indices are part of the G03 handoff. A permutation changes section overrides.
            assert slots == spec['slots'], (name, slots, spec['slots'])
            assert all(mesh.get_material(i) == mats[s] for i, s in enumerate(slots)), name
            indices = [reader.get_lod_material_slot(mesh, 0, i) for i in range(mesh.get_num_sections(0))]
            assert set(indices) == set(range(len(slots))), (name, indices, slots)
        bb = mesh.get_bounding_box()
        size = [round(v, 4) for v in (bb.max - bb.min).to_tuple()]
        actual = dict(size=size, triangles=mesh.get_num_triangles(0),
                      uv=reader.get_num_uv_channels(mesh, 0), hulls=reader.get_convex_collision_count(mesh),
                      slots=slots)
        print('POST56 mesh', name, actual)
        assert actual['uv'] == (1 if meter else 2) and actual['hulls'] == spec['hulls'], name
        assert actual['triangles'] == spec['tri'], (name, spec['tri'], actual)
        if meter:
            assert all(abs(x-100) <= .01 for x in size), size
        else:
            result[name] = mesh
        report['meshes'][name] = actual
    return result


def spawn(cls, xyz, label):
    actor = actors.spawn_actor_from_class(cls, u.Vector(*xyz), u.Rotator(), transient=False)
    assert actor, label
    actor.set_actor_label(label)
    return actor


def create_level(items):
    world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
    for name, mesh in items.items():
        spec = data['meshes'][name]
        actor = spawn(u.StaticMeshActor, spec['at'], name)
        c = actor.static_mesh_component
        assert c.set_static_mesh(mesh)
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_collision_profile_name('BlockAll' if spec['hulls'] else 'NoCollision')
        c.set_cast_shadow(name != 'SM_Windows')
    spawn(u.PlayerStart, (790, 0, 93), 'Entry')
    # Functional illumination for the visibility smoke test only.
    for i, p in enumerate(((718, 15, 233), (1040, -32, 269), (1260, 60, 258),
                           (1040, -443, 235), (1640, 0, 240))):
        light = spawn(u.PointLight, p, f'QA_{i}').get_component_by_class(u.PointLightComponent)
        light.set_mobility(u.ComponentMobility.MOVABLE)
        light.set_editor_properties(dict(intensity_units=u.LightUnits.CANDELAS, intensity=85.,
                                         attenuation_radius=475., source_radius=14., cast_shadows=True))
    post = spawn(u.PostProcessVolume, (1100, 0, 140), 'Fixed exposure')
    settings = u.PostProcessSettings()
    for key, value in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,
                           auto_exposure_apply_physical_camera_exposure=False,
                           auto_exposure_bias=-2.2, motion_blur_amount=0.).items():
        settings.set_editor_property('override_' + key, True)
        settings.set_editor_property(key, value)
    post.set_editor_properties(dict(unbound=True, settings=settings))
    assert u.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
    return world


def main():
    if STEP == 'import':
        # Interchange embeds absolute filenames as Factory node IDs for PNG in 5.6.1.
        world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
        u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.PNG 0')
    items = meshes(materials())
    world = (create_level(items) if STEP == 'import'
             else u.EditorLoadingAndSavingUtils.load_map(LEVEL))
    assert world and world.get_path_name() == LEVEL + '.L_Post56'
    all_actors = actors.get_all_level_actors()
    assert len([a for a in all_actors if isinstance(a, u.PlayerStart)]) == 1
    seen = set()
    for actor in all_actors:
        assert not isinstance(actor, u.BlockingVolume)
        for c in actor.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh:
                continue
            name = c.static_mesh.get_name()
            assert name not in seen and c.static_mesh == items[name]
            spec = data['meshes'][name]
            assert c.get_world_scale() == u.Vector(1, 1, 1) and c.get_world_rotation() == u.Rotator()
            assert max(abs(a-b) for a, b in zip(c.get_world_location().to_tuple(), spec['at'])) < .01
            assert str(c.get_collision_profile_name()) == ('BlockAll' if spec['hulls'] else 'NoCollision')
            seen.add(name)
    assert seen == set(items)
    assert len(report['textures']) == 49
    for key in ('materials', 'instances'):
        report.pop(key)
    target = LAB / 'Saved' / (STEP + '.json')
    if STEP == 'verify':
        references = [p for p in (LAB / 'Saved/import.json', LAB / 'Saved/Expected56.json') if p.is_file()]
        assert len(references) == 1, 'Expected one local import or received reference'
        assert report == json.loads(references[0].read_text(encoding='utf-8')), 'Reload mismatch'
    target.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('POST56 PASS', STEP, SOURCE.name, len(items), 'assemblies, meter, 49 textures, 16 instances')


try:
    main()
except Exception:
    # Report a commandlet error without retaining exception frames containing UObjects at shutdown.
    import traceback
    u.log_error(traceback.format_exc())
finally:
    del actors, reader, lib.u

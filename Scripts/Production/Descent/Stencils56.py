"""Import diegetic lettering without redistributing the native font."""
from pathlib import Path
import unreal as u
import Mode56
import Signs56

HERE = Path(__file__).resolve().parent
BASE = Mode56.CHAPTER + '/Checkpoint'
ART = HERE.parents[2] / 'Saved/Descent56/Source/FBX'
lib = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary


def material(texture, name='M_Stencil', path=BASE+'/Materials', pigment=(.724, .668, .479)):
    m = lib.load_asset(path+'/'+name) if lib.does_asset_exist(path+'/'+name) else (
        u.AssetToolsHelpers.get_asset_tools().create_asset(name, path, u.Material, u.MaterialFactoryNew()))
    mel.delete_all_material_expressions(m)
    m.set_editor_property('blend_mode', u.BlendMode.BLEND_OPAQUE)
    mask = mel.create_material_expression(m, u.MaterialExpressionTextureSampleParameter2D, -485, 290)
    mask.set_editor_properties(dict(parameter_name='Letters', texture=texture,
                                    sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS))
    color = mel.create_material_expression(m, u.MaterialExpressionConstant3Vector, -475, -200)
    color.set_editor_property('constant', u.LinearColor(*pigment, 1))
    for i, (pin, level) in enumerate(((u.MaterialProperty.MP_SPECULAR, .076), (u.MaterialProperty.MP_ROUGHNESS, .78))):
        value = mel.create_material_expression(m, u.MaterialExpressionConstant, -312, -32+127*i)
        value.set_editor_property('r', level)
        assert mel.connect_material_property(value, '', pin)
    assert mel.connect_material_property(color, '', u.MaterialProperty.MP_BASE_COLOR)
    assert mel.connect_material_property(mask, 'R', u.MaterialProperty.MP_OPACITY_MASK)
    m.set_editor_properties(dict(blend_mode=u.BlendMode.BLEND_MASKED, two_sided=True, opacity_mask_clip_value=.26))
    mel.recompile_material(m)
    assert lib.save_loaded_asset(m, False)
    return m


def import_assets(world, texture):
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
    ink = material(texture)
    opts = u.FbxImportUI()
    opts.set_editor_properties(dict(import_mesh=True, import_as_skeletal=False, import_materials=False,
                                    import_textures=False, automated_import_should_detect_type=False,
                                    mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
    opts.static_mesh_import_data.set_editor_properties(dict(
        combine_meshes=True, auto_generate_collision=False, generate_lightmap_u_vs=False, build_nanite=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    for name, (_, _, faces) in Signs56.GROUPS.items():
        task = u.AssetImportTask()
        task.set_editor_properties(dict(filename=str(ART/(name+'.fbx')), destination_path=BASE+'/Meshes',
                                         automated=True, save=False, replace_existing=True, options=opts))
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh, = task.get_objects()
        assert mesh.get_num_triangles(0) == 2*len(faces), mesh
        assert str(mesh.get_editor_property('static_materials')[0].material_slot_name) == 'MI_Stencil'
        mesh.set_material(0, ink)
        mesh.set_editor_property('light_map_coordinate_index', 0)
        assert lib.save_loaded_asset(mesh, False)

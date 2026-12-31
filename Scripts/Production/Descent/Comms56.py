"""Static mesh importer for SFV-026. Always verify the FBX dimensions in UE units."""
import json
from pathlib import Path

import unreal as u


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / 'Saved/Descent56/Exchange'
BASE = '/Game/SFV/Production/Chapter01'
DEST = BASE+'/Communications'
CHECKPOINT = BASE+'/Checkpoint/Materials/'
TRANSIT = BASE+'/Transit'
lib = u.EditorAssetLibrary



def asset(path):
    item = lib.load_asset(path)
    assert item, path
    return item


def import_meshes(source, destination, spec, mats):
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
    reader = u.get_default_object(u.StaticMeshEditorSubsystem)
    for name, row in spec.items():
        path = source/'FBX'/(name+'.fbx')
        opts = u.FbxImportUI()
        opts.set_editor_properties(dict(import_mesh=True, import_as_skeletal=False, import_materials=False,
                                        import_textures=False, automated_import_should_detect_type=False,
                                        mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
        opts.static_mesh_import_data.set_editor_properties(dict(
            combine_meshes=True, auto_generate_collision=False, one_convex_hull_per_ucx=True,
            generate_lightmap_u_vs=False, build_nanite=False, reorder_material_to_fbx_order=True,
            normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
        task = u.AssetImportTask()
        task.set_editor_properties(dict(filename=str(path), destination_path=destination+'/Meshes', automated=True,
                                        save=False, replace_existing=True, replace_existing_settings=True,
                                        options=opts))
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh, = task.get_objects()
        assert isinstance(mesh,u.StaticMesh)
        slots = [str(m.material_slot_name) for m in mesh.get_editor_property('static_materials')]
        assert slots == row['slots'], (name, slots)
        for i, key in enumerate(slots):
            material = mats.get(key) or asset(CHECKPOINT+key)
            mesh.set_material(i,material)
            assert mesh.get_material(i) == material
        mesh.set_editor_property('light_map_coordinate_index',0)
        settings = reader.get_lod_build_settings(mesh,0)
        settings.set_editor_property('use_full_precision_u_vs',True)
        reader.set_lod_build_settings(mesh,0,settings)
        assert lib.save_loaded_asset(mesh,False)
        meta = mesh.get_editor_property('asset_import_data')
        assert Path(u.Paths.convert_relative_path_to_full(meta.get_first_filename())).resolve() == path
        assert reader.get_num_uv_channels(mesh,0) == 2, name
        assert reader.get_convex_collision_count(mesh) == row['hulls'], name
        assert mesh.get_num_triangles(0) == row['tri'], (name,mesh.get_num_triangles(0),row['tri'])
        bb = mesh.get_bounding_box()
        size = (bb.max-bb.min).to_tuple()
        assert all(abs(a-b)<.05 for a,b in zip(size,row['size'])), (name, size, row['size'])
        print('SFV56 import',name,row['tri'],'tri',row['hulls'],'UCX')

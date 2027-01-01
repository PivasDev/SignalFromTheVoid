"""Import chapter rigs and close-up materials in the map owner's UE 5.6.1 copy."""
from pathlib import Path
import math
import unreal as u
import Mode56

OUT = Path(__file__).resolve().parents[3] / 'Saved/Descent56'
BASE = Mode56.CHAPTER
lib = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary
prop = u.MaterialProperty
tools = u.AssetToolsHelpers.get_asset_tools()
editor = u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
classes = {'Vector':'SK_Vector', 'Hands':'SK_Hands', 'Officer':'SK_Officer'}


def asset(path):
    assert lib.does_asset_exist(path),path
    result = lib.load_asset(path)
    assert result and result.get_path_name().split('.')[0]==path,path
    return result


def factory(folder, name, cls, fac):
    if lib.does_asset_exist(folder+'/'+name):
        obj=asset(folder+'/'+name)
    else:
        obj=tools.create_asset(name,folder,cls,fac())
    assert isinstance(obj,cls),name
    return obj


def save(obj):
    assert lib.save_loaded_asset(obj,False),obj.get_name()
    return obj


def path_for(kit):
    assert kit in classes
    return BASE+'/'+kit


def importer(path, dest, kind, opts=None, name=''):
    assert path.is_relative_to(OUT) and path.resolve()==path and path.is_file(),path
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.'+path.suffix[1:].upper()+' 0')
    task=u.AssetImportTask()
    task.set_editor_properties(dict(filename=str(path), destination_path=dest, automated=True,
                                    replace_existing=True, replace_existing_settings=True, save=False))
    if opts:
        task.set_editor_property('options',opts)
    if name:
        task.set_editor_property('destination_name',name)
    tools.import_asset_tasks([task])
    obj,=task.get_objects()
    assert isinstance(obj,kind) and obj.get_name()==(name or path.stem),(path.stem,obj)
    return obj


def source(obj, path):
    meta=obj.get_editor_property('asset_import_data')
    assert Path(u.Paths.convert_relative_path_to_full(meta.get_first_filename())).resolve()==path,obj.get_name()


def palette(kit, size=2048):
    compression=u.TextureCompressionSettings
    maps={}
    for channel,setting in [('BC',compression.TC_DEFAULT),('N',compression.TC_NORMALMAP),('ORM',compression.TC_MASKS)]:
        path=OUT/kit/('T_'+kit+'_'+channel+'.png')
        tex=importer(path,path_for(kit)+'/Textures',u.Texture2D)
        tex.set_editor_properties(dict(srgb=channel=='BC',compression_settings=setting,flip_green_channel=False,
                                       never_stream=False, mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
        save(tex)
        source(tex,path)
        assert not tex.get_editor_property('flip_green_channel') and tex.srgb==(channel=='BC')
        assert tex.compression_settings==setting
        assert (tex.blueprint_get_size_x(),tex.blueprint_get_size_y())==(size,size)
        maps[channel]=tex
    return maps


def material(kit,name):
    mat=factory(path_for(kit)+'/Materials',name,u.Material,u.MaterialFactoryNew)
    # The editor recompiles an existing graph while removing nodes. Detach
    # a custom LCD before its texture object or named inputs are removed.
    if name=='M_VectorLCD' and mel.get_num_material_expressions(mat):
        blank=mel.create_material_expression(mat,u.MaterialExpressionConstant,-320,0)
        assert mel.connect_material_property(blank,'',prop.MP_EMISSIVE_COLOR)
    mel.delete_all_material_expressions(mat)
    return mat


def node(mat,kind,x,y,**kwargs):
    expr=mel.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
    assert expr,kind
    expr.set_editor_properties(kwargs)
    return expr


def connect(src,port,target,pin=''):
    assert mel.connect_material_expressions(src,pin,target,port),port


def finish(mat):
    mel.set_material_usage(mat,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    mel.recompile_material(mat)
    return save(mat)


def skin(kit,maps):
    mat=material(kit,'M_'+kit)
    st=u.MaterialSamplerType
    for i,(ch,sampler) in enumerate([('BC',st.SAMPLERTYPE_COLOR),('N',st.SAMPLERTYPE_NORMAL),('ORM',st.SAMPLERTYPE_MASKS)]):
        sample=node(mat,'TextureSampleParameter2D',-460,i*315-315,parameter_name=ch,texture=maps[ch],sampler_type=sampler)
        if ch=='ORM':
            for pin,target in [('R',prop.MP_AMBIENT_OCCLUSION),('G',prop.MP_ROUGHNESS),('B',prop.MP_METALLIC)]:
                assert mel.connect_material_property(sample,pin,target)
        else:
            assert mel.connect_material_property(sample,'RGB',prop.MP_BASE_COLOR if ch=='BC' else prop.MP_NORMAL)
    return finish(mat)


def instance(kit,name,parent,values):
    mi=factory(path_for(kit)+'/Materials',name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
    mel.set_material_instance_parent(mi,parent)
    for k,v in values.items():
        # UE 5.6.1 returns false unconditionally here. Check the actual parameter below.
        mel.set_material_instance_scalar_parameter_value(mi,k,float(v))
    mel.update_material_instance(mi)
    save(mi)
    for k,v in values.items():
        assert abs(mel.get_material_instance_scalar_parameter_value(mi,k)-v)<.001,k
    return mi


def import_mesh(kit, materials):
    dest=path_for(kit)
    skel=dest+'/DA_'+kit+'Skeleton'
    name=classes[kit]
    opts=u.FbxImportUI()
    opts.set_editor_properties(dict(import_mesh=True, import_as_skeletal=True, create_physics_asset=False,
        import_materials=False, import_textures=False, import_animations=False, automated_import_should_detect_type=False,
        mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH))
    if lib.does_asset_exist(skel):
        opts.set_editor_property('skeleton',asset(skel))
    opts.skeletal_mesh_import_data.set_editor_properties(dict(convert_scene=True,convert_scene_unit=True,
        force_front_x_axis=False,import_mesh_lods=False,reorder_material_to_fbx_order=True,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    path=OUT/kit/(name+'.fbx')
    mesh=importer(path,dest,u.SkeletalMesh,opts)
    if not lib.does_asset_exist(skel):
        old=mesh.skeleton.get_path_name().split('.')[0]
        assert old==dest+'/'+name+'_Skeleton',old
        assert lib.rename_loaded_asset(mesh.skeleton,skel) and not lib.does_asset_exist(old)
    assert mesh.skeleton==asset(skel)
    slots=list(mesh.materials)
    assert len(slots)==len(materials),(kit,len(slots),len(materials))
    for slot,mat in zip(slots,materials):
        assert str(slot.material_slot_name)==mat.get_name(),(slot.material_slot_name,mat.get_name())
        slot.set_editor_property('material_interface',mat)
    mesh.set_editor_property('materials',slots)
    save(mesh.skeleton)
    save(mesh)
    source(mesh,path)
    return mesh


def bones(mesh):
    ext=u.AnimPoseExtensions
    pose=mesh.skeleton.get_reference_pose()
    data={str(name):ext.get_bone_pose(pose,name,u.AnimPoseSpaces.WORLD) for name in ext.get_bone_names(pose)}
    assert 'root' in data and math.dist(data['root'].translation.to_tuple(),(0,0,0))<.01
    assert all(max(abs(s-1.) for s in transform.scale3d.to_tuple())<.001 for transform in data.values())
    return data


def verify(kit, slots, size, lods=1):
    dest=path_for(kit)
    mesh=asset(dest+'/'+classes[kit])
    assert mesh.skeleton==asset(dest+'/DA_'+kit+'Skeleton')
    source(mesh,OUT/kit/(classes[kit]+'.fbx'))
    names=[s.material_interface.get_name() for s in mesh.materials]
    assert names==slots,(names,slots)
    dims=[v*2 for v in mesh.get_imported_bounds().box_extent.to_tuple()]
    assert all(abs(a-b)<.05 for a,b in zip(dims,size)),(kit,dims,size)
    assert editor.get_lod_count(mesh)==lods
    nverts=[editor.get_num_verts(mesh,i) for i in range(lods)]
    assert all(editor.get_num_sections(mesh,i)==len(slots) and nverts[i]>0 for i in range(lods))
    transforms=bones(mesh)
    print('SFV56 rig',kit,len(transforms),'bones',dims,'cm, vertices',nverts,'materials',names)
    return transforms

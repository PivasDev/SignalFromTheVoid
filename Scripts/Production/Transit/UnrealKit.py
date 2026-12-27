"""Centrally guarded, reproducible FBX, texture and material import and readback."""
import json,sys
import unreal as u
from Run import HERE,LAB,MAP
import Shaders
lib=u.EditorAssetLibrary
def load(path):
    # Load even optional, unreferenced quality variants from disk on a cold commandlet start.
    obj=u.load_object(None,path+'.'+path.split('/')[-1])
    assert obj,path
    return obj
save=lib.save_loaded_asset
mel=u.MaterialEditingLibrary
reader=u.get_default_object(u.StaticMeshEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
c=u.TextureCompressionSettings
compression={'BC':c.TC_DEFAULT,'ORM':c.TC_MASKS,'N':c.TC_NORMALMAP,'M':c.TC_MASKS}


def take(path,folder,kind,options=None):
    t=u.AssetImportTask()
    t.set_editor_properties(dict(filename=str(path),destination_path=folder,automated=True,
        replace_existing=True,replace_existing_settings=True,save=False))
    if options: t.set_editor_property('options',options)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    objects=t.get_objects()
    assert len(objects)==1 and isinstance(objects[0],kind) and objects[0].get_name()==path.stem,(path,objects)
    return objects[0]


def surfaces(base,modules):
    maps={}
    for key,record in modules['fields'].items():
        maps[key]={}
        for suffix,entry in record['maps'].items():
            path=LAB/('Contact' if key=='Transit' else 'Textures')/f'T_{key}_{suffix}.png'
            tex=take(path,base+'/Textures',u.Texture2D)
            tex.set_editor_properties(dict(compression_settings=compression[suffix],srgb=suffix=='BC',
                flip_green_channel=False,never_stream=False,mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
            assert save(tex,False)
            maps[key][suffix]=tex
    entries=Shaders.build(base,modules,maps)
    (LAB/'Instances.json').write_text(json.dumps(entries,indent=2))


def switch(key,lod):
    longest=max(b-a for a,b in zip(*lod['bounds']))
    return round(max(.045,min(.43,longest/590.)),4)


def meshes(base,modules):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    opts=u.FbxImportUI()
    opts.set_editor_properties(dict(import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,
        automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
    opts.static_mesh_import_data.set_editor_properties(dict(combine_meshes=True,auto_generate_collision=False,one_convex_hull_per_ucx=True,
        build_nanite=False,reorder_material_to_fbx_order=True,generate_lightmap_u_vs=False,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,vertex_color_import_option=u.VertexColorImportOption.REPLACE))
    for key,record in modules['assets'].items():
        name='SM_'+key
        print('TRANSIT mesh',name,flush=True)
        mesh=take(LAB/'FBX'/(name+'.fbx'),base+'/Meshes',u.StaticMesh,opts)
        if record['lod']:
            path=LAB/'FBX'/(name+'_LOD1.fbx')
            assert reader.import_lod(mesh,1,str(path))==1,name
            # Commit screen sizes after every operation that invalidates render data.
        count=reader.get_lod_count(mesh)
        assert count==len(record['lods']),name
        for i in range(count):
            settings=reader.get_lod_build_settings(mesh,i)
            settings.set_editor_properties(dict(use_full_precision_u_vs=True,recompute_normals=False,
                recompute_tangents=True,use_mikk_t_space=True,generate_lightmap_u_vs=False))
            reader.set_lod_build_settings(mesh,i,settings)
        for i,s in enumerate(mesh.get_editor_property('static_materials')):
            slot=str(s.material_slot_name)
            assert slot[3:] in modules['materials'],(name,i,slot)
            mesh.set_material(i,load(base+'/Materials/'+slot))
        for tag,point in record['sockets'].items():
            so=mesh.find_socket(tag)
            if so: mesh.remove_socket(so)
            so=u.StaticMeshSocket(outer=mesh)
            so.set_editor_properties(dict(socket_name=tag,relative_location=u.Vector(*point[:3]),
                relative_rotation=u.Rotator(yaw=point[3]),relative_scale=u.Vector(1,1,1)))
            mesh.add_socket(so)
        if key in ('Floor','Ceiling'):
            # A native box has sharp corners even when four tiles share a point.
            reader.remove_collisions(mesh)
            assert reader.add_simple_collisions(mesh,u.ScriptingCollisionShapeType.BOX)>=0
        peak=record['lods'][0]['tri']
        lm=256 if peak>1000 or key in ('Portal','Observation','Floor','Ceiling','Wall180') else 128
        mesh.set_editor_properties(dict(light_map_coordinate_index=1,light_map_resolution=lm))
        if record['lod']:
            assert reader.set_lod_screen_sizes(mesh,[1.0,switch(key,record['lods'][0])]),name
        assert save(mesh,False),name


def audit(base,modules):
    report=dict(engine=u.SystemLibrary.get_engine_version(),meshes={},textures={},materials={},instances={})
    for key,rec in modules['fields'].items():
        for suffix,entry in rec['maps'].items():
            name=f'T_{key}_{suffix}'
            item=load(base+'/Textures/'+name)
            sz=[item.blueprint_get_size_x(),item.blueprint_get_size_y()]
            assert sz==entry['px'] and item.srgb==(suffix=='BC') and item.compression_settings==compression[suffix],(name,sz,item.srgb,item.compression_settings)
            assert not item.get_editor_property('never_stream') and item.get_editor_property('mip_gen_settings')!=u.TextureMipGenSettings.TMGS_NO_MIPMAPS
            if suffix=='N': assert not item.get_editor_property('flip_green_channel')
            report['textures'][name]=dict(size=sz,compression=compression[suffix].name,srgb=item.srgb)
    for name in Shaders.titles.values():
        graph=load(base+'/Materials/M_'+name)
        count=mel.get_num_material_expressions(graph)
        assert count>=4 and mel.get_material_property_input_node(graph,u.MaterialProperty.MP_BASE_COLOR)
        report['materials'][graph.get_name()]=count
    for name,rec in json.loads((LAB/'Instances.json').read_text()).items():
        mi=load(base+'/Materials/MI_'+name)
        assert mi.get_editor_property('parent').get_name()==rec['parent']
        for k,map_name in rec['maps'].items():
            assert mel.get_material_instance_texture_parameter_value(mi,k).get_name()==map_name,(name,k)
        for k,value in rec['values'].items():
            if isinstance(value,list):
                c=mel.get_material_instance_vector_parameter_value(mi,k)
                assert max(abs(a-b) for a,b in zip((c.r,c.g,c.b),value))<.0003,(name,k)
            else: assert abs(mel.get_material_instance_scalar_parameter_value(mi,k)-value)<.0003,(name,k)
        report['instances']['MI_'+name]=rec['parent']
    for key,rec in modules['assets'].items():
        name='SM_'+key
        obj=load(base+'/Meshes/'+name)
        hulls=reader.get_convex_collision_count(obj)
        if key in ('Floor','Ceiling'):
            assert hulls==0,key
            hulls=reader.get_simple_collision_count(obj)
        assert hulls==len(rec['hulls']),(key,hulls,rec['hulls'])
        assert reader.get_lod_count(obj)==len(rec['lods'])
        assert not obj.get_editor_property('nanite_settings').get_editor_property('enabled')
        assert obj.get_editor_property('light_map_coordinate_index')==1
        bb=obj.get_bounding_box()
        extrema=[[v.x,v.y,v.z] for v in (bb.min,bb.max)]
        err=max(abs(a-b) for pair,p in zip(extrema,rec['lods'][0]['bounds']) for a,b in zip(pair,p))
        assert err<.05,(key,err,extrema,rec['lods'][0]['bounds'])
        for tag,p in rec['sockets'].items():
            so=obj.find_socket(tag)
            assert so and (so.get_editor_property('relative_location')-u.Vector(*p[:3])).length()<.002,(key,tag)
        slots=[str(s.material_slot_name) for s in obj.get_editor_property('static_materials')]
        assert set(slots)=={'MI_'+s for s in rec['lods'][0]['slots']},(key,slots)
        assert all(obj.get_material(i).get_name()==slot for i,slot in enumerate(slots)),key
        lods=[]
        for i,model in enumerate(rec['lods']):
            settings=reader.get_lod_build_settings(obj,i)
            tri=obj.get_num_triangles(i)
            n=reader.get_num_uv_channels(obj,i)
            assert n==2 and abs(tri-model['tri'])<=max(1,model['tri']*.002),(key,i,n,tri,model['tri'])
            assert not settings.get_editor_property('recompute_normals') and settings.get_editor_property('use_full_precision_u_vs')
            sections=[slots[reader.get_lod_material_slot(obj,i,j)] for j in range(obj.get_num_sections(i))]
            assert set(sections)=={'MI_'+s for s in model['slots']},(key,i,sections,model['slots'])
            lods.append(dict(tri=tri,uv=n,sections=sections))
        sizes=list(reader.get_lod_screen_sizes(obj))
        if len(lods)>1:
            print('TRANSIT LOD',key,sizes,flush=True)
            assert abs(sizes[1]-switch(key,rec['lods'][0]))<.001,(key,sizes)
        report['meshes'][key]=dict(lods=lods,screens=sizes,collision=hulls,points=len(rec['sockets']),
                                  size=extrema,boundsError=err,lightmap=obj.get_editor_property('light_map_resolution'))
    (LAB/'UnrealCheck.json').write_text(json.dumps(report,indent=2))
    print('TRANSIT mesh validation PASS',len(report['meshes']),flush=True)


def process(step,base,modules):
    if step in ('materials','import'): surfaces(base,modules)
    if step in ('meshes','import'): meshes(base,modules)
    if step in ('stage','import','verify'):
        from Stage import scene
        scene(step,base,modules)
    if step in ('verify','relink'): audit(base,modules)

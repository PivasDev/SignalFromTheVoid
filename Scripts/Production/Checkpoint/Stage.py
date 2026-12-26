"""Build or relight the isolated map using UE Python. Refuse the team project."""
from pathlib import Path
import os,sys,json,math,shutil
import unreal as u

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]/'Saved/Post01'
ACTUAL=Path(u.Paths.convert_relative_path_to_full(u.Paths.get_project_file_path())).resolve()
assert ACTUAL==LAB/'Post01.uproject' and LAB.resolve()==LAB
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir())).resolve()==LAB/'Content'
assert u.SystemLibrary.get_engine_version().startswith('5.9.')
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/'QA'))
import ImportLab as lib
lib.u=u
base='/Game/SFV/Post01'
level=base+'/L_Post01'
data=json.loads((LAB/'Post01.json').read_text())
step=os.environ['SFV_POST_STEP']
save=u.EditorAssetLibrary.save_loaded_asset
load=u.EditorAssetLibrary.load_asset
reader=u.get_default_object(u.StaticMeshEditorSubsystem)
result=dict(materials={},instances={},meshes={})
mel=u.MaterialEditingLibrary
v=u.Vector
mob=u.ComponentMobility
def take(source,folder,cls,opts=None):
    task=u.AssetImportTask()
    task.set_editor_properties(dict(filename=str(source),destination_path=base+folder,
       automated=True,replace_existing=True,replace_existing_settings=True,save=False))
    if opts: task.set_editor_property('options',opts)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    objects=task.get_objects()
    assert len(objects)==1 and isinstance(objects[0],cls), (source,task.imported_object_paths)
    assert objects[0].get_name()==source.stem,(source,objects[0].get_name())
    return objects[0]

def materials():
    maps={}
    c=u.TextureCompressionSettings
    (LAB/'CC0').mkdir(exist_ok=True)
    for key,files in data['maps'].items():
        maps[key]={}
        for suffix,rel in files.items():
            path=LAB/rel
            if key in data['opengl']:
                path=LAB/'CC0'/('T_'+key+'_'+suffix+path.suffix)
                shutil.copyfile(LAB/rel,path)
            item=take(path,'/Textures',u.Texture2D)
            item.set_editor_properties(dict(srgb=suffix=='BC',compression_settings=
                {'BC':c.TC_DEFAULT,'N':c.TC_NORMALMAP,'ORM':c.TC_MASKS}[suffix],
                flip_green_channel=key in data['opengl'] and suffix=='N'))
            if key=='Scope':
                # Preserve the original UV domain of the 1024x768 instrument screen.
                item.set_editor_properties(dict(
                    power_of_two_mode=u.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO,
                    mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
            assert save(item,False)
            maps[key][suffix]=item
    def graph(name,inputs=None):
        if u.EditorAssetLibrary.does_asset_exist(base+'/Materials/'+name):
            return load(base+'/Materials/'+name)
        return lib.master(base,name,result,inputs)
    surface=graph('M_Surface',maps['Plaster'])
    black=take(LAB/'T_PostContact.png','/Textures',u.Texture2D)
    black.set_editor_properties(dict(srgb=False,compression_settings=c.TC_MASKS,never_stream=True))
    assert save(black,False)
    if mel.get_num_material_expressions(surface)==3:
        bc=mel.get_material_property_input_node(surface,u.MaterialProperty.MP_BASE_COLOR)
        uv=mel.create_material_expression(surface,u.MaterialExpressionTextureCoordinate,-1090,-735)
        uv.set_editor_property('coordinate_index',1)
        ao=mel.create_material_expression(surface,u.MaterialExpressionTextureSample,-780,-735)
        ao.set_editor_properties(dict(texture=black,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS))
        mix=mel.create_material_expression(surface,u.MaterialExpressionMultiply,-234,-370)
        assert mel.connect_material_expressions(uv,'',ao,'UVs')
        assert mel.connect_material_expressions(ao,'R',mix,'B')
        assert mel.connect_material_expressions(bc,'',mix,'A')
        assert mel.connect_material_property(mix,'',u.MaterialProperty.MP_BASE_COLOR)
        assert save(surface,False)
    scope=graph('M_Oscilloscope',maps['Scope'])
    bc=mel.get_material_property_input_node(scope,u.MaterialProperty.MP_BASE_COLOR)
    if mel.get_num_material_expressions(scope)==3:
        mul=mel.create_material_expression(scope,u.MaterialExpressionMultiply,-200,490)
        mul.set_editor_property('const_b',14.)
        assert mel.connect_material_expressions(bc,'',mul,'A')
        assert mel.connect_material_property(mul,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
        assert save(scope,False)
    paint=graph('M_Paint')
    glass=graph('M_WiredGlass',maps['Haze'])
    glass.set_editor_properties(dict(blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
        translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING))
    if mel.get_num_material_expressions(glass)==3:
        dirt=mel.get_material_property_input_node(glass,u.MaterialProperty.MP_ROUGHNESS)
        dim=mel.create_material_expression(glass,u.MaterialExpressionMultiply,-210,390)
        dim.set_editor_property('const_b',.45)
        assert mel.connect_material_expressions(dirt,'R',dim,'A')
        assert mel.connect_material_property(dim,'',u.MaterialProperty.MP_OPACITY)
    assert save(glass,False)
    mats={}
    for name,tex in maps.items():
        target='MI_'+name
        path=base+'/Materials/'+target
        if u.EditorAssetLibrary.does_asset_exist(path): mats[target]=load(path)
        else: mats[target]=lib.instance(base,target,scope if name=='Scope' else glass if name=='Haze' else surface,result,textures=tex)
    for target,entry in data['paint'].items():
        color=entry['color']
        glow=entry['glow']*3
        values=dict(Color=color,Metallic=entry['metallic'],Roughness=entry['roughness'],Emission=[glow*x for x in color])
        if entry['glass']: values['Opacity']=.072
        path=base+'/Materials/'+target
        if u.EditorAssetLibrary.does_asset_exist(path):
            item=load(path)
            for k,value in values.items():
                if isinstance(value,list): mel.set_material_instance_vector_parameter_value(item,k,u.LinearColor(*value,1))
                else: mel.set_material_instance_scalar_parameter_value(item,k,value)
            mel.update_material_instance(item)
            save(item,False)
            mats[target]=item
        else:
            mats[target]=lib.instance(base,target,glass if entry['glass'] else paint,result,parameters=values)
    return mats

def model(mats):
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    options=u.FbxImportUI()
    options.set_editor_properties(dict(import_mesh=True,import_as_skeletal=False,
       import_materials=False,import_textures=False,automated_import_should_detect_type=False,
       mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
    options.static_mesh_import_data.set_editor_properties(dict(
        combine_meshes=True,auto_generate_collision=False,one_convex_hull_per_ucx=True,
        generate_lightmap_u_vs=False,build_nanite=False,reorder_material_to_fbx_order=True,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    for key,spec in data['meshes'].items():
        mesh=take(LAB/'FBX'/(key+'.fbx'),'/Meshes',u.StaticMesh,options)
        for i,slot in enumerate(mesh.get_editor_property('static_materials')):
            name=str(slot.material_slot_name)
            assert name in mats,(key,name)
            mesh.set_material(i,mats[name])
        assert save(mesh,False)

def audit():
    # Manifest is authoritative only for this generated, isolated scene.
    seen={}
    problems=[]
    for actor in actors.get_all_level_actors():
        if isinstance(actor,u.BlockingVolume):
            problems.append('blocking volume '+actor.get_name())
        for comp in actor.get_components_by_class(u.StaticMeshComponent):
            mesh=comp.static_mesh
            if not mesh: continue
            key=mesh.get_name()
            spec=data['meshes'].get(key)
            if key in seen or not spec or mesh.get_path_name()!=base+'/Meshes/'+key+'.'+key:
                problems.append('duplicate or unexpected mesh '+actor.get_name()+' '+key)
                continue
            seen[key]=actor.get_name()
            loc=comp.get_world_location()
            if (max(abs(x-y) for x,y in zip((loc.x,loc.y,loc.z),spec['at']))>.025 or
                comp.get_world_scale()!=u.Vector(1,1,1) or comp.get_world_rotation()!=u.Rotator()):
                problems.append('transform '+key)
            if comp.get_collision_enabled().value in (1,3) and comp.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN).value==2:  # ECollisionResponse::ECR_Block
                if actor.get_editor_property('hidden') or not comp.is_visible() or not spec['hulls']:
                    problems.append('hidden/unexpected blocker '+key)
            elif spec['hulls']:
                problems.append('missing blocker '+key)
    problems.extend('missing '+k for k in data['meshes'] if k not in seen)
    (LAB/'Placement.json').write_text(json.dumps(dict(actors=seen,problems=problems),indent=2))
    assert not problems,problems
    for name,spec in data['meshes'].items():
        mesh=load(base+'/Meshes/'+name)
        assert reader.get_lod_count(mesh)==1,name
        tri=mesh.get_num_triangles(0)
        hulls=reader.get_convex_collision_count(mesh)
        slots=[str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
        assert hulls==spec['hulls'] and abs(tri-spec['tri'])<max(30,spec['tri']*.01),(name,tri,hulls,spec)
        assert set(slots)==set(spec['slots']),(name,slots,spec['slots'])
        assert all(mesh.get_material(i).get_name()==s for i,s in enumerate(slots))
        assert not mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
        result['meshes'][name]=dict(tri=tri,hulls=hulls,sections=mesh.get_num_sections(0),uv=reader.get_num_uv_channels(mesh,0))
    for name,maps in data['maps'].items():
        for suffix in maps:
            texture=load(base+'/Textures/T_'+name+'_'+suffix)
            assert texture.get_editor_property('mip_gen_settings')!=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,(name,suffix)
            assert texture.srgb==(suffix=='BC'),name
            if suffix=='N':
                assert texture.get_editor_property('flip_green_channel')==(name in data['opengl']),name
    print('Post verified',result['meshes'],flush=True)
    (LAB/'Audit.json').write_text(json.dumps(result['meshes'],indent=2))

actors=u.get_editor_subsystem(u.EditorActorSubsystem)
def spawn(cls,p,label,rotation=None,state=''):
    actor=actors.spawn_actor_from_class(cls,v(*p),rotation or u.Rotator(),transient=False)
    assert actor,label
    actor.set_actor_label(label)
    if state: actor.set_editor_property('tags',[state])
    return actor

def pos(p): return p[0],-p[1],p[2]

def lamp(name,p,cd,color,radius,aim=None,rect=None,shadow=False,soft=7,group='Day',specular=1.,cone=57):
    rot=(v(*pos(aim))-v(*pos(p))).rotator() if aim else u.Rotator()
    cls=u.RectLight if rect else u.SpotLight if aim else u.PointLight
    actor=spawn(cls,pos(p),name,rot,group)
    c=actor.get_component_by_class(u.LightComponent)
    c.set_mobility(mob.MOVABLE)
    c.set_editor_properties(dict(intensity_units=u.LightUnits.CANDELAS,intensity=float(cd),
       attenuation_radius=radius,cast_shadows=shadow,specular_scale=specular,
       shadow_bias=.37,shadow_slope_bias=.45,contact_shadow_length=.047 if shadow else 0.,
       shadow_resolution_scale=1.0))
    c.set_light_color(u.LinearColor(*color,1))
    if rect:
        c.set_editor_properties(dict(source_width=rect[0],source_height=rect[1]))
    else:
        c.set_editor_properties(dict(source_radius=soft))
        if aim: c.set_editor_properties(dict(inner_cone_angle=cone*.51,outer_cone_angle=cone))
    c.set_visibility(group!='Night')

def lighting():
    cool=(.70,.886,1.)
    dusk=(.49,.74,.89)
    honey=(1.,.52,.225)
    alarm=(1.,.128,.026)
    lamp('01 | Twin tubes',(952,57,265),89,cool,520,(952,95,0),(125,18),True)
    lamp('02 | Threshold',(1250,48,272),63,(.65,.84,.86),465,(1250,-20,0),(110,16),True)
    lamp('03 | Return',(1618,0,247),137,dusk,500,(1618,20,0),(118,21),True)
    lamp('04 | Lift wash',(684,0,256),56,cool,351,(684,14,0),(96,17))
    lamp('05 | Table',(1118,433,139),28,honey,247,(1085,442,81),None,True,5,cone=70)
    lamp('06 | Paper bounce',(1074,413,123),12,honey,274,soft=24,specular=.16)
    lamp('07 | Phosphor',(900,419,123),2.65,(.08,1.,.46),158,soft=17,specular=.24,group='')
    lamp('08 | Booth spill',(965,478,196),18,(1.,.64,.351),403,shadow=True,soft=26,specular=.21)
    lamp('09 | Tile bounce',(1128,37,91),28,(.58,.63,.66),584,soft=34,specular=0.)
    lamp('10 | Window return',(1075,174,154),11,(1.,.65,.37),285,soft=43,specular=.32)
    lamp('11 | Ceiling',(1074,-112,173),27,(.53,.71,.81),584,soft=34,specular=.13)
    lamp('12 | Guard',(1360,87,200),118,(1.,.173,.038),667,(956,200,120),None,True,5,'Night',cone=81)
    lamp('13 | Lift guard',(843,-104,199),89,(1.,.239,.072),624,(1090,243,118),None,True,6,'Night',cone=80)
    lamp('14 | Corridor guard',(1825,0,248),14,honey,260,soft=9,group='Night')
    lamp('15 | Exit spill',(1540,-33,203),48,dusk,407,soft=20,group='Night')
    lamp('16 | Night bounce',(1044,66,112),28,(.72,.423,.262),626,soft=23,group='Night',specular=.15)
    lamp('17 | Relay memory',(995,471,145),21,(.21,.63,.55),338,soft=16,group='Night')
    for i,(x,y,z) in enumerate([(1361,85,201),(841,-104,196)]):
        lamp('Beacon '+str(i),(x,y,z),11.2,alarm,201,soft=8,group='Night')
    lamp('18 | Desk shade',(1097,419,136),3.2,(1.,.525,.246),168,soft=12,specular=.37)
    lamp('19 | Window projection',(1135,251,164),7.3,(1.,.572,.29),211,soft=17,specular=.48)
    lamp('20 | Return on pier',(1240,174,184),14,(.68,.741,.76),379,soft=33,specular=.17)
    lamp('21 | Guard office',(1183,411,202),25,(1.,.625,.285),334,soft=30,specular=.37)
    lamp('22 | Rear wall',(865,105,183),7,(.63,.75,.81),289,soft=46,specular=.15)
    lamp('27 | Reflected card',(906,419,194),11.8,(1.,.68,.384),317,soft=27,specular=.19)
    lamp('28 | Duct return',(1292,-109,185),8.3,(.43,.67,.79),289,soft=21,specular=.22)
    lamp('25 | Indicator',(995,266,154),.124,(1.,.377,.046),22,soft=1.85,group='',specular=.94)
    lamp('26 | Return signal',(1760,64,194),12.7,honey,225,soft=17,group='',specular=.33)
    lamp('23 | Lift battery',(876,-3,143),12,(.42,.57,.67),383,soft=29,group='Night',specular=.12)
    lamp('24 | Reserve floor',(1289,46,84),12,(1.,.26,.091),313,soft=17,group='Night',specular=.56)
    post=spawn(u.PostProcessVolume,(1100,0,140),'Exposure locked')
    settings=u.PostProcessSettings()
    def pp(key,value):
        settings.set_editor_property('override_'+key,True)
        settings.set_editor_property(key,value)
    pp('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL)
    pp('auto_exposure_apply_physical_camera_exposure',False)
    pp('auto_exposure_bias',-2.62)
    pp('vignette_intensity',.28)
    pp('bloom_intensity',.54)
    pp('ambient_occlusion_intensity',1.1)
    pp('ambient_occlusion_radius',84.)
    pp('ambient_occlusion_quality',82.)
    pp('motion_blur_amount',0.)
    pp('film_toe',.492)
    pp('film_slope',.848)
    post.set_editor_properties(dict(unbound=True,settings=settings))

def stage():
    world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
    for name,spec in data['meshes'].items():
        a=spawn(u.StaticMeshActor,spec['at'],name,state=spec['state'])
        comp=a.static_mesh_component
        mesh=load(base+'/Meshes/'+name)
        assert comp.set_static_mesh(mesh)
        comp.set_mobility(mob.STATIC)
        comp.set_collision_profile_name('BlockAll' if spec['hulls'] else 'NoCollision')
        comp.set_cast_shadow(name not in ('SM_Windows','SM_Fluorescence','SM_Emergency'))
        if spec['state']=='Night': a.set_actor_hidden_in_game(True)
    spawn(u.PlayerStart,(790,0,93),'Arrival',u.Rotator(pitch=0,yaw=-20,roll=0))
    lighting()
    assert u.EditorLoadingAndSavingUtils.save_map(world,level)
    print('POST map saved',world.get_path_name(),len(actors.get_all_level_actors()),flush=True)

if step=='import': model(materials())
if step=='verify':
    w=u.EditorLoadingAndSavingUtils.load_map(level)
    assert w and len(actors.get_all_level_actors())>=len(data['meshes'])+20
    print('POST reloaded',w.get_path_name(),flush=True)
else: stage()
audit()

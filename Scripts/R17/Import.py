"""Run in a UE Python commandlet. Import only missing source assets."""
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parents[2]/"Saved/R17"
base="/Game/SFV/R17/"
lib=u.EditorAssetLibrary
u.SystemLibrary.execute_console_command(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(),"Interchange.FeatureFlags.Import.FBX 0")
tools=u.AssetToolsHelpers.get_asset_tools()
mel=u.MaterialEditingLibrary
def put(path,folder):
    dest=base+folder
    key=dest+'/'+path.stem
    if lib.does_asset_exist(key):
        return lib.load_asset(key)
    task=u.AssetImportTask()
    task.set_editor_properties(dict(filename=str(path),destination_path=dest,automated=True,save=False))
    if folder=='Meshes':
        opt=u.FbxImportUI()
        opt.set_editor_properties(dict(import_mesh=True,import_materials=False,import_textures=False,import_as_skeletal=False,
            automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
        opt.static_mesh_import_data.set_editor_properties(dict(combine_meshes=True,auto_generate_collision=False,
            generate_lightmap_u_vs=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
        task.set_editor_property('options',opt)
    tools.import_asset_tasks([task])
    item=lib.load_asset(key)
    assert item,key
    if folder=='Textures':
        if path.stem.endswith('_ORM'):
            item.set_editor_properties(dict(srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS))
        if path.stem.endswith('_N'):
            item.set_editor_properties(dict(srgb=False,compression_settings=u.TextureCompressionSettings.TC_NORMALMAP))
    if folder=='Audio':
        item.set_editor_property('looping',path.stem=='SW_Station')
    assert lib.save_loaded_asset(item,False)
    return item
for path in (root/'Audio').glob('SW_*.wav'):
    put(path,'Audio')
textures={p.stem[2:]:put(p,'Textures') for p in (root/'Textures').glob('*.tga')}
def create(name,kind,factory):
    folder=base+'Materials'
    key=folder+'/'+name
    return lib.load_asset(key) if lib.does_asset_exist(key) else tools.create_asset(name,folder,kind,factory())
m=create('M_Station',u.Material,u.MaterialFactoryNew)
mel.delete_all_material_expressions(m)
def node(kind,x,y,**kw):
    o=mel.create_material_expression(m,getattr(u,'MaterialExpression'+kind),x,y)
    o.set_editor_properties(kw)
    return o
def out(n,target,c=''):
    assert mel.connect_material_property(n,c,getattr(u.MaterialProperty,'MP_'+target))
def mul(a,b,y,c=''):
    n=node('Multiply',-430,y)
    assert mel.connect_material_expressions(a,c,n,'A')
    assert mel.connect_material_expressions(b,'',n,'B')
    return n
def vec(name,y):
    return node('VectorParameter',-790,y,parameter_name=name,default_value=u.LinearColor(1,1,1,1))
def sample(k,s,y):
    return node('TextureSampleParameter2D',-1250,y,parameter_name=k,texture=textures['Enamel_'+k],
                sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+s))
bc=sample('BC','COLOR',-400)
orm=sample('ORM','MASKS',100)
normal=sample('N','NORMAL',600)
diff=mul(bc,vec('Tint',-470),-350)
out(diff,'BASE_COLOR')
out(mul(bc,vec('Glow',-140),-140),'EMISSIVE_COLOR')
out(normal,'NORMAL')
out(orm,'AMBIENT_OCCLUSION','R')
for k,c,y in [('ROUGHNESS','G',120),('METALLIC','B',340)]:
    out(mul(orm,node('ScalarParameter',-760,y,parameter_name=k,default_value=1.),y,c),k)
mel.recompile_material(m)
assert lib.save_loaded_asset(m,False)
materials={}
def mat(name,color,r=1.,metal=.08,surface='Enamel',light=.028):
    obj=create('MI_'+name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
    mel.set_material_instance_parent(obj,m)
    for k in ('BC','ORM','N'):
        prefix='Enamel' if surface=='Print' and k!='BC' else surface
        mel.set_material_instance_texture_parameter_value(obj,k,textures[prefix+'_'+k])
    for k,v in [('Tint',1.),('Glow',light)]:
        mel.set_material_instance_vector_parameter_value(obj,k,u.LinearColor(*[a*v for a in color],1))
    for k,v in [('ROUGHNESS',r),('METALLIC',metal)]:
        mel.set_material_instance_scalar_parameter_value(obj,k,v)
    mel.update_material_instance(obj)
    assert lib.save_loaded_asset(obj,False)
    materials[name]=obj
for name,color,r,metal in [
 ('Iron',(.18,.19,.18),.9,1.36),('Steel',(.52,.53,.5),.66,1.65),('Black',(.028,.031,.023),1,.25),
 ('Rubber',(.05,.047,.041),1.35,0),('Green',(.16,.235,.181),.88,.42),('Ivory',(.87,.72,.48),.9,.14),
 ('Rust',(.38,.14,.048),1.34,.55),('Yellow',(.86,.45,.06),1,.32),('Red',(.55,.052,.023),.79,.32),
 ('Glass',(.036,.075,.081),.25,1.1),('Skin',(.47,.28,.19),1.16,0),('Leather',(.17,.078,.04),.84,.08),
 ('Paper',(.96,.81,.58),1.48,0),('Card',(.52,.34,.16),1.6,0),('Blue',(.045,.133,.21),1,.18),
 ('Rim',(.62,.39,.144),.63,1.4)]:
    mat(name,color,r,metal)
mat('Cloth',(.32,.35,.25),1,0,'Weave')
for k,col,g in [('White',(.64,.9,1),13),('Mint',(.18,1,.73),5),('Amber',(1,.24,.025),9)]:
    mat(k,col,.6,0,'Enamel',g)
for k in ('Tile','Cast','Print'):
    mat(k,(1,1,1),1,1 if k!='Print' else .02,k)
mat('Dial',(1,1,1),.49,.02,'Print',2.3)
for p in sorted((root/'Export').glob('SM_*.fbx')):
    mesh=put(p,'Meshes')
    names=[]
    for i,slot in enumerate(mesh.get_editor_property('static_materials')):
        name=str(slot.get_editor_property('material_slot_name'))
        names.append(name)
        mesh.set_material(i,materials[name])
    u.log('R17 '+p.stem+' '+str(mesh.get_bounding_box())+' '+str(names))
    assert lib.save_loaded_asset(mesh,False)
u.log('R17 import OK')

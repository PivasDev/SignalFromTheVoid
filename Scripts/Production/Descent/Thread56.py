"""Thread dye, roughness and normal response for the room and uniform."""
from pathlib import Path
import unreal as u
import Comms56


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / 'Saved/Descent56/Housing'
DEST = Comms56.BASE+'/Housing'
MATS = DEST+'/Materials'

lib = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary
asset = Comms56.asset

# Linear reflectance and optional transmitted light through cloth or frosted glass.
FABRICS = {
    'ClothBlue': ((.043,.125,.158),0.),
    'ClothEdge': ((.018,.04,.055),0.),
    'ClothGold': ((.59,.208,.035),0.),
    'ClothIvory': ((.84,.723,.508),0.),
    'ClothSlate': ((.107,.197,.251),0.),
    'ClothWine': ((.33,.048,.024),0.),
    'Shade': ((.82,.464,.154),1.46),
    'GlassNight': ((.099,.238,.321),1.33),
    'Paperwall': ((.577,.512,.368),0.)
}


def obtain(name, kind, factory):
    if lib.does_asset_exist(MATS+'/'+name):
        return asset(MATS+'/'+name)
    return u.AssetToolsHelpers.get_asset_tools().create_asset(name, MATS, kind, factory())


def thread():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.PNG 0')
    task = u.AssetImportTask()
    source = ART/'T_Weave.png'
    task.set_editor_properties(dict(filename=str(source), destination_path=DEST+'/Textures',automated=True,
                                    replace_existing=True,replace_existing_settings=True,save=False))
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex, = task.get_objects()
    assert isinstance(tex,u.Texture2D)
    tex.set_editor_properties(dict(srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS,
                                   never_stream=False,mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
    assert lib.save_loaded_asset(tex,False)
    assert (tex.blueprint_get_size_x(),tex.blueprint_get_size_y())==(1024,1024)
    master = obtain('M_Thread',u.Material,u.MaterialFactoryNew)
    mel.delete_all_material_expressions(master)

    def node(cls,x,y,**kwargs):
        n = mel.create_material_expression(master,cls,x,y)
        if kwargs:
            n.set_editor_properties(kwargs)
        return n

    def link(a,port,b,pin):
        assert mel.connect_material_expressions(a,port,b,pin)

    def out(a,pin):
        assert mel.connect_material_property(a,'',pin)

    prop = u.MaterialProperty
    image = node(u.MaterialExpressionTextureSample,-1180,-100,texture=tex,
                 sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    tint = node(u.MaterialExpressionVectorParameter,-1074,-560,parameter_name='Dye',
                default_value=u.LinearColor(.22,.23,.17,1.))
    bc = node(u.MaterialExpressionMultiply,-640,-425)
    link(tint,'',bc,'A')
    link(image,'B',bc,'B')
    out(bc,prop.MP_BASE_COLOR)
    glow = node(u.MaterialExpressionScalarParameter,-528,-205,parameter_name='Light',default_value=0.)
    lum = node(u.MaterialExpressionMultiply,-239,-329)
    link(bc,'',lum,'A')
    link(glow,'',lum,'B')
    out(lum,prop.MP_EMISSIVE_COLOR)
    # Packed RG are tangent-space slopes in [0,1], with a separate luma in blue.
    slope = node(u.MaterialExpressionAppendVector,-842,219)
    link(image,'R',slope,'A')
    link(image,'G',slope,'B')
    centre = node(u.MaterialExpressionSubtract,-646,221,const_b=.5)
    link(slope,'',centre,'A')
    xy = node(u.MaterialExpressionMultiply,-476,225,const_b=.84)
    link(centre,'',xy,'A')
    normal = node(u.MaterialExpressionDeriveNormalZ,-268,224)
    link(xy,'',normal,'')
    out(normal,prop.MP_NORMAL)
    out(node(u.MaterialExpressionConstant,-318,0,r=.86),prop.MP_ROUGHNESS)
    out(node(u.MaterialExpressionConstant,-318,119,r=.134),prop.MP_SPECULAR)
    mel.recompile_material(master)
    assert lib.save_loaded_asset(master,False)
    mats={}
    for key,(rgb,energy) in FABRICS.items():
        name='MI_'+key
        inst=obtain(name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
        mel.set_material_instance_parent(inst,master)
        mel.set_material_instance_vector_parameter_value(inst,'Dye',u.LinearColor(*rgb,1.))
        mel.set_material_instance_scalar_parameter_value(inst,'Light',energy)
        mel.update_material_instance(inst)
        assert lib.save_loaded_asset(inst,False)
        dye=mel.get_material_instance_vector_parameter_value(inst,'Dye')
        assert all(abs(getattr(dye,k)-v)<.001 for k,v in zip('rgb',rgb))
        mats[name]=inst
    return mats

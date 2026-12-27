"""Import and assemble the isolated UE 5.9 map. Reuse the verified Transit masters and Post01 meshes."""
import sys,os,importlib.util
from pathlib import Path
import unreal as u
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/'Transit')]
from Run import LAB,BASE,PROJECT,MAP,ART,read,write,guard
guard()
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.get_project_file_path())).resolve()==PROJECT
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir())).resolve()==LAB/'Content'
assert u.SystemLibrary.get_engine_version().startswith('5.9.')
import UnrealKit as kit
from UnrealKit import actors,mel,lib,load,save,reader
source=importlib.util.spec_from_file_location('TransitStage',here.parent/'Transit/Stage.py')
shared=importlib.util.module_from_spec(source)
source.loader.exec_module(shared)
spawn,lamp,volume=shared.spawn,shared.lamp,shared.volume
plan=shared.plan
v=u.Vector
modules=read(LAB/'Modules.json')
tr='/Game/SFV/Production/Chapter01/Transit'
bases={'Post':'/Game/SFV/Post01','Transit':tr,'Arrival':BASE}
# Single end-of-hall assembly. Repeated modules still select their own LODs.
continuous=('Wheel','Leaf')
step=os.environ['ARRIVAL_STEP']
if step in ('import','materials','verify','contact'):
    from Run import sha
    bake=read(LAB/'Textures/Bake.json')
    assert bake['layout']==sha(LAB/'Layout.json') and bake['sha256']==sha(LAB/'Textures/T_Footprint_M.png')
    modules['fields']['Footprint']=dict(span=1024,maps={'M':bake})
def instance(name,origin,pars=None,tex=None):
    target=BASE+'/Materials'
    mi=kit.Shaders.asset(target,'MI_'+name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
    mel.set_material_instance_parent(mi,load(tr+'/Materials/MI_'+origin))
    for k,p in (pars or {}).items():
        if type(p) in (list,tuple): ok=mel.set_material_instance_vector_parameter_value(mi,k,u.LinearColor(*p,1))
        else:ok=mel.set_material_instance_scalar_parameter_value(mi,k,p)
        assert ok,(name,k,p)
    for k,t in (tex or {}).items():
        assert mel.set_material_instance_texture_parameter_value(mi,k,t)
    mel.update_material_instance(mi)
    assert save(mi,False)
def texture(k,suffix):
    path=LAB/'Textures'/f'T_{k}_{suffix}.png'
    t=kit.take(path,BASE+'/Textures',u.Texture2D)
    t.set_editor_properties(dict(compression_settings=kit.compression[suffix],srgb=suffix=='BC',
        flip_green_channel=False,never_stream=False,mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
    assert save(t,False)
    return t
def surfaces():
    textures={(k,s):texture(k,s) for k,d in modules['fields'].items() for s in d['maps']}
    for k,d in modules['materials'].items():
        origin={'Tread':'Steel','Buff':'Nickel','Blade':'Coat','Panel':'Coat'}.get(k,k)
        pars={}
        maps={}
        if origin!=k:
            pars=dict(Tint=d['tint'],RoughnessBias=d['roughness'],Wear=d['wear'],DetailStrength=d['detail'])
        if k in ('Tread','Index'):
            maps={p:textures[d['source'],s] for p,s in [('Base','BC'),('Normal','N'),('ORM','ORM')]}
        instance(k,origin,pars,maps)
    instance('Footprint','Ground',dict(Center=(300,0,0),Extent=(1024,1024,0),Density=.88),
             dict(Contact=textures['Footprint','M']))
    for name,channel,tint,gloss,gain in [('Hand',(1,0,0),(.49,.47,.41),.125,.96),
              ('RailWear',(0,1,0),(.26,.22,.173),.18,.69),('Arc',(0,0,1),(.012,.01,.008),.33,.47)]:
        instance(name,'Wheelmark',dict(Channel=channel,Tint=tint,Roughness=gloss,Density=gain),dict(Pattern=textures['Contact','M']))
def build():
    world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
    for r in plan['items']:
        k=r['key']
        a=spawn(u.StaticMeshActor,r['at'],r['id'],r['yaw'])
        tags=[k,r['lib']]
        if r['tag']:tags.append(r['tag'])
        move=r['tag']=='Move'
        if move:tags.append('Rig')
        a.set_editor_property('tags',tags)
        c=a.static_mesh_component
        mesh=load(bases[r['lib']]+'/Meshes/SM_'+k)
        assert c.set_static_mesh(mesh)
        if k in continuous: c.set_forced_lod_model(1)  # UE uses 1 for LOD0
        c.set_mobility(u.ComponentMobility.MOVABLE if move else u.ComponentMobility.STATIC)
        c.set_collision_profile_name(('BlockAllDynamic' if move else 'BlockAll') if r['solid'] else 'NoCollision')
        c.set_editor_property('can_ever_affect_navigation',r['solid'] and (not move or k in ('LiftRight','LiftLeft','LandingBar')))
        c.set_cast_shadow(k not in ('Pane','Fluorescent','Windows','Fluorescence','Emergency','GuardLamp','Bundle'))
        c.set_receives_decals(k in ('LiftLining','LiftConsole','LiftFloor','LandingLintel','Wall180','Join','Observation','Floor','Fabric'))
        if r['tag']=='Night':a.set_actor_hidden_in_game(True)
    for i,r in enumerate(plan['decals']):
        a=spawn(u.DecalActor,r['at'],'Trace_%02d_'%i+r['key'],rot=u.Rotator(yaw=r['yaw'],pitch=r['pitch']))
        d=a.get_component_by_class(u.DecalComponent)
        parent=BASE if r['key'] in ('Hand','RailWear','Arc','Footprint') else tr
        d.set_editor_properties(dict(decal_material=load(parent+'/Materials/MI_'+r['key']),decal_size=v(*r['size']),
                                     fade_screen_size=.0005,sort_order=r['priority']))
    a=spawn(u.PlayerStart,plan['spawn'],'Lift')
    a.set_editor_property('player_start_tag','Lift')
    from Lighting import rig
    rig(lamp,spawn,u)
    write(LAB/'Lights.json',plan['lights'])
    volume(u.NavMeshBoundsVolume,'Crew', (676,0,95),(900,323,145))
    volume(u.LightmassImportanceVolume,'Arrival bounds',(667,-140,160),(890,530,224))
    assert u.EditorLoadingAndSavingUtils.save_map(world,MAP)
    print('ARRIVAL placed',len(plan['items']),flush=True)
def audit():
    assert u.EditorLoadingAndSavingUtils.load_map(MAP)
    report=dict(engine=u.SystemLibrary.get_engine_version(),meshes={},points=[],textures={})
    allitems={a.get_actor_label():a for a in actors.get_all_level_actors() if isinstance(a,u.StaticMeshActor)}
    volumes=[a for a in actors.get_all_level_actors() if isinstance(a,u.PostProcessVolume) and a.get_editor_property('unbound')]
    assert len(volumes)==1
    settings=volumes[0].get_editor_property('settings')
    ao={}
    for name in ('radius_in_ws','radius','intensity','power','bias','mip_blend'):
        prop='ambient_occlusion_'+name
        assert settings.get_editor_property('override_'+prop)
        ao[name]=settings.get_editor_property(prop)
    assert ao['radius_in_ws'] and 0<ao['radius']<=50 and 0<ao['intensity']<=1
    report['ambient_occlusion']=ao
    report['locked_lod0']=sorted(a['id'] for a in plan['items'] if a['key'] in continuous)
    assert len(allitems)==len(plan['items'])
    for r in plan['items']:
        a=allitems[r['id']]
        c=a.static_mesh_component
        assert c.static_mesh.get_name()=='SM_'+r['key'] and c.get_world_scale()==v(1,1,1)
        assert (c.get_world_location()-v(*r['at'])).length()<.02,r
        assert (c.get_forward_vector()-u.Rotator(yaw=r['yaw']).get_forward_vector()).length()<.0001
        assert c.get_editor_property('forced_lod_model')==int(r['key'] in continuous),r
        assert (c.get_collision_enabled().value in (1,3))==r['solid'],r
        if r['solid']:
            for channel in [u.CollisionChannel.ECC_PAWN,u.CollisionChannel.ECC_VISIBILITY]:
                assert c.get_collision_response_to_channel(channel).value==2,r
        if r['tag']=='Move':assert c.mobility==u.ComponentMobility.MOVABLE
        assert all(c.get_material(i) for i in range(c.get_num_materials()))
    for p in plan['points']:
        c=allitems[p['owner']].static_mesh_component
        assert (c.get_socket_location(p['socket'])-v(*p['at'])).length()<.02
        assert abs(c.get_socket_rotation(p['socket']).get_forward_vector().x+1)<.001
        report['points'].append(p)
    for key,rec in modules['assets'].items():
        mesh=load(BASE+'/Meshes/SM_'+key)
        hulls=reader.get_convex_collision_count(mesh)
        assert hulls==len(rec['hulls']),(key,hulls,rec['hulls'])
        assert not mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
        assert reader.get_lod_count(mesh)==len(rec['lods'])
        assert mesh.get_editor_property('light_map_coordinate_index')==1
        for tag,p in rec['sockets'].items():
            so=mesh.find_socket(tag)
            assert so and (so.get_editor_property('relative_location')-v(*p[:3])).length()<.002,(key,tag)
        slots=[str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
        assert all(mesh.get_material(i).get_name()==slot for i,slot in enumerate(slots)),key
        lods=[]
        for i,d in enumerate(rec['lods']):
            n=mesh.get_num_triangles(i)
            uv=reader.get_num_uv_channels(mesh,i)
            assert uv==2 and abs(n-d['tri'])<=max(1,d['tri']*.002),(key,i,n,d['tri'])
            sections=[slots[reader.get_lod_material_slot(mesh,i,j)] for j in range(mesh.get_num_sections(i))]
            assert set(sections)=={'MI_'+s for s in d['slots']},(key,i,sections,d['slots'])
            lods.append(dict(tri=n,uv=uv,sections=sections))
        report['meshes'][key]=dict(lods=lods,hulls=hulls,sockets=rec['sockets'])
    for key,spec in modules['fields'].items():
        for suffix,d in spec['maps'].items():
            name=f'T_{key}_{suffix}'
            t=load(BASE+'/Textures/'+name)
            assert [t.blueprint_get_size_x(),t.blueprint_get_size_y()]==d['px']
            assert t.srgb==(suffix=='BC') and t.compression_settings==kit.compression[suffix]
            assert not t.get_editor_property('never_stream')
            report['textures'][name]=[t.compression_settings.name,t.srgb]
    report['actors']=len(allitems)
    write(LAB/'Verified.json',report)
    print('ARRIVAL audit PASS',len(report['meshes']),flush=True)
if step=='contact':texture('Footprint','M')
if step in ('materials','import'):surfaces()
if step in ('meshes','import'):
    # A partial reimport preserves unrelated packages and their source hashes.
    keys=os.getenv('ARRIVAL_MESHES') if step=='meshes' else None
    selected=dict(modules,assets={k:modules['assets'][k] for k in keys.split(',')}) if keys else modules
    kit.meshes(BASE,selected)
if step in ('stage','import'):build()
if step=='verify':audit()

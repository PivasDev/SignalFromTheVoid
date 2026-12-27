"""Assemble exactly the placement table in a clean Unreal world."""
import json
import unreal as u
from Run import LAB,MAP
from UnrealKit import actors,load
v=u.Vector
mob=u.ComponentMobility
plan=json.loads((LAB/'Layout.json').read_text(encoding='utf8'))


def spawn(kind,p,label,yaw=0,tag='',rot=None):
    obj=actors.spawn_actor_from_class(kind,v(*p),rot or u.Rotator(yaw=yaw),transient=False)
    assert obj,label
    obj.set_actor_label(label)
    if tag: obj.set_editor_property('tags',[tag])
    return obj


def lamp(name,p,cd,color,radius,aim=None,rect=None,shadow=False,group='Day',size=11,spec=1.,cone=64):
    rot=(v(*aim)-v(*p)).rotator() if aim else u.Rotator()
    kind=u.RectLight if rect else u.SpotLight if aim else u.PointLight
    a=spawn(kind,p,'L '+name,rot=rot,tag=group)
    c=a.get_component_by_class(u.LightComponent)
    c.set_mobility(mob.STATIC if group=='Static' else mob.MOVABLE)
    c.set_editor_properties(dict(intensity_units=u.LightUnits.CANDELAS,intensity=float(cd),
        attenuation_radius=radius,cast_shadows=shadow,specular_scale=spec,
        shadow_bias=.36,shadow_slope_bias=.47,contact_shadow_length=.053 if shadow else 0.,
        shadow_resolution_scale=1.0))
    c.set_light_color(u.LinearColor(*color,1))
    if rect: c.set_editor_properties(dict(source_width=rect[0],source_height=rect[1]))
    else:
        c.set_editor_property('source_radius',size)
        if aim: c.set_editor_properties(dict(inner_cone_angle=cone*.53,outer_cone_angle=cone))
    c.set_visibility(group!='Night')
    plan.setdefault('lights',[]).append(dict(label=name,p=p,cd=cd,color=color,radius=radius,aim=aim,rect=rect,
        shadow=shadow,group=group,size=size,spec=spec,cone=cone))


def lighting():
    blue=(.616,.819,1.)
    main=(.706,.886,.924)
    tungsten=(1.,.574,.259)
    amber=(1.,.194,.041)
    # Each main strip has a matching mesh and an independent luminous slot.
    for i,(x,cd,col,ay) in enumerate([(172,72,blue,-20),(538,92,main,12),(863,54,(.725,.829,.815),40),
                                      (1203,105,main,-5),(1587,98,blue,-49)]):
        lamp('Work '+str(i),(x,0,271),cd,col,456,(x,ay,4),(21,124),True)
    lamp('Switchboard',(658,422,271),92,tungsten,493,(682,465,61),(21,128),True,'Permanent')
    lamp('Amber meter wash',(799,386,183),26,(1.,.53,.199),352,shadow=True,group='Permanent',size=24,spec=.4)
    lamp('Inside bounce',(490,388,145),16,tungsten,341,group='Permanent',size=33,spec=.16)
    lamp('Lobby glass',(681,233,154),12,(.98,.54,.234),267,group='Permanent',size=37,spec=.24)
    lamp('Handles',(848,119,170),13,(1.,.674,.38),260,size=27,spec=.51)
    lamp('Entry bounce',(247,36,117),24,(.57,.72,.81),463,size=47,spec=.09)
    lamp('Supply spot',(625,-7,210),32,(.69,.807,.796),283,(660,-153,136),None,True,size=11,cone=63)
    lamp('Floor return',(709,2,88),25,(.603,.67,.69),546,size=38,spec=.076)
    lamp('Arch bounce',(1156,-31,128),28,(.61,.714,.752),450,size=43,spec=.081)
    lamp('Lock',(1535,56,132),24,(.66,.74,.81),402,size=33,spec=.16)
    lamp('Chart',(1704,26,204),14,(.94,.593,.337),275,size=24,spec=.1,group='Permanent')
    for i,(x,aim) in enumerate([(129,27),(564,-48),(927,24),(1291,-34)]):
        lamp('Soffit '+str(i),(x,aim,177),15,blue,405,size=36,spec=.18)
    # Reserve mode keeps the power room and the reading lights alive.
    for i,(p,aim) in enumerate([((1362,-113,184),(912,0,56)),((35,100,206),(491,0,48)),((1766,0,253),(1460,-65,84))]):
        lamp('Reserve '+str(i),p,127 if i!=2 else 68,amber,639,aim,shadow=True,group='Night',size=8,cone=82)
        lamp('Cage '+str(i),p,9.5,amber,191,group='Night',size=9)
    lamp('Reserve key',(1018,-30,100),24,(.92,.36,.143),501,group='Night',size=46,spec=.18)
    lamp('Cool pressure',(512,-70,198),24,(.276,.603,.851),519,group='Night',size=39,spec=.59)
    lamp('Reserve return',(254,50,101),16,(.79,.368,.157),446,group='Night',size=42,spec=.18)
    lamp('Inside lock',(1511,-61,128),24,(.46,.654,.823),349,group='Night',size=35,spec=.08)
    post=spawn(u.PostProcessVolume,(630,10,145),'Exposure')
    settings=u.PostProcessSettings()
    def pp(key,value):
        settings.set_editor_property('override_'+key,True)
        settings.set_editor_property(key,value)
    pp('auto_exposure_method',u.AutoExposureMethod.AEM_MANUAL)
    pp('auto_exposure_apply_physical_camera_exposure',False)
    pp('auto_exposure_bias',-2.62)
    pp('vignette_intensity',.27)
    pp('bloom_intensity',.514)
    pp('ambient_occlusion_intensity',1.18)
    pp('ambient_occlusion_radius',81.)
    pp('ambient_occlusion_quality',89.)
    pp('motion_blur_amount',0.)
    pp('film_toe',.482)
    pp('film_slope',.848)
    post.set_editor_properties(dict(unbound=True,settings=settings))
    (LAB/'Lights.json').write_text(json.dumps(plan['lights'],indent=2))


def volume(kind,label,p,extent):
    a=spawn(kind,p,label)
    _,b=a.get_actor_bounds(False)
    print('TRANSIT volume',label,b,flush=True)
    assert min(b.x,b.y,b.z)>0,(label,b)
    a.set_actor_scale3d(v(extent[0]/b.x,extent[1]/b.y,extent[2]/b.z))
    return a


def scene(step,base,modules):
    if step=='verify':
        world=u.EditorLoadingAndSavingUtils.load_map(MAP)
        assert world
    else:
        world=u.EditorLoadingAndSavingUtils.new_blank_map(False)
        for r in plan['items']:
            key=r['key']
            a=spawn(u.StaticMeshActor,r['at'],r['id'],r['yaw'],r['tag'])
            c=a.static_mesh_component
            mesh=load(base+'/Meshes/SM_'+key)
            assert c.set_static_mesh(mesh)
            c.set_mobility(mob.MOVABLE if r['tag'] in ('Door','Handle') else mob.STATIC)
            solid=bool(modules['assets'][key]['hulls'])
            c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
            c.set_editor_property('can_ever_affect_navigation',solid)
            c.set_cast_shadow(key not in ('Pane','Fluorescent','GuardLamp','Bundle','Drop'))
            c.set_receives_decals(key in ('Floor','Wall180','Join','Observation','Portal','Wall80','Corner'))
            for src,dst in r['swap'].items():
                slot=c.get_material_index('MI_'+src)
                assert slot>=0
                c.set_material(slot,load(base+'/Materials/MI_'+dst))
        for i,r in enumerate(plan['decals']):
            a=spawn(u.DecalActor,r['at'],'Mark_%02d_'%i+r['key'],rot=u.Rotator(yaw=r['yaw'],pitch=r['pitch']))
            d=a.get_component_by_class(u.DecalComponent)
            d.set_editor_properties(dict(decal_material=load(base+'/Materials/MI_'+r['key']),decal_size=v(*r['size']),
                                         fade_screen_size=.0005,sort_order=r['priority']))
        a=spawn(u.PlayerStart,plan['spawn'],'Lift',yaw=5)
        a.set_editor_property('player_start_tag','Lift')
        lighting()
        volume(u.NavMeshBoundsVolume,'Transit Navigation',(900,200,95),(925,432,134))
        volume(u.LightmassImportanceVolume,'Transit indirect bounds',(900,200,160),(951,451,220))
        assert u.EditorLoadingAndSavingUtils.save_map(world,MAP)
    measures={}
    lookup={r['id']:r for r in plan['items']}
    markings=[]
    for a in actors.get_all_level_actors():
        assert not isinstance(a,u.BlockingVolume)
        if isinstance(a,u.DecalActor):
            d=a.get_component_by_class(u.DecalComponent)
            markings.append(d.get_editor_property('decal_material').get_name())
        if not isinstance(a,u.StaticMeshActor): continue
        name=a.get_actor_label()
        r=lookup[name]
        assert name not in measures
        key=r['key']
        c=a.static_mesh_component
        assert c.static_mesh.get_name()=='SM_'+key and c.get_world_scale()==v(1,1,1)
        assert (c.get_world_location()-v(*r['at'])).length()<.02
        assert (c.get_forward_vector()-u.Rotator(yaw=r['yaw']).get_forward_vector()).length()<.0001
        solid=bool(modules['assets'][key]['hulls'])
        assert (c.get_collision_enabled().value in (1,3))==solid,(name,solid)
        if solid:
            for channel in [u.CollisionChannel.ECC_PAWN,u.CollisionChannel.ECC_VISIBILITY]:
                assert c.get_collision_response_to_channel(channel).value==2,(name,channel)
        assert c.get_editor_property('can_ever_affect_navigation')==solid
        assert all(c.get_material(i) for i in range(c.get_num_materials()))
        measures[name]=dict(key=key,blocks=solid)
    assert len(measures)==len(lookup)
    assert len(markings)==len(plan['decals'])
    (LAB/'Placed.json').write_text(json.dumps(dict(actors=measures,marks=markings),indent=2))
    print('TRANSIT placement PASS',len(measures),len(markings),flush=True)

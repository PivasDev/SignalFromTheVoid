"""Generate the standalone R17 map only. Do not run over manual map edits."""
import unreal as u
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from Layout import ROOMS,walls,BREAKERS
V,R=u.Vector,u.Rotator
lib=u.EditorAssetLibrary
sub=u.get_editor_subsystem(u.EditorActorSubsystem)
els=u.EditorLoadingAndSavingUtils
world=els.new_blank_map(False)
base='/Game/SFV/R17/'
cube=lib.load_asset('/Engine/BasicShapes/Cube')
zone='Site'
def actor(cls,name,x,y,z,rot=R()):
    a=sub.spawn_actor_from_class(cls,V(x,y,z),rot)
    assert a,name
    a.set_actor_label(name)
    a.set_folder_path('R17/'+zone)
    return a

def mesh(name,x,y,z,yaw=0,dim=(1,1,1),mat=None,solid=False,hidden=False,pitch=0):
    a=actor(u.StaticMeshActor,name,x,y,z,R(yaw=yaw,pitch=pitch))
    c=a.static_mesh_component
    item=cube if mat else lib.load_asset(base+'Meshes/SM_'+name)
    assert item,name
    c.set_static_mesh(item)
    if mat:
        c.set_material(0,lib.load_asset(base+'Materials/MI_'+('Iron' if hidden else mat)))
    a.set_actor_scale3d(V(*dim))
    c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
    if hidden:
        c.set_hidden_in_game(True)
        c.set_visibility(False)
        c.set_cast_shadow(False)
    return a
def box(x,y,z,w,d,h,mat='Iron',solid=False,yaw=0):
    mesh(mat,x,y,z,yaw,(w/100,d/100,h/100),mat,solid,mat=='Block')
def sign(i,x,y,z,w,h,yaw=0,pitch=0):
    mesh('Print'+str(i),x,y,z,yaw,(.12,w/100,h/50),pitch=pitch)
def lamp(x,y,z,power,radius,warm=False,target=None):
    rot=u.MathLibrary.find_look_at_rotation(V(x,y,z),V(*target)) if target else R()
    a=actor(u.SpotLight if target else u.PointLight,'Task' if target else 'Bounce',x,y,z,rot)
    l=a.get_component_by_class(u.LightComponent)
    l.set_mobility(u.ComponentMobility.MOVABLE)
    l.set_cast_shadows(bool(target))
    l.set_intensity_units(u.LightUnits.CANDELAS)
    l.set_intensity(power)
    l.set_light_color(u.LinearColor(1,.24,.061,1) if warm else u.LinearColor(.54,.84,.96,1))
    l.set_attenuation_radius(radius)
    l.set_source_radius(6)
    l.set_volumetric_scattering_intensity(1.5 if target else .63)
    if target:
        l.set_inner_cone_angle(28)
        l.set_outer_cone_angle(61)
    else:
        l.set_source_length(39)
def rack(x,y,yaw=0,archive=False):
    mesh('Files' if archive else 'Rack',x,y,0,yaw)
    box(x,y,109,55,84,218,'Block',True,yaw)
for zone,(a,b,c,d,h) in ROOMS.items():
    nx=round((b-a)/300) or 1
    ny=round((d-c)/300) or 1
    for j in range(nx):
        for k in range(ny):
            box(a+(j+.5)*(b-a)/nx,c+(k+.5)*(d-c)/ny,-9,(b-a)/nx,(d-c)/ny,18,'Tile',True)
    box((a+b)/2,(c+d)/2,h+10,b-a,d-c,20,'Cast',True)
    for j in range(round((b-a)/200)):
        mesh('Tray',a+(j+.5)*(b-a)/round((b-a)/200),(c+d)/2-43,h-29,0,((b-a)/round((b-a)/200)/200,1,1))
for zone,x,y,length,h,yaw in walls():
    dx,dy={0:(1,0),180:(-1,0),90:(0,1),-90:(0,-1)}[yaw]
    n=max(1,round(length/290))
    for j in range(n):
        t=(j+.5-n*.5)*length/n
        box(x+dx*9-dy*t,y+dy*9+dx*t,h/2,18,length/n,h,'Cast',True,yaw)
    for offset,z,thick,height,material in [(-1,8,4,16,'Iron'),(-1,119,3,3,'Rust'),(-2,h-12,8,24,'Iron')]:
        box(x+dx*offset,y+dy*offset,z,thick,length,height,material,False,yaw)
zone='Thresholds'
for x,y,angle in [(490,0,0),(1320,0,0),(0,-350,90),(1560,-350,90)]:
    for s in (-1,1):
        px,py=(x+s*97,y) if angle else (x,y+s*107)
        box(px,py,116,35,14,232,'Iron',True,angle)
        box(px,py,53,37,15,63,'Yellow',False,angle)
        box(px,py,161,37,14,57,'Mint',False,angle)
    box(x,y,274,33,220,94,'Green',True,angle)
    box(x,y,234,42,222,14,'Iron',False,angle)
    box(x,y,1,27,186,2,'Steel',False,angle)
zone='Control'
mesh('Station',449,160,0)
box(432,233,42,85,191,84,'Block',True)
box(466,233,131,27,190,94,'Block',True)
mesh('Chair',308,252,0,-27)
box(308,252,40,46,49,80,'Block',True,-27)
mesh('Coffee',403,264,84,20)
mesh('Tools',414,293,84,-10)
mesh('Phone',417,166,84,0)
mesh('Extinguisher',410,-133,0,25)
sign(4,479,219,226,142,62)
sign(6,471,-218,177,133,69)
sign(5,470,0,270,125,50)
sign(28,475,316,219,51,55)
sign(24,439,310,104,21,25)
sign(20,271,-345,217,46,46,-90)
sign(7,0,-327,272,122,41,-90)
sign(31,160,-344,159,69,39,-90)
for x in (-217,-132):
    rack(x,315,90)
for x in (-231,-143,358,445):
    rack(x,-316,-90)
for y in (-235,-147,158,246):
    rack(-264,y,180,True)
for x,y in [(127,-165),(362,-230),(-157,141),(355,240)]:
    mesh('Fixture',x,y,277,90 if x==127 else 0)
mesh('Cage',442,129,211)
lamp(418,144,207,41,270,True)
lamp(350,239,249,122,458,False,(458,226,90))
lamp(107,-147,249,96,470,False,(240,-174,17))
lamp(331,-205,215,33,384)
lamp(-142,114,221,55,443)
lamp(-145,-242,170,23,312,True)
zone='Link'
for i,x in enumerate((608,804,1000,1196)):
    for s in (-1,1):
        box(x,104*s,123,17,12,246,'Iron')
        box(x,97*s,50,14,2,8,'Amber')
    box(x,0,243,16,220,14)
    if i%2==0:
        mesh('Cage',x,77,206,90)
        lamp(x,52,196,47,323,True)
    sign(29,x,0,1,177,10,0,-90)
for y in (-101,101):
    for h in (135,148):
        box(902,y,h,796,5,6,'Rust')
zone='Archive'
for x in [1420,1506,1592,1678,1764,1850,1936]:
    rack(x,317,90,True)
for y in (-296,188,275):
    rack(1976,y,0,True)
rack(1770,-308,-90,True)
for j in range(15):
    box(1998,0,8+j*15,18,226,14,'Iron',True)
sign(5,1987,0,148,131,73)
sign(17,1342,0,275,126,45,180)
box(1998,-169,133,22,72,115,'Green',True)
sign(16,1983,-169,152,62,35)
for j in range(5):
    box(1982,-194+j*12,123,8,5,7,'Amber' if j==2 else 'Rubber')
mesh('Cage',1972,-172,220)
mesh('Fixture',1727,152,276,90)
lamp(1898,-166,201,66,355,True)
lamp(1680,124,246,89,509,False,(1610,250,62))
lamp(1454,-92,209,31,355)
zone='Power'
for x,y,z in BREAKERS:
    mesh('Breaker',x,y-4,z,-90)
    sign(8 if x<500 else 9,x,-821,225,75,41,-90)
    lamp(x,-753,203,29,229,True)
    mesh('Cage',x+77,-805,187,-90)
for x in [0,1560]:
    lamp(x,-510,191,16,325)
    sign(7,x,-820,162,96,44,-90)
for x in (560,650,820,912):
    rack(x,-797,-90)
for x in (0,760,1550):
    mesh('Fixture',x,-667,242,90)
    lamp(x,-654,214,37,337)
for j,(x,y) in enumerate([(209,116),(187,147),(241,106),(332,-109),(560,-25),(1443,25),(1505,77),(351,145),(322,170)]):
    sign(21+j%5,x,y,.45,20,28,j*53,-90)
zone='Lighting'
pvol=actor(u.PostProcessVolume,'R17 exposure',0,0,160)
pvol.set_editor_property('unbound',True)
p=pvol.get_editor_property('settings')
for k,v in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,
                auto_exposure_bias=-2.,vignette_intensity=.38,bloom_intensity=.55,bloom_threshold=.84,
                ambient_occlusion_intensity=1.,ambient_occlusion_radius=72.,film_grain_intensity=.15,
                screen_space_reflection_intensity=85.,screen_space_reflection_max_roughness=.62,motion_blur_amount=0.).items():
    p.set_editor_property('override_'+k,True)
    p.set_editor_property(k,v)
pvol.set_editor_property('settings',p)
fog=actor(u.ExponentialHeightFog,'Haze',0,0,0).get_component_by_class(u.ExponentialHeightFogComponent)
fog.set_editor_properties(dict(fog_density=.092,fog_height_falloff=.22,fog_inscattering_luminance=u.LinearColor(.025,.039,.044,1),
    enable_volumetric_fog=True,volumetric_fog_distance=2560.,volumetric_fog_extinction_scale=3.4))
actor(u.PlayerStart,'Intake',-136,19,94,R(yaw=8))
sub.select_nothing()
assert els.save_map(world,'/Game/SFV/Maps/L_R17')
u.log('R17 level OK')

"""Temporary fittings with P1/P2 clearance. All use points remain on the §4.1 anchors."""
import unreal as u


def dock(b):
    def part(name,point,size,material,solid=False):
        return b.box('Charger '+name,point,size,b.POST+'/Materials/MI_'+material,solid,folder='B03 Checkpoint/Charger')

    # Shelf top 102. The actual 13 x 7 x 9 cm shoe is fixed to a 24 cm pedestal.
    x,y=995,-233
    part('foot',(x,y-3.45,102.72),(19,15.57,1.35),'Steel',True)
    part('foot seal',(x,y-3.45,103.53),(16.12,12.95,.31),'Rubber')
    part('upright',(x,y-3.5,114.72),(11,6.12,22.64),'Iron',True)
    part('trim',(x,y-.397,114.74),(9.83,.41,20.87),'Verde')
    part('socket feed',(x,y-.07,119.55),(8.42,.34,4.29),'Brass')
    for s in (-1,1):
        part('bolt '+str(s),(x+s*3.47,y+.13,119.55),(.8,.21,.8),'Nickel')
        part('rib '+str(s),(x+s*4.38,y-.11,109.7),(.35,.34,11.02),'Nickel')
    part('shoe',(x,y,127.51),(13,9,2.98),'Rubber')
    part('clip',(x,y-3.55,130.56),(13,1.9,4.92),'Iron')
    for s in (-1,1):
        part('guide '+str(s),(x+s*5.87,y,130.95),(1.26,9,4.14),'Steel')
    part('jaw',(x,y+3.68,129.39),(12.3,1.64,1.78),'Iron')
    part('diodeseat',(x,y+4.57,127.69),(6.9,.26,1.39),'Steel')
    part('diode',(x,y+4.756,127.69),(4.13,.14,.71),'Pilot')
    cls=b.assets.load_blueprint_class(b.BASE+'/Vector/BP_Vector')
    receiver=b.spawn(cls,(x,y,138.01),'D-17 Vector','Vector17',folder='B03 Checkpoint/Charger')
    c,=receiver.get_components_by_class(u.PoseableMeshComponent)
    assert c.get_skinned_asset().get_name()=='SK_Vector' and c.get_num_materials()==4
    assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    gloves,=receiver.get_components_by_class(u.SkeletalMeshComponent)
    assert gloves.get_skinned_asset().get_name()=='SK_Hands' and not gloves.is_visible()
    b.light('Contact lamp',(973,-217,158),1.84,(1.,.87,.67),52,(995,-233,136),(9.,3.),
            group='Permanent',spec=.12)

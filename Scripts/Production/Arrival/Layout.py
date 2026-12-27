"""Single placement table shared by Unreal, the Blender assembly and the handoff."""
from Run import LAB,ART,ROOT,read,write,CORE
from collections import Counter
import math
source=read(ROOT/'docs/Production/Environment/Descent/Descent.json')
rooms={r['id']:r['bounds'] for r in source['rooms']}
assert rooms['ST']==[-200,-300,200,300] and rooms['AP']==[200,-300,800,300]
assert rooms['CP']==[800,-300,1400,300] and source['door']==[120,220]
sets={'Arrival':read(LAB/'Modules.json')['assets'],'Transit':read(ART.parent/'Transit/Modules.json')['assets'],
      'Post':{k[3:]:v for k,v in read(ART.parent/'Checkpoint/Post01.json')['meshes'].items()}}
items=[]
joints=[]
counts=Counter()
marks=[]
points=[]
S=(-1,1)
def put(key,x=0,y=0,z=0,yaw=0,tag='',lib=None):
    lib=lib or ('Arrival' if key in sets['Arrival'] else 'Transit')
    m=sets[lib][key]
    counts[key]+=1
    r=dict(id=key+'_%02d'%counts[key],lib=lib,key=key,at=[x,y,z],yaw=yaw,tag=tag,solid=bool(m['hulls']))
    items.append(r)
    return r
def socket(r,tag):
    x,y,z,yaw=sets[r['lib']][r['key']]['sockets'][tag]
    a=math.radians(r['yaw'])
    u,v,w=r['at']
    return [round(u+x*math.cos(a)-y*math.sin(a),5),round(v+x*math.sin(a)+y*math.cos(a),5),round(w+z,5),r['yaw']+yaw]
def snap(r,tag,key,moving=True):
    a=put(key,*socket(r,tag),tag='Move' if moving else '')
    joints.append([r['id'],tag,a['id']])
    return a
def use(r,tag,name):
    x,y,z,yaw=socket(r,tag)
    assert yaw==180 and 90<=z<=140
    points.append(dict(id=name,owner=r['id'],socket=tag,at=[x,y,z],yaw=yaw,reach=200,minCosine=.97,twoSided=False,
                       approach=[x-110,y,160],interface='ISFVAction',hold=0))
def mark(key,x,y,z,yaw,w,h,floor=False,d=1.8,priority=1):
    marks.append(dict(key=key,at=[x,y,z],size=[d,w/2,h/2],pitch=-90 if floor else 0,yaw=yaw,priority=priority))
frame=put('LiftFrame')
for key in ('LiftFloor','LiftLining','LiftDoorGear'):put(key)
snap(frame,'Left','LiftLeft')
snap(frame,'Right','LiftRight')
panel=snap(frame,'Console','LiftConsole',False)
panel['tag']='Rig'
snap(panel,'Open','LiftKey')
snap(panel,'Stop','LiftMushroom')
use(panel,'UseOpen','Ch01.Lift.Doors')
use(panel,'UseStop','Ch01.Lift.Stop')
put('LiftDial',176,0,242.25,180)
put('LiftNotice',175.61,-111,174.5,180)
put('LiftLimit',175.61,-111,118,180)
put('LiftLivery',-187.62,0,172)
for i in [-1,0,1]:
    put('LiftRail',-187.6,183*i,101)
    mark('RailWear',-187.67,183*i,96,180,156,22)
for s in S:
    for x in [-93,84]:
        put('LiftRail',x,287.6*s,100,-90*s)
        mark('RailWear',x,287.68*s,98,s*90,138,27)
    put('LiftAir',-187.63,151*s,225)
    put('LiftAir',175.61,215*s,206,180)
    put('LiftRepair',175.61,210*s,69,180)
    put('Fluorescent',-8,s*133,286)
    put('GuardLamp',175.6,152*s,188,180)
    put('Inspection',-39,s*287.6,179,-90*s)
    put('Grille',-33,287.64*s,41,-90*s)

for y in [99,117]:mark('Hand',164.45,y,131 if y==99 else 100,0,20,23,d=.28)
put('LiftRepair',-187.6,-78,72)
for y in [-114,115]:
    mark('Chip',175.62,y,25,0,68,43)
mark('Wheelmark',5,-11,0,-91,330,114,True)
# Platform, loading side and the third observation bay.
put('LandingLintel',200)
put('LevelPlate',210.53,-224,161)
put('DutyBoard',470,-290,158,90)
for x in (300,500,700):
    for y in (-200,0,200):put('Floor',x,y);put('Ceiling',x,y,320)
    for s in S:
        if x==700 and s<0:
            put('Observation',x,-300,0,90)
            put('WindowFrame',x,-300,0,90)
            put('Pane',x,-300,0,90)
        else: put('Wall180',x,s*300,0,-90*s)
        put('Skirt200',x,s*290,0,-90*s)
    put('Duct200',x,153,260)
    put('Trapeze',x+18,153,260)
    for y,z,d in [(236,264,200),(266,238,100),(266,216,50)]:
        put('Pipe'+str(d),x,y,z)
        if x<700:put('Flange'+str(d),x+100,y,z)
    put('Saddle',x+22,236,260)
    put('Cleat',x,290,227,-90)
    for k in ['Tray','Bundle']:put(k,x,-146,260)
    put('Tie',x,-146,260)
for x in (200,400,600):
    for s in S:put('Join',x,300*s)
for x in (365,610):put('DockBeam',x,0,320)
put('Fluorescent',280,0,320,90)
put('Fluorescent',484,0,320,90)
put('Grille',297,-290,48,90)
put('FeedBox',294,-290,134,90)
put('Conduit',294,-290,134,90)
put('ArrivalIndex',789.92,0,250.5,180)
put('Residence',789.94,148,189,180)
put('GuardLamp',789.9,-205,189,180)
put('GuardLamp',210.53,208,199)
radio=put('ArrivalRadio',789.91,-112,145,180,'Rig')
snap(radio,'Grille','RadioGrille',False)
snap(radio,'Needle','RadioNeedle')
snap(radio,'Push','RadioKey')
use(radio,'UseRadio','Ch01.Lift.Intercom')
latch=put('LatchBed',789.91,103,121,180,'Rig')
snap(snap(latch,'Slider','LatchRod'),'Grip','LatchKnob')
use(latch,'UseLatch','Ch01.Reception.Latch')
put('LandingBar',777,0,0,0,'Move')
put('LandingGuide',777)
put('Cart',439,182,.01,0,lib='Post')
put('Freight',571,232)
put('Freight',651,231,0,180)
put('Freight',651,231,46,180)
put('Danger',210.55,222,122)
put('Grille',210.51,-220,53)
put('Inspection',458,290,137,-90)
for x in (326,585):put('Rail',x,278)
for x in (219,692): put('RailEnd',x,278,0,0 if x==692 else 180)
for s in S:
    mark('Rust',344,290*s,201,s*90,171,221)
    mark('Seep',648,290*s,183,s*90,183,249)
    mark('Chip',491,290*s,59,s*90,271,112)
    mark('Rust',790,239*s,195,0,104,229)
    mark('Seep',210.55,225*s,189,180,134,250)
mark('Line',507,95,0,-90,522,90,True)
mark('Line',508,-94,0,-90,501,80,True)
mark('Arrow',444,0,0,-90,100,80,True,priority=3)
mark('Arc',358,110,0,-90,321,292,True)
mark('Wheelmark',547,-20,0,-87,481,128,True)
for x,y,w,h in [(415,194,254,174),(652,176,208,130),(669,-106,189,99),(255,-86,109,149),(392,-222,141,103)]:
    mark('Seep',x,y,0,x%61,w,h,True)
mark('Footprint',300,0,0,0,578,996,True,d=.43,priority=5)
# Keep the checkpoint itself at its real coordinates. Its demonstration return used to close AP at X=599.
for k,s in sets['Post'].items():
    if k not in ('Returns','Cart','Windows'):put(k,*s['at'],tag=s['state'],lib='Post')
for x in (900,1100): put('Pane',x,-300,0,90)
# The short back wall behind the desk follows the approved Post01 cutaway.
for x in (700,900,1100,1300):
    put('Floor',x,-400);put('Ceiling',x,-400,320)
    put('Floor',x,-600);put('Ceiling',x,-600,320)
    put('Wall180',x,-620,0,90)
    if x!=700:put('Join',x-100,-620)  # The west return already spans this corner.
for x in (600,1400):
    for y in (-400,-600):put('Wall180',x,y)
    put('Join',x,-500)
put('Cabinet',665,-520,18,0,lib='Post')
# Distant framing of TR and NX, not the branching gameplay route.
for x in range(1500,3600,200):
    for y in (0,200):
        put('Floor',x,y);put('Ceiling',x,y,320)
    for y in (-100,300):
        put('Wall180',x,y,0,90 if y==-100 else -90)
        # The first pair is already closed by Post01's 20 cm wall. A second
        # material at X=1390 flickered beside the red lamp when walking up to it.
        if x!=1500:put('Join',x-100,y)
    if x%400==300 and x>1600:put('Fluorescent',x,0,320)
    put('Duct200',x,202,260)
    put('Tray',x,-45,260)
    put('Bundle',x,-45,260)
    put('Tie',x,-45,260)
for x in (3200,3600):
    put('Portal',x);put('Jamb',x);put('Sill',x)
    put('Wall180',x,200)
    put('Join',x,100)
    if x==3600:
        put('Leaf',3588,-62.7)
        put('Wheel',3587,0,132,180)
        put('GuardLamp',3590,0,260,180)
put('Fluorescent',3470,0,320)
assert set(sets['Arrival'])<=set(counts)
assert len(set((a['lib'],a['key'],*a['at'],a['yaw']) for a in items))==len(items)
write(LAB/'Layout.json',dict(spawn=[0,0,94],tag='Lift',eye=160,core=CORE,points=points,joints=joints,items=items,decals=marks))
print(len(items),len(marks),points)

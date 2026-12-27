"""One placement list feeds Blender, the Unreal map, collision checks and the catalogue.
UE centimetres, RH Blender changes are confined to the exporters. All angles in degrees.
"""
import json,math
from pathlib import Path
from collections import Counter
from Run import ROOT,LAB
M=json.loads((LAB/'Modules.json').read_text(encoding='utf8'))['assets']
plan=json.loads((ROOT/'docs/Production/Environment/Descent/Descent.json').read_text(encoding='utf8'))
assert next(r for r in plan['rooms'] if r['id']=='TR')['bounds']==[1400,-100,3200,300]
items=[]
counts=Counter()
decals=[]
lights=[]
anchors=[]
def place(key,x,y,z=0,yaw=0,tag='',swap=None,zone='Hall'):
    assert key in M and (not swap or set(swap)<=set(M[key]['lods'][0]['slots'])), key
    counts[key]+=1
    label=key+'_'+str(counts[key]).zfill(2)
    r=dict(id=label,key=key,at=[x,y,z],yaw=yaw,tag=tag,swap=swap or {},zone=zone)
    items.append(r)
    return r


def lock(parent,point,child,yaw=0,**kw):
    p=M[parent['key']]['sockets'][point]
    x,y,z=parent['at']
    a=math.radians(parent['yaw'])
    placed=place(child,round(x+math.cos(a)*p[0]-math.sin(a)*p[1],5),
              round(y+math.cos(a)*p[1]+math.sin(a)*p[0],5),round(z+p[2],5),
              parent['yaw']+yaw,**kw)
    anchors.append((parent['id'],point,placed['id']))
    return placed


def tile(x,y):
    place('Floor',x,y)
    place('Ceiling',x,y,320)


def portal(x,y,yaw,leaf=''):
    wall=place('Portal',x,y,0,yaw)
    frame=lock(wall,'Trim','Jamb')
    lock(frame,'Sill','Sill')
    if leaf:
        opened=leaf=='Power'
        door=lock(frame,'Leaf','Leaf',90 if opened else 0,tag='Door' if opened else '',
                  swap={'Coat':('Moss' if leaf=='Stop' else 'Dark')} if leaf in ('Stop','Service') else {})
        if leaf=='Stop': lock(door,'Plate','Wheel')
        else: lock(door,'Handle','Lever',tag='Handle' if opened else '')


def shell():
    for x in range(100,1800,200):
        for y in (-100,100):
            tile(x,y)
        for sign in [-1,1]:
            if sign>0 and x in (500,700):
                w=place('Observation',x,200,0,-90)
                trim=lock(w,'Window','WindowFrame')
                lock(trim,'Pane','Pane')
            elif sign>0 and x==900: portal(x,200,-90,'Power')
            elif sign<0 and x==1300: portal(x,-200,90,'Service')
            else: place('Wall180',x,sign*200,0,-90*sign)
    for s in [-1,1]:
        for x in range(200,1800,200): place('Join',x,200*s)
        for x in (0,1800):
            yaw={(0,-1):0,(0,1):-90,(1800,1):180,(1800,-1):90}[x,s]
            place('Corner',x,200*s,0,yaw)
        for x in (0,1800):
            if s<0: portal(x,-100,0 if not x else 180,'Stop' if x else 'Entry')
            else: place('Wall180',x,100)
        place('Join',1400,100*s)
        place('Wall80',1400,150*s)
    place('Join',0,0)
    place('Join',1800,0)
    portal(1400,0,180)
    # Short return inside the power room. It is a cutaway of PW for testing.
    for x in (500,700,900):
        for y in (300,500): tile(x,y)
        place('Wall180',x,600,0,-90)
    for x in (400,1000):
        for y in (300,500): place('Wall180',x,y,0,0 if x==400 else 180)
        place('Join',x,400)
        place('Corner',x,600,0,-90 if x==400 else 180)
    for x in (600,800): place('Join',x,600)
    for x in [380,1020]:
        place('Beam',x,0,320)
        for s in [-1,1]: place('Column',x,s*168)
    # Butt joints at portals, square returns against the back wall.
    for s in (-1,1):
        for x in range(100,1800,200):
            if (s==1 and x==900) or (s==-1 and x==1300):
                place('Skirt27',x-86.5,190*s,0,-90*s)
                if x==1300: place('Skirt13_68',1379.84,190*s,0,-90*s)
                else: place('Skirt27',x+86.5,190*s,0,-90*s)
            elif x not in (100,1300,1500,1700):
                place('Skirt200',x,190*s,0,-90*s)
            else:
                place('Skirt186_68',x+(6.66 if x in (100,1500) else -6.66),190*s,0,-90*s)
    for x,yaw in [(10,0),(1790,180)]:
        place('Skirt100',x,140,0,yaw)
        place('Skirt117',x,31.5,0,yaw)
        place('Skirt17',x,-181.5,0,yaw)
    for f in (-1,1):
        for s in (-1,1): place('Skirt117',1400+10*f,s*131.5,0,90-90*f)
    for x in [410,990]:
        for y in (306.66,493.34): place('Skirt186_68',x,y,0,0 if x==410 else 180)
    for x in (500,900):
        place('Skirt100',x-40,590,0,-90)
        place('Skirt80',x+50,590,0,-90)
    place('Skirt200',700,590,0,-90)
    for x in (505,695): place('Skirt190',x,210,0,90)
    place('Skirt27',803.5,210,0,90)
    place('Skirt17',981.5,210,0,90)


def services():
    def add(key,x,y,z,yaw=0): return place(key,x,y,z,yaw,zone='Runs')
    for x in range(110,1210,200):
        add('Duct200',x,-90,260)
        add('Trapeze',x+34,-90,260)
    add('Elbow',1260,-90,260)
    add('Duct50',1260,-165,260,-90)
    for x in range(110,1010,200):
        add('Pipe200',x,-133,260)
        add('Saddle',x+5,-133,260)
    for x in range(210,1011,200): add('Flange200',x,-133,260)
    add('Return',1010,-133,260)
    for diameter,z in [(100,238),(50,216)]:
        for x in (500,700,900):
            add('Pipe'+str(diameter),x,-168,z)
        for x in (400,600,800,1000):
            add('Flange'+str(diameter),x,-168,z)
    add('Sleeve',393,-168,227)
    add('Sleeve',1007,-168,227,180)
    for x in [429,575,744,967]: add('Cleat',x,-190,227,90)
    for x in (515,686,852):
        a=add('Bypass' if x==686 else 'Riser',x,-190,0,90)
        lock(a,'Feed','Tap',zone='Runs')
        lock(a,'Wheel','Wheel',zone='Runs',swap={'Red':'Ochre'} if x==686 else {})
    for x in (580,780): add('Rail',x,-98,0)
    add('RailEnd',480,-98,0,180)
    add('RailEnd',880,-98,0)
    for x in range(200,1300,200):
        a=add('Tray',x,104,260)
        add('Bundle',x,104,260)
        add('Tie',x+(47 if x!=1000 else -45),104,260)
    add('Terminal',10,104,260)
    add('Terminal',1390,104,260,180)
    for x in [262,601,898,1205]:
        add('Box',x,190,290,-90)
        add('Drop',x,190,290,-90)
    for x in (200,1100):
        add('FeedBox',x,190,134,-90)
        add('Conduit',x,190,134,-90)


def detail():
    for x in [482,588,703,827,932]:
        style={482:{'Coat':'Moss','Signal':'Black'},588:{'Coat':'Dark'},827:{'Coat':'Moss'},932:{'Pilot':'Black'}}
        place('FuseBank' if x in (588,827) else 'Relay',x,577,0,-90,swap=style.get(x),zone='PW')
    place('Diagram',410,377,159)
    place('FeedBox',990,430,134,180)
    place('Conduit',990,430,134,180)
    place('Inspection',231,-190,115,90)
    for x,y in [(1100,-190),(1670,190)]:
        place('Inspection',x,y,126,90 if y<0 else -90,swap={'Coat':'Moss'} if y>0 else {})
    for x,y in [(94,-190),(314,190),(1189,190),(1535,-190)]:
        place('Grille',x,y,48,90 if y<0 else -90)
    place('PowerPlate',710,190,269,-90,'Sign')
    place('TransitPlate',1390,0,261,180,'Sign')
    place('PostPlate',10,81,174,0,'Sign')
    place('Section',1790,92,159,180)
    place('Danger',1230,190,154,-90)
    place('Diagram',1532,190,150,-90)
    place('Grille',1532,190,63,-90)
    place('GuardLamp',1390,-113,184,180,'ReserveLamp')
    place('GuardLamp',10,100,224,0,'ReserveLamp')
    place('GuardLamp',1790,0,253,180,'ReserveLamp')
    for x in [172,538,863,1203,1587]:
        place('Fluorescent',x,0,320,0,'MainLamp')
    place('Fluorescent',658,422,320,0,'Permanent')


def mark(kind,x,y,z,yaw,w,h,plane='floor',priority=0):
    decals.append(dict(key=kind,at=[x,y,z],yaw=yaw,pitch=-90 if plane=='floor' else 0,
                       size=[2,w/2,h/2],priority=priority))


def trace():
    mark('Line',688,76,0,-90,1215,130,priority=2)
    mark('Line',847,120,0,0,94,125,priority=2)
    mark('Line',952,120,0,0,94,125,priority=2)
    mark('Arrow',1142,-1,0,-90,92,64,priority=2)
    mark('Wheelmark',490,-8,0,-92,1060,155)
    mark('Wheelmark',1042,-11,0,-85,811,175)
    mark('Wheelmark',913,238,0,5,268,147)
    for x,y,a,w,h in [(580,-101,33,320,190),(902,58,5,168,241),(305,87,27,240,162),
                      (1378,-117,27,243,148),(1570,114,-32,269,148),(710,383,16,313,221)]:
        mark('Seep',x,y,0,a,w,h,priority=1)
    for x,sign,z,w,h in [(74,-1,215,106,240),(506,-1,135,164,262),(808,-1,189,74,239),
                         (937,-1,282,175,131),(281,1,278,121,163),(1134,1,182,155,280),
                         (1568,-1,150,208,303),(996,1,61,80,162),(650,1,54,257,89)]:
        mark('Rust',x,190*sign,z,90*sign,w,h,'wall',1)
    for x,sign,z,w,h in [(93,1,29,193,76),(817,1,70,89,90),(139,-1,45,211,71),
                         (496,1,26,156,52),(904,-1,73,255,120),(1681,-1,72,217,135),(1229,1,33,309,103)]:
        mark('Chip',x,190*sign,z,90*sign,w,h,'wall',2)


def main():
    shell()
    services()
    detail()
    trace()
    # World-space baked contact sheet is local to this test room. Exclude it in other layouts.
    mark('Ground',900,200,0,0,1024,2048,priority=4)
    missing=set(M)-set(counts)-{'Metre'}
    assert not missing,missing
    assert len({(p['key'],*p['at'],p['yaw']) for p in items})==len(items)
    data=dict(originUE=[1400,100,0],spawn=[160,0,94],items=items,anchors=anchors,decals=decals,counts=counts)
    (LAB/'Layout.json').write_text(json.dumps(data,indent=2),newline='\n')
    print('Placed',len(items),'modules',len(counts),'unique',len(decals),'decals')
if __name__=='__main__': main()

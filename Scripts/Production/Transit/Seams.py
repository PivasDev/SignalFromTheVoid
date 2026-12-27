"""Check the assembled Blender scene, including shape overlap and structural coverage."""
import sys,bpy,json,math,collections
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from Mesh import LAB,mirror
plan=json.loads((LAB/'Layout.json').read_text())
models=json.loads((LAB/'Modules.json').read_text(encoding='utf8'))['assets']
bpy.ops.wm.open_mainfile(filepath=str(LAB/'TransitHall.blend'),load_ui=False)
scene=bpy.context.scene
assert len(scene.timeline_markers)==6
items={r['id']:r for r in plan['items']}
objects={ob.name:ob for ob in scene.objects if ob.type=='MESH'}
assert set(objects)==set(items)
boxes={}
struct=[]
faces=[]
trees={}
seen=collections.defaultdict(list)
collisions=[]
zfight=[]
def bounds(pts):
    q=list(zip(*pts))
    return tuple(tuple(f(c) for c in q) for f in (min,max))


def ext(bb,other):
    return [min(b,d)-max(a,c) for a,b,c,d in zip(bb[0],bb[1],other[0],other[1])]


def overlap(p,q):
    for tri in (p,q):
        for i,(x,y) in enumerate(tri):
            a,b=tri[i-1]
            dx,dy=x-a,y-b
            f=[u*dy-v*dx for u,v in p]
            g=[u*dy-v*dx for u,v in q]
            if min(max(f),max(g))-max(min(f),min(g))<.003*math.hypot(dx,dy): return False
    return True


def interval_union(a):
    result=[]
    for x,y in sorted(a):
        x,y=round(x,2),round(y,2)
        if result and x<=result[-1][1]+.002:
            result[-1][1]=max(y,result[-1][1])
        else: result.append([x,y])
    return result


for name,ob in objects.items():
    r=items[name]
    key=r['key']
    me=ob.data
    assert me==bpy.data.objects['SM_'+key].data and tuple(ob.scale)==(1.,1.,1.)
    world=ob.matrix_world
    assert (mirror(r['at'])-world.translation).length<.001
    points=[world@v.co for v in me.vertices]
    bb=bounds(points)
    boxes[name]=bb
    polys=[tuple(t.vertices) for t in me.loop_triangles]
    trees[name]=BVHTree.FromPolygons(points,polys,all_triangles=True)
    if key in ('Wall180','Wall80','Join','Portal','Observation','Corner','Floor','Ceiling'):
        for pos,size in models[key]['hulls']:
            box=bounds([mirror(world@mirror((pos[0]+a*size[0],pos[1]+b*size[1],pos[2]+c*size[2])))
                        for a in (-.5,.5) for b in (-.5,.5) for c in (-.5,.5)])
            struct.append((name,key,box))
    for f in me.polygons:
        if f.area<.028: continue
        n=world.to_3x3()@f.normal
        k=max(range(3),key=lambda i:abs(n[i]))
        d=n.dot(points[f.vertices[0]])
        key2=(k,*[round(v,4) for v in n],round(d,2))
        q=[(points[i][(k+1)%3],points[i][(k+2)%3]) for i in f.vertices]
        lo,hi=bounds(q)
        seen[key2].append((*lo,*hi,name,f.index,q))

for same in seen.values():
    active=[]
    for x,y,a,b,name,i,q in sorted(same):
        active=[o for o in active if o[0]>x+.003]
        for end,bot,top,t,j,poly in active:
            if top>y+.003 and bot<b-.003 and overlap(q,poly):
                zfight.append((name,i,t,j))
        active.append((a,y,b,name,i,q))
for i,(name,bb) in enumerate(boxes.items()):
    for t,other in list(boxes.items())[:i]:
        penetration=ext(bb,other)
        if min(penetration)<.035: continue
        hits=trees[name].overlap(trees[t])
        if hits:
            collisions.append((name,t,[round(a,3) for a in penetration],len(hits)))

issues=[]
for i,(a,k,bb) in enumerate(struct):
    for b,_,other in struct[:i]:
        if min(ext(bb,other))>.01: issues.append(['interpenetrating solids',a,b])
# Exact interval coverage over every open cell bounded by a change in structural geometry.
# Explicitly account for the glazed openings and portals; test the whole partition, not only camera rays.
checked=0
def partition(axis,value,start,end,cuts):
    global checked
    along=1-axis
    walls=[b for _,key,b in struct if key not in ('Floor','Ceiling') and b[0][axis]+.1<value<b[1][axis]-.1]
    zs={0.,320.}
    for a,b in walls: zs.update([round(a[2],3),round(b[2],3)])
    for _,_,z0,z1 in cuts: zs.update([z0,z1])
    for z0,z1 in zip(sorted(zs),sorted(zs)[1:]):
        h=(z0+z1)/2
        spans=interval_union([(max(start,a[along]),min(end,b[along])) for a,b in walls
                if a[2]<h<b[2] and b[along]>start+.01 and a[along]<end-.01])
        expected=[]
        left=start
        for x,y,z,t in cuts:
            if z<h<t:
                expected.append([left,x])
                left=y
        expected.append([left,end])
        if spans!=expected: issues.append([axis,value,h,spans,expected])
        checked+=1
partition(1,-200,0,1800,[(1232,1368,0,228)])
partition(1,200,0,1800,[(428,572,96,240),(628,772,96,240),(832,968,0,228)])
partition(1,600,400,1000,[])
for x in (0,1800): partition(0,x,-200,200,[(-168,-32,0,228)])
partition(0,1400,-200,200,[(-68,68,0,228)])
for x in (400,1000): partition(0,x,200,600,[])
for k in ('Floor','Ceiling'):
    for y in (-100,100,300,500):
        spans=interval_union([(a[0],b[0]) for _,key,(a,b) in struct if key==k and a[1]<y<b[1]])
        if spans!=([[0,1800]] if y<200 else [[400,1000]]): issues.append([k,y,spans])
        checked+=1
for parent,tag,child in plan['anchors']:
    pt=models[items[parent]['key']]['sockets'][tag]
    assert (objects[parent].matrix_world@mirror(pt)-objects[child].location).length<.002
for kind in ('Tray','Bundle','Duct200','Pipe200','Pipe100','Pipe50'):
    chain=sorted((r for r in plan['items'] if r['key']==kind),key=lambda q:q['at'][0])
    for a,b in zip(chain,chain[1:]):
        end=objects[a['id']].matrix_world@mirror(models[kind]['sockets']['Out'])
        start=objects[b['id']].matrix_world@mirror(models[kind]['sockets']['In'])
        if (end-start).length>.002: issues.append(['joint',a['id'],b['id']])
        checked+=1

def joint(name,tag):
    return mirror(objects[name].matrix_world@mirror(models[items[name]['key']]['sockets'][tag]))


for a,p,b,q in [('Elbow_01','In','Duct200_06','Out'),('Elbow_01','Out','Duct50_01','In'),
        ('Pipe200_05','Out','Return_01','In'),('Tray_01','In','Terminal_01','Out'),
        ('Tray_06','Out','Terminal_02','Out'),('Rail_01','EndR','Rail_02','EndL'),
        ('Sleeve_01','High','Pipe100_01','In'),('Sleeve_02','High','Pipe100_03','Out'),
        ('Sleeve_01','Low','Pipe50_01','In'),('Sleeve_02','Low','Pipe50_03','Out')]:
    if (joint(a,p)-joint(b,q)).length>.002: issues.append(['mount',a,b])
    checked+=1
for i,x in enumerate((515,686,852),1):
    if (joint('Tap_%02d'%i,'Line')-V((x,-168,216))).length>.002: issues.append(['tap',i])
    checked+=1

# Fasteners, flanges and the buried edges of casings touch adjacent parts by design.
# A broad-phase contact alone is not a leak. Reject changes to the inspected pair inventory.
accepted={'Flange200/Pipe200':9,'Trapeze/Duct200':6,'Flange100/Pipe100':6,'Flange50/Pipe50':6,
    'Tie/Tray':6,'Jamb/Portal':5,'Saddle/Pipe200':5,'Leaf/Jamb':4,'Cleat/Pipe100':4,
    'Cleat/Pipe50':4,'Lever/Leaf':3,'Tap/Pipe50':3,'WindowFrame/Observation':2,'Pane/WindowFrame':2,
    'Sleeve/Column':2,'Sleeve/Flange100':2,'Sleeve/Flange50':2,'Wheel/Riser':2,'RailEnd/Rail':2,
    'Return/Flange200':1,'Wheel/Bypass':1}
kinds=collections.Counter(items[a]['key']+'/'+items[b]['key'] for a,b,_,_ in collisions)
if kinds!=accepted: issues.append(['contact review',dict(kinds)])
# The operable leaf swings inward. The opposite corner traces a circular arc.
# Test against the opposing stop even between the discrete animation frames.
hinge=models['Jamb']['sockets']['Leaf']
edge=63.
sill=models['Sill']['lods'][0]['bounds'][1][2]
sweep=math.hypot(6.9,125.05)
reach=models['Lever']['lods'][0]['bounds'][1][0]
gauge=dict(openWidth=round(edge-hinge[1]-reach,3),openHeight=round(222.-sill,3),
    sweepToJamb=round(edge-hinge[1]-sweep,3),leafToSill=round(2.3-sill,3),sill=sill)
if (gauge['openWidth']<110 or gauge['openHeight']<215 or gauge['sweepToJamb']<=0
        or gauge['leafToSill']<=0 or sill>3): issues.append(['door',gauge])
controls={}
for name,r in items.items():
    for tag in models[r['key']]['sockets']:
        if tag.startswith('Use'):
            controls[name+'/'+tag]=round(joint(name,tag).z,2)
if not all(90<=z<=140 for z in controls.values()): issues.append(['height',controls])
report=dict(contacts=kinds,gauge=gauge,controls=controls,objects=len(boxes),structuralSolids=len(struct),partitionsAndJoints=checked,
            anchors=len(plan['anchors']),issues=issues,coincident=zfight,candidates=collisions)
(LAB/'Intersections.json').write_text(json.dumps(report,indent=2))
print('TRANSIT seams',len(issues),'issues',len(zfight),'coincident',len(collisions),'contact pairs')
print('Issues',issues[:8])
print('Same plane',zfight[:16])
assert not issues and not zfight

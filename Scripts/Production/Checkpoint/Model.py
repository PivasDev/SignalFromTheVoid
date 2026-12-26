"""Checkpoint 01. Centimetres in the Blender basis (X,-Y,Z) from Descent.json."""
from pathlib import Path
import sys, math, json, random
import bpy, bmesh
from mathutils import Vector as V, Matrix
from math import pi,sin,cos,radians
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'Kit')]
import Geometry as kit
import Contact
from Props import ASSETS

ROOT=HERE.parents[2]
LAB=ROOT/'Saved/Post01'
DEST=ROOT/'ArtSource/Production/Checkpoint'
PLAN=json.loads((ROOT/'docs/Production/Environment/Descent/Descent.json').read_text(encoding='utf8'))
CP=next(room for room in PLAN['rooms'] if room['id']=='CP')
assert CP['bounds']==[800,-300,1400,300] and PLAN['window']==[140,100,240] and PLAN['door']==[120,220]
UV=json.loads((LAB/'Maps/UV.json').read_text())
rng=random.Random(17)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.01
scene.unit_settings.length_unit='CENTIMETERS'
kit.FBX=LAB/'FBX'
kit.FBX.mkdir(exist_ok=True)
M=kit.MATERIALS
registry={}
texfiles={}
parts={}

for file in sorted((LAB/'Maps').glob('*_BC.png')):
    name=file.stem[2:-3]
    texfiles[name]={k:'Maps/T_'+name+'_'+k+'.png' for k in ('BC','ORM','N')}
for key in ASSETS:
    texfiles[key]={k:str(next((LAB/'Poly'/key/'textures').glob('*_'+p+'_1k.jpg')).relative_to(LAB).as_posix())
                   for k,p in [('BC','diff'),('N','nor_gl'),('ORM','arm')]}
for name,files in texfiles.items():
    m=bpy.data.materials.new('MI_'+name)
    M[name]=m
    m.use_nodes=True
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    bs=nodes.get("Principled BSDF")
    def tex(k,y):
        n=nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images.load(str(LAB/files[k]),check_existing=True)
        n.location=(-1050,y)
        if k!='BC': n.image.colorspace_settings.name='Non-Color'
        return n.outputs[0]
    rgb=tex('BC',320)
    link(rgb,bs.inputs['Base Color'])
    if name=='Scope':
        link(rgb,bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value=2.
    mask=nodes.new('ShaderNodeSeparateColor')
    mask.location=(-600,0)
    link(tex('ORM',0),mask.inputs[0])
    link(mask.outputs[1],bs.inputs['Roughness'])
    link(mask.outputs[2],bs.inputs['Metallic'])
    normal=nodes.new('ShaderNodeNormalMap')
    normal.location=(-220,-280)
    nm=tex('N',-300)
    if name not in ASSETS:
        sep=nodes.new('ShaderNodeSeparateColor')
        join=nodes.new('ShaderNodeCombineColor')
        sep.location=(-815,-310)
        join.location=(-430,-290)
        inv=nodes.new('ShaderNodeMath')
        inv.location=(-624,-375)
        inv.operation='SUBTRACT'
        inv.inputs[0].default_value=1
        link(nm,sep.inputs[0])
        link(sep.outputs[1],inv.inputs[1])
        for i in range(3): link(inv.outputs[0] if i==1 else sep.outputs[i],join.inputs[i])
        nm=join.outputs[0]
    link(nm,normal.inputs[1])
    link(normal.outputs[0],bs.inputs['Normal'])
kit.surface('Tube',(.69,.87,1),.35,glow=13)
kit.surface('Pilot',(1,.245,.022),.21,glow=5)
kit.surface('Beacon',(1,.132,.017),.29,glow=9)
kit.surface('Bulb',(1,.6,.23),.38,glow=12)
M['Glass']=M['Haze']

def export(obj,hulls,group=''):
    me=obj.data
    name=obj.name
    # Pivot stays local to the assembly. Apply translation only after exporting, to keep matching UCXs.
    Contact.assign(obj)
    b=[V(p) for p in obj.bound_box]
    centre=sum(b,V())/8
    pivot=V((round(centre.x),round(centre.y),round(min(p.z for p in b),2)))
    me.transform(Matrix.Translation(-pivot))
    for h in hulls: h.data.transform(Matrix.Translation(-pivot))
    for o in bpy.context.selected_objects: o.select_set(False)
    kit.export(obj,hulls)
    obj.location=pivot
    registry[name]=dict(at=[pivot.x,-pivot.y,pivot.z],state=group,tri=sum(len(f.vertices)-2 for f in me.polygons),
                        hulls=len(hulls),slots=[m.name for m in me.materials])
    if group=='Night':
        obj.hide_render=True
        obj.hide_set(True)
    print(name,registry[name]['tri'],flush=True)

class Assembly(kit.Part):
    def __init__(self,name,state=''):
        super().__init__('SM_'+name)
        parts[name]=self
        self.decals=[]
        self.state=state
    def slot(self,mat):
        if mat not in self.slots: self.slots.append(mat)
        return self.slots.index(mat)
    def box(self,p,size,mat='Steel',bevel=0.,angle=0,axis='X',solid=False):
        super().box(p,size,mat,bevel,angle,axis)
        if solid:
            assert not angle
            self.hull(p,size)
    def rod(self,a,b,r,mat='Steel',sides=16,end_radius=None):
        super().rod(a,b,r,mat,sides,end_radius)
    def sweep(self,points,r,mat='Rubber',steps=10,scales=None):
        points=list(map(V,points))
        idx=self.slot(mat)
        prev=[]
        for i,p in enumerate(points):
            tangent=(points[min(len(points)-1,i+1)]-points[max(i-1,0)]).normalized()
            if i==0:
                side=tangent.orthogonal().normalized()
            else:
                side=(side-tangent*side.dot(tangent)).normalized()
            up=tangent.cross(side)
            size=r*(scales[i] if scales else 1.)
            ring=[self.bm.verts.new(p+size*(side*cos(a*2*pi/steps)+up*sin(a*2*pi/steps))) for a in range(steps)]
            def add(vs):
                f=self.bm.faces.new(vs)
                f.material_index=idx
                f.smooth=len(vs)==4
            if not prev: add(ring[::-1])
            else:
                for j in range(steps): add([prev[j-1],prev[j],ring[j],ring[j-1]])
            prev=ring
        add(ring)
    def roundbox(self,p,w,d,h,r,mat):
        # Cast housing with a rounded silhouette and a rolled lip on both broad faces.
        x,y,z=p
        idx=self.slot(mat)
        rings=[]
        for dy,inset in [(-d/2,.38),(-d/2+.1,.12),(-d/2+.36,0),(d/2-.36,0),(d/2,.34)]:
            ring=[]
            for quarter in range(4):
                for j in range(8):
                    a=(quarter+j/7)*pi/2
                    px=x+(1 if quarter in (0,3) else -1)*(w/2-r)+(r-inset)*cos(a)
                    pz=z+(1 if quarter<2 else -1)*(h/2-r)+(r-inset)*sin(a)
                    ring.append(self.bm.verts.new((px,y+dy,pz)))
            rings.append(ring)
        self.bm.faces.new(rings[0]).material_index=idx
        self.bm.faces.new(rings[-1][::-1]).material_index=idx
        for a,b in zip(rings,rings[1:]):
            for j in range(len(a)):
                f=self.bm.faces.new((a[j],a[j-1],b[j-1],b[j]))
                f.material_index=idx
                f.smooth=True
    def label(self,key,p,w,h,right=(1,0,0),up=(0,0,1),circle=False):
        self.decals.append((key,V(p),V(right)*w,V(up)*h,circle))
    def bolt(self,p,r=.6,mat='Steel'):
        x,y,z=p
        self.rod((x,y+.08,z),(x,y-.32,z),r,mat,16,.88*r)
        self.box((x,y-.33,z),(1.48*r,.035,.208*r),'Rubber',0,rng.uniform(-1.5,1.5),'Y')
    def complete(self):
        bm=self.bm
        bm.normal_update()
        for e in bm.edges:
            if len(e.link_faces)==2 and e.calc_face_angle(0)<.74:
                for f in e.link_faces:
                    if len(f.verts)==4: f.smooth=True
        # Separate sharp transitions at caps.
        for e in bm.edges:
            if e.calc_face_angle(0)>.75: e.smooth=False
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges),self.name
        uv=bm.loops.layers.uv.new('Surface')
        for face in bm.faces:
            n=face.normal
            axis=max(range(3),key=lambda i:abs(n[i]))
            i,j=[(1,2),(0,2),(0,1)][axis]
            sign=(-1 if n[axis]<0 else 1)*(-1 if axis==1 else 1)
            mat=self.slots[face.material_index]
            span={'Slab':300,'Oak':112,'Paper':50,'Bakelite':24,'Iron':63,'Steel':85,'Nickel':36}.get(mat,51)
            for loop in face.loops:
                p=loop.vert.co
                u,v=p[i]*sign/span,p[j]/span
                if mat=='Plaster' and abs(n[axis])>.999:
                    u=(p[i]-(800 if i==0 else -300))/600+(0 if i==0 else (.27 if p.x>1000 else .69))
                    v=p.z/320 if axis!=2 else p.y/320
                if mat=='Traffic' and axis==2 and abs(n[axis])>.999: u,v=(p.x-800)/600,(p.y+300)/600
                if mat=='Glass' and axis==1: u,v=((p.x-837.5)%200)/125,(p.z-108)/126
                if mat=='Call' and axis==1: u,v=(p.x-985.5)/29,(p.z-135.5)/33
                if mat=='Oak': u,v=v,u
                loop[uv].uv=(u,v)
        for key,p,right,up,circle in self.decals:
            pts=[(cos(i*2*pi/64)/2,sin(i*2*pi/64)/2) for i in range(64)] if circle else [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
            f=bm.faces.new([bm.verts.new(p+right*x+up*z) for x,z in pts])
            if key=='Scope':
                a,b,w,h=0,0,2048,2048
                f.material_index=self.slot('Scope')
            else:
                a,b,w,h=UV[key]
                f.material_index=self.slot('Print')
            for l,(x,z) in zip(f.loops,pts):
                l[uv].uv=((a+(.5+x)*w)/2048,1-(b+(.5-z)*h)/2048)
        me=bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for slot in self.slots: me.materials.append(M[slot])
        assert not me.validate(),self.name
        obj=bpy.data.objects.new(self.name,me)
        bpy.context.collection.objects.link(obj)
        hulls=[]
        for i,(p,size) in enumerate(self.hulls):
            hull=kit.Part('UCX_'+self.name+'_%02d'%i)
            hull.box(p,size,'Steel')
            proxy=hull.finish()
            proxy.hide_render=True
            proxy.display_type='WIRE'
            proxy.parent=obj
            hulls.append(proxy)
        bpy.context.view_layer.update()
        export(obj,hulls,self.state)

def props():
    # The lamp's clamp straddles the front of the desk. The shade is 18 cm behind that edge.
    for key,(x,y,z,s,deg) in {'Cart':(1278,-237,-.17,.79,0),'Cabinet':(913,-266,18,1,180),
                              'Lamp':(1118,414.7,80,1,0),'Stool':(1186,505,0,1,21)}.items():
        bpy.ops.object.select_all(action='DESELECT')
        path=LAB/'Poly'/key/(ASSETS[key]+'.gltf')
        bpy.ops.import_scene.gltf(filepath=str(path))
        obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
        print('GLTF',key,tuple(obj.dimensions),flush=True)
        obj.name='SM_'+key
        transform=Matrix.Translation((x,y,z)) @ Matrix.Rotation(radians(deg),4,'Z') @ Matrix.Scale(s,4) @ obj.matrix_world
        obj.data.transform(transform)
        obj.matrix_world=Matrix.Identity(4)
        for index,slot in enumerate(obj.material_slots):
            slot.material=M['Bulb' if index==1 and key=='Lamp' else key]
        bpy.context.view_layer.update()
        bounds=[V(p) for p in obj.bound_box]
        extent=obj.dimensions.copy()
        print('Gltf bounds',obj.name,list(extent),tuple(sum(bounds,V())/8),flush=True)
        hulls=[]
        if key!='Lamp':
            hull=kit.Part('UCX_'+obj.name+'_00')
            hull.box(sum(bounds,V())/8,extent,'Steel')
            proxy=hull.finish()
            proxy.hide_render=True
            proxy.display_type='WIRE'
            proxy.parent=obj
            hulls.append(proxy)
        export(obj,hulls)

day=Assembly('Fluorescence','Day')
night=Assembly('Emergency','Night')
glass=Assembly('Windows')
NEG_X=(0,-1,0)
POS_X=(0,1,0)
NEG_Y=(1,0,0)
POS_Y=(-1,0,0)
TOP=(0,1,0)


def shell():
    a=Assembly('Fabric')
    def bulk(p,whd,m='Plaster',b=.27): a.box(p,whd,m,b,solid=True)
    bulk((1100,0,-7),(600,600,14),'Traffic',0)
    bulk((1100,0,326),(600,600,12),'Slab',0)
    def wall(x,y,l,start,end,along):
        h=end-start
        bulk((x,y,(start+end)/2),(l,20,h) if along else (20,l,h))
        if start==0:
            a.box((x,y,6),(l,23,12) if along else (23,l,12),'Iron',.42)
            a.box((x,y,12.3),(l,22,1) if along else (22,l,1),'Steel',.18)
    for seg in PLAN['walls']:
        x,y=seg['center']
        if x<800 or x>1400 or abs(y)>300: continue
        y=-y
        along=seg['axis']=='X'
        kind=seg['kind']
        if kind=='solid': wall(x,y,200,0,320,along)
        else:
            win=kind=='window'
            w=140 if win else 123.2  # Rough opening. The steel liner defines the clear 120.
            start=240 if win else 221.6
            if win: wall(x,y,w,0,100,along)
            wall(x,y,200,start,320,along)
            for sign in (-1,1):
                d=(50+w/4)*sign
                wall(x+(d if along else 0),y+(0 if along else d),100-w/2,0,start,along)
    # Walkable returns. Only visible walls and closed doors terminate the route.
    back=Assembly('Returns')
    def end(p,size,mat='Plaster',solid=False): back.box(p,size,mat,.34 if mat not in ('Traffic','Slab') else 0.,solid=solid)
    for x,y,w,d in [(691,0,218,580),(1140,456,506,312),(1635,0,470,326)]:
        if y: x,w=1095,606
        end((x,y,-6),(w,d,12),'Traffic',True)
        end((x,y,326),(w,d,12),'Slab')
        if y: continue
        for s in [-1,1]:
            end((x,s*d/2,160),(w,20,320),'Plaster',True)
            end((x,s*d/2,6),(w,23,12),'Iron')
        end((x+(w/2 if x>1300 else -w/2),0,160),(20,d,320),'Plaster',True)
    end((1095,619,160),(620,18,320))
    for x in [793,1398]: end((x,457,160),(15,310,320))
    end((1095,608,6),(604,5,12),'Iron')
    # The closed office leaf has its own UCX. The windows stop at the sill.
    for centre in (900,1100): back.hull((centre,300,170),(125,1,126))
    for x in [1470,1720]:
        for s in [-1,1]:
            end((x,143*s,133),(24,25,266),'Slab',True)
            end((x,128*s,79),(26,5,158),'Olive',True)
        end((x,0,293),(24,300,54),'Slab')
    # Guard bands over the floor and rolled channels at the technical return.
    for z in (55,186):
        end((1847,0,z),(3,129,9),'Raceway')
        for y in (-58,-37,37,58): back.rod((1844,y,z),(1847,y,z),1.34,'Nickel',6)
    back.rod((1854,0,110),(1831,0,110),4.3,'Steel')
    back.rod((1835,0,110),(1830,0,110),6.4,'Oxblood')
    for i in range(5):
        back.rod((1832,0,110),(1832,22*cos(i*2*pi/5),110+22*sin(i*2*pi/5)),1.5,'Iron')
    back.sweep([(1832,22*cos(i*2*pi/48),110+22*sin(i*2*pi/48)) for i in range(49)],1.98,'Oxblood',12)
    # Stiffened far door and entrance elevator return.
    for x,side in [(1857,-1),(599,1)]:
        for y in [-72,72]:
            end((x,y,115),(16,11,230),'Iron')
        end((x,0,225),(16,145,11),'Iron')
        back.hull((x,0,115),(16,154,230))
        for y in [-33,33]:
            end((x+side*2,y,109),(6,65,218),'Olive')
            end((x+side*5,y,21),(1,64,38),'Raceway')
            if x<800:
                end((x+side*5,y,174),(1,46,35),'Rubber')
                end((x+side*5.8,y,174),(1,42,31),'Steel')
        end((x+side*6,0,105),(2,4,208),'Steel')
    for y in [-146,146]:
        for z in [220,231,241]:
            back.rod((1402,y,z),(1860,y,z),3,'Steel')
        for x in [1530,1650,1810]: end((x,y,231),(4,10,32),'Iron')
    for x in [850,1020,1190,1350]:
        end((x,0,315),(18,575,10),'Slab')
    # Recessed door linings. Three-step profile keeps the narrowest visible span at 120.
    f=Assembly('Portals')
    for x,y,along in [(800,0,False),(1400,0,False),(1300,300,True),(1100,-300,True)]:
        def frame(u,v,z,w,d,h,m,b=.25,solid=False):
            p=(x+u,y+v,z) if along else (x+v,y+u,z)
            f.box(p,(w,d,h) if along else (d,w,h),m,b,solid=solid)
        for s in [-1,1]:
            frame(s*63.4,0,110,5.2,26,220,'Iron',.55)
            # One continuous collision edge at the stainless inner facing.
            p=(x+s*60.8,y,110) if along else (x,y+s*60.8,110)
            f.hull(p,(1.6,26,220) if along else (26,1.6,220))
            frame(s*67.8,0,110,4,23.8,220,'Olive')
            frame(s*60.4,0,110,.8,21,220,'Steel',.17)
            frame(s*63.8,0,45,7,26.6,86,'Raceway',.19)
            for h in (8,82,116,208):
                for t in (-1,1):
                    frame(s*64.4,t*13.42,h,1.1,.45,1.1,'Nickel',.18)
        frame(0,0,223,140,26,6,'Iron',.51,True)
        frame(0,0,228,140,23,4,'Olive')
        frame(0,0,.28,120,21,.57,'Steel',.13)
        for i in range(-3,4): frame(0,i*2.6,.6,119,.55,.14,'Rubber',.04)
        if y:
            v=3 if y>0 else -1
            if y>0:
                # A secured leaf at the edge of the study, with wired observation panel.
                frame(0,7,110,119,6,218,'Verde',.72,True)
                frame(0,3,30,116,2,49,'Raceway')
                frame(0,3,159,70,3,60,'Iron',.65)
                frame(0,1,159,64,2,54,'Rubber')
                for i in range(-5,6): frame(i*5.9,-.1,159,.17,.25,53,'Steel',0.)
                for i in range(-4,5): frame(0,-.4,159+i*5.9,63,.25,.17,'Steel',0.)
                frame(-45,2,106,7,3,22,'Steel')
                f.rod((1255,303,110),(1255,294,110),1.82,'Nickel')
                f.rod((1255,294,110),(1268,294,110),1.5,'Nickel')
                f.label('Office',(1300,300.85,207),65,16)
            else:
                frame(0,0,110,119,6,218,'Olive',.5,True)
                frame(0,4,27,116,2,50,'Raceway')
                for i in range(9): frame(0,4,158+i*3,65,3,1.7,'Iron')
                frame(44,5,108,7,4,22,'Steel')
                frame(39,9,110,14,4,3,'Nickel')
                f.label('Tag',(1100,-296,202),37,13,POS_Y)
            for z in (23,108,198):
                f.rod((x+58,y+v-4,z-7),(x+58,y+v-4,z+7),1.68,'Steel')

def wicket():
    a=Assembly('Sash')
    for x in (900,1100):
        for s in (-1,1):
            for w,d,dist,m in [(7.8,25,70,'Iron'),(3.6,27.3,72,'Steel'),(3,20,65,'Olive'),(1.8,5,63,'Rubber')]:
                a.box((x+dist*s,300,170),(w,d,2*dist-w) ,m,.23)
                a.box((x,300,170+dist*s),(2*dist+w,d,w),m,.23)
            for h in (106,132,165,201,233): a.bolt((x+s*72,286.25,h),.52)
            for dx in (-52,-20,20,52): a.bolt((x+dx,286.25,170+72*s),.55)
        a.box((x,300,222),(128,9,3.5),'Iron',.35)
        a.box((x,294.8,222),(128,2,1),'Steel',.25)
        glass.box((x,300,171),(125,.69,126),'Glass',.1)
        # Worn counter with folded brass edge, return trim, diagonal shelf brackets.
        a.box((x,280,99.3),(162,42,5.4),'Oak',.76,solid=True)
        a.box((x,259,99.2),(162,.86,3.55),'Brass',.28)
        a.box((x,258.65,100.7),(161,.24,.22),'Nickel',.065)
        for dx in (-77,-49,-20,20,49,77):
            a.bolt((x+dx,258.54,99.25),.37,'Brass')
        for dx in (-57,57):
            a.box((x+dx,287.9,76.6),(4.1,2.5,40),'Iron',.23)
            a.box((x+dx,275.5,95.5),(5,28,2.1),'Steel',.25)
            a.rod((x+dx,287,63),(x+dx,263,95),1.6,'Iron',8)
            for h in (61,89): a.bolt((x+dx,286.38,h))
        # Grommet, grille slots, pass tray.
        dx=x+43
        for y,r,m in [(299.7,11,'Rubber'),(298.5,10.4,'Nickel'),(297.8,9.2,'Iron')]:
            a.rod((dx,y,148),(dx,y-1.05,148),r,m,40)
        for j in range(-3,4):
            a.box((dx,296.7,148+j*2.03),(14-abs(j)**1.75,1,1.05),'Steel',.35)
        a.box((x,299.2,108),(62,7.4,11),'Iron',.8)
        a.box((x,295.1,107),(56,.8,5.7),'Rubber',.29)
        a.box((x,285,102.9),(61,26,1.2),'Steel',.32)
        for s in (-1,1): a.box((x+s*30,285,104.4),(1,26,3.4),'Nickel',.35)
    a.box((1000,287,261),(141,5,35),'Iron',.73)
    a.label('Post',(1000,284.34,261),137,33)
    for x in (933,1067):
        for z in [247,275]: a.bolt((x,284.23,z),.54)
    a.box((1115,274,103.92),(22,13.5,.53),'Oxblood',.2,.14,'Z')
    a.label('ID',(1115,274,104.22),20.9,12.3,(cos(.14),sin(.14),0),(-sin(.14),cos(.14),0))
    a.rod((1126,265,102.56),(1140,271.5,102.56),.52,'Bakelite')
    a.rod((1124,264.1,102.56),(1126,265,102.56),.11,'Brass',12,.52)
    a.rod((1138,270.6,102.56),(1139,271,102.56),.57,'Brass')


def intercom():
    a=Assembly('Intercom')
    a.roundbox((1000,288.6,152),30.3,2.6,34.5,2.9,'Rubber')
    a.roundbox((1000,284.25,152),29.4,6.1,33.5,2.58,'Iron')
    a.roundbox((1000,280.7,152),29,1.25,33,2.48,'Call')
    a.hull((1000,285,152),(29,10,33))
    def disk(x,z,y,r,d,m,s=28,r2=None):
        a.rod((x,y,z),(x,y-d,z),r,m,s,r2)
    for x in [987.6,1012.4]:
        for z in [137.65,166.35]:
            disk(x,z,280.15,1.06,.23,'Rust')
            disk(x,z,279.93,.88,.13,'Nickel')
            a.bolt((x,279.79,z),.686)
    for i in range(-7,8):
        for j in range(-7,8):
            dx=(j+(i%2)*.5)*.782
            dz=i*.695
            if dx*dx+dz*dz<27.1:
                disk(1006.4+dx,160.1+dz,280.13,.261,.095,'Rust',10,.207)
                disk(1006.4+dx,160.1+dz,280.066,.186,.048,'Rubber',10)
    # Polished ferrules, ribbed collar, rotary dial and pilot Fresnel.
    for x,z,r in [(1001.6,146,2.23),(1009.5,146,1.79),(997.25,153.14,1.72)]:
        disk(x,z,280.2,r+.29,.28,'Rubber')
        disk(x,z,279.95,r+.12,.50,'Nickel',40,r)
        disk(x,z,279.45,r-.17,.34,'Iron')
    disk(1001.6,146,279.3,2.1,2.24,'Bakelite',40,1.92)
    disk(1001.6,146,277.08,1.92,.17,'Bakelite',40,1.75)
    for i in range(36):
        t=2*pi*i/36
        disk(1001.6+1.965*cos(t),146+1.965*sin(t),279.09,.112,1.95,'Rubber',8)
    a.box((1001.6,276.84,146),(.84,.52,3.62),'Bakelite',.18,.53,'Y')
    a.box((1002.24,276.55,147.1),(.24,.07,1.14),'Cream',.025,.53,'Y')
    disk(1009.5,146,279.25,1.44,1.24,'Oxblood',36,1.37)
    disk(1009.5,146,278.04,1.37,.19,'Oxblood',36,1.16)
    for i in range(4):
        disk(997.25,153.14,279.27-i*.163,1.23-.235*i,.18,'Pilot' if i%2==0 else 'Brass')
    a.roundbox((1004.92,279.98,138.94),9.1,1.07,2.71,.53,'Iron')
    a.label('Plate',(1004.92,279.4,138.94),8.81,2.51)
    for x in [1000.9,1008.92]: a.bolt((x,279.32,138.94),.27)
    # Bakelite receiver with bell ends, stepped screw-on caps and side forks.
    for z in [142.56,161.57]:
        for y,r,d,r2,m in [(280.05,3.05,1.04,3.4,'Bakelite'),(279.01,3.52,.53,3.52,'Iron'),
                             (278.49,3.48,1.62,3.7,'Bakelite'),(276.87,3.71,.4,3.71,'Rubber'),
                             (276.48,3.72,1.65,3.28,'Bakelite'),(274.84,3.28,.81,2.62,'Bakelite'),
                             (274.04,2.63,.42,1.84,'Bakelite')]:
            disk(991.5,z,y,r,d,m,40,r2)
        for s in (-1,1):
            a.roundbox((991.5+s*3.32,276.9,z-2.18),1.05,6.42,3.05,.52,'Brass')
    pts=[(991.5,274.97-1.96*sin(i*pi/20),142.56+19.01*i/20) for i in range(21)]
    a.sweep(pts,1.74,'Bakelite',28,[1+.34*(cos(i*pi/20)**6) for i in range(21)])
    for i in range(5):
        a.rod((991.5,276.32,139.19-i*.43),(991.5,276.32,138.75-i*.43),1.17-i*.135,'Rubber')
    # Continuous spline wound in a U. Both ends are strain-relieved.
    points=[]
    for i in range(361):
        t=i*pi/360
        a0=2*pi*i/12
        x=995.8-4.3*cos(t)
        z=137-25.8*sin(t)-.45*(t/pi)
        tangent=V((4.3*sin(t),0,-25.8*cos(t))).normalized()
        size=min(i/10,(360-i)/10,1)*1.06
        points.append(V((x,276.32+7.6*(t/pi),z))+size*V((-tangent.z*cos(a0),sin(a0),tangent.x*cos(a0))))
    a.sweep(points,.31,'Bakelite',8)
    a.rod((1000,284,135),(1000,284,138),.95,'Rubber')
    for x in (995.1,1006.4):
        a.rod((x,286.47,168),(x,286.47,245.5),1.07,'Steel')
        for z in (169,171,242.4,244.4): a.rod((x,286.47,z),(x,286.47,z+1.5),1.65,'Iron',10)
        for z in (180,224):
            a.box((x,288.07,z),(8,3.92,2.07),'Steel',.31)
            a.rod((x,286.47,z-.77),(x,286.47,z+.77),1.32,'Nickel')
            for j in (-1,1): a.bolt((x+j*2.94,286,z),.49)

def office():
    a=Assembly('Desk')
    a.box((995,447.5,77),(350,125,6),'Oak',.77,solid=True)
    for x in (855,1134):
        a.box((x,448,37),(63,114,74),'Olive',.67)
        for z in [14,40,61]:
            a.box((x,390,z),(59,3,19),'Verde',.48)
            a.box((x,387,z+2),(26,4,2),'Steel',.4)
    for side in (-1,1):
        a.box((1100+side*14.4,476,81.7),(29.2,45,3.2),'Oxblood',.48)
        a.box((1100+side*14.4,476,83.55),(28.45,44,.84),'Paper',.19)
        a.label('Form0',(1100+side*14.4,476,84.01),28.25,43.85,POS_Y,(0,-1,0))
    for i in range(6):
        a.box((1027+i%3,421,81+i*2.1),(34,46,2),'Paper' if i%2 else 'Oak',.25,(i%3)*.094,'Z')
    a.label('Form1',(1029,421,92.56),33,45,NEG_Y,TOP)
    a.rod((1066,405,80),(1066,405,94),5,'Steel',32)
    for i in range(6):
        a.rod((1066,405,81),(1066+rng.uniform(-6,6),405+rng.uniform(-6,6),rng.uniform(97,103)),.52,'Oxblood' if i%3 else 'Cream')
    a.rod((966,410,80),(966,410,92),5,'Ivory',32)
    a.rod((966,410,92),(966,410,92.12),4.47,'Bakelite',32)
    a.sweep([(970+5*sin(t*pi/18),410,85.7+4*cos(t*pi/18)) for t in range(19)],.81,'Ivory')
    t=Assembly('Terminal')
    t.roundbox((900,463,86),64,59,11,2,'Iron')
    t.roundbox((900,464,119.5),65,56,56,4,'Verde')
    t.roundbox((900,436,119.5),65.6,5,56.5,4,'Ivory')
    t.roundbox((900,433,123.2),55,3.3,41.8,4,'Bakelite')
    t.roundbox((900,431,123.2),51,1.55,38,3.7,'Rubber')
    t.label('Scope',(900,430.09,123.2),47.8,34.9)
    for x in [876,882,888,916,922,928]:
        t.rod((x,434,97),(x,430,97),2,'Iron',24)
        t.rod((x,430,97),(x,429.7,97),1.65,'Bakelite',24)
        t.box((x,429.5,98),(.3,.26,1.23),'Cream')
    t.label('Dial',(902,433.26,97),15,4.1)
    for i in range(18): t.box((932.46,448+i*1.96,127.2),(.25,.75,24),'Rubber')
    for x in (871,929):
        for z in (93,143): t.bolt((x,433.48,z),.52)
    # Curved signal runs over desk back edge.
    for x in (881,889):
        t.sweep([(x,483,103),(x,506,103),(x,518,99),(x,523,80),(x,524,12),(x,541,4),(x,610,4)],1.23,'Rubber')
    # Shallow background scenic flats for the visible occupied strip of the office.
    b=Assembly('Watch')
    for x in (858,1198):
        b.box((x,576,86),(78,61,172),'Iron',.57)
        for j in range(7):
            h=17+23*j
            b.box((x,544,h),(75,3.2,21.8),'Verde',.58)
            b.box((x,542,h+3),(22,2.8,5),'Steel',.43)
            b.box((x,540,h+3),(16,1,3.08),'Paper')
            b.box((x,539,h-4),(24,6,1.8),'Iron',.45)
        for j in range(7):
            xx=x-29+j*9.4
            b.box((xx,569,189),(8.5,31,34),['Olive','Oxblood','Iron','Oak'][j%4],.39)
            b.box((xx,553.3,192),(5,.8,17),'Paper')
            b.rod((xx,553.1,179),(xx,552.4,179),1.54,'Steel')
            b.rod((xx,552.3,179),(xx,552,179),1.08,'Rubber')
    b.box((983,605,158),(129,8,85),'Oak',.93)
    b.box((983,600,158),(123,2,79),'Iron',.5)
    for i in range(7):
        for j in range(3):
            x=933+i*16
            z=191-j*25
            b.rod((x,598,z),(x,594,z),.84,'Brass')
            if (i+j*7)%5==3: continue
            b.rod((x,594,z),(x,593,z),2,'Nickel')
            b.box((x+2,594,z-6),(5,1,9),'Cream',.31,.12,'Y')
            b.rod((x-1,593,z-1),(x-2,593,z-13),.71,'Steel')
            b.box((x-3,593,z-12),(2.88,1,2.8),'Steel',.17)
    for i,x in enumerate((1070,1112,1154)):
        b.box((x,607,189+i*5),(37,3,54),'Oak',.37)
        b.label('Form'+str(i+1),(x,605.32,189+i*5),34,48)
        b.box((x,605,213+i*5),(14,3,4),'Steel',.47)
    for y,r,m in [(610,31,'Iron'),(605,30,'Bakelite'),(603,28.5,'Brass')]:
        b.rod((966,y,232),(966,y-3,232),r,m,64)
    b.label('Clock',(966,599.79,232),54,54,circle=True)
    for angle,length,width in [(1.1,15,1.9),(-1.44,20,1.13),(.24,23,.39)]:
        b.box((966+length/2*sin(angle),599-width*.48,232+length/2*cos(angle)),(width,.48,length),'Bakelite' if width>.4 else 'Oxblood',.09,angle,'Y')
    b.rod((966,599,232),(966,597,232),2,'Brass')

def finish():
    for a in parts.values():
        if len(a.bm.verts): a.complete()
    props()
    info=dict(meshes=registry,maps=texfiles,paint=kit.PARAMETERS,opengl=list(ASSETS))
    (LAB/'Post01.json').write_text(json.dumps(info,indent=2))
    Contact.bake(LAB/'T_PostContact.png',samples=22)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(LAB/'Post01.blend'),compress=True)

if __name__=='__main__':
    shell()
    wicket()
    intercom()
    office()
    from Services import route
    route(Assembly,day,night)
    finish()

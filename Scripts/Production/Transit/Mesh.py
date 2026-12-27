"""Model in the UE frame (+X front, +Y to the right, centimetres).
One mirror at export into Blender's basis. Collision, pivots and sockets use the
same change of basis. Leave all mating planes flat, round the exposed edges.
"""
import bpy
import bmesh
from math import pi,cos,sin,radians
from mathutils import Matrix, Vector as V
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LAB=ROOT/'Saved/Transit01'
BAKE=(ROOT/'ArtSource/Production/Transit' if '--source' in sys.argv else LAB)/'Textures'
sys.path.insert(0,str(HERE.parent/'Kit'))
import Geometry as old
from Palette import palette
old.FBX=LAB/'FBX'
old.FBX.mkdir(exist_ok=True)
materials=old.MATERIALS
fields=json.loads((BAKE/'Surfaces.json').read_text())
marks=json.loads((BAKE/'Faces.json').read_text())
modules={}
info={}
GROUPS={'Frame':'Архитектура','Power':'Коммуникации','Dressing':'Оснащение','Test':'Контроль'}
S=(1,-1,1)
def mirror(p):
    return V((p[0],-p[1],p[2]))


def module(key,title,purpose,pivot,group='Frame',lod=True,step=None,angle=0):
    def register(fn):
        assert key not in modules
        modules[key]=fn
        info[key]=dict(title=title,purpose=purpose,pivot=pivot,group=group,lod=lod,step=step,angle=angle)
        return fn
    return register


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name='01 · Modules'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    for name,spec in palette.items():
        if not spec['source']:
            old.surface(name,spec['tint'],.31,glow=spec['glow']*.21)
            continue
        m=bpy.data.materials.new('MI_'+name)
        materials[name]=m
        m.use_nodes=True
        n=m.node_tree.nodes
        link=m.node_tree.links.new
        bs=n.get('Principled BSDF')
        def node(kind,x,y):
            out=n.new('ShaderNode'+kind)
            out.location=(x,y)
            return out
        def tex(suffix,y):
            tile=node('TexImage',-1470,y)
            tile.image=bpy.data.images.load(str(BAKE/('T_'+spec['source']+'_'+suffix+'.png')),check_existing=True)
            if suffix!='BC': tile.image.colorspace_settings.name='Non-Color'
            return tile.outputs[0]
        def scalar(value,op,f,x,y):
            t=node('Math',x,y)
            t.operation=op
            t.inputs[1].default_value=f
            link(value,t.inputs[0])
            return t.outputs[0]
        rgb=tex('BC',550)
        orm=node('SeparateColor',-1030,154)
        link(tex('ORM',150),orm.inputs[0])
        tint=node('MixRGB',-1005,540)
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=1.
        tint.inputs[2].default_value=(*spec['tint'],1.)
        link(rgb,tint.inputs[1])
        ao=node('MixRGB',-583,555)
        ao.blend_type='MULTIPLY'
        ao.inputs[0].default_value=.69
        link(tint.outputs[0],ao.inputs[1])
        link(orm.outputs[0],ao.inputs[2])
        link(ao.outputs[0],bs.inputs['Base Color'])
        link(scalar(orm.outputs[1],'ADD',spec['roughness'],-674,210),bs.inputs['Roughness'])
        link(scalar(orm.outputs[2],'MULTIPLY',spec['metal'],-470,60),bs.inputs['Metallic'])
        inv=node('SeparateColor',-1107,-305)
        link(tex('N',-280),inv.inputs[0])
        minus=node('Math',-879,-330)
        minus.operation='SUBTRACT'
        minus.inputs[0].default_value=1
        link(inv.outputs[1],minus.inputs[1])
        join=node('CombineColor',-665,-270)
        for i in range(3):
            link(minus.outputs[0] if i==1 else inv.outputs[i],join.inputs[i])
        normal=node('NormalMap',-350,-288)
        normal.uv_map='Surface'
        link(join.outputs[0],normal.inputs['Color'])
        link(normal.outputs[0],bs.inputs['Normal'])
        if name=='Pane':
            mix=node('MixShader',440,280)
            mix.inputs[0].default_value=.116
            link(node('BsdfTransparent',3,453).outputs[0],mix.inputs[1])
            link(bs.outputs[0],mix.inputs[2])
            out=n.get('Material Output')
            out.location=(675,280)
            link(mix.outputs[0],out.inputs[0])
    for f in BAKE.glob('*.png'):
        packed=bpy.data.images.load(str(f),check_existing=True)
        packed.use_fake_user=True
        if not f.name.endswith('_BC.png'): packed.colorspace_settings.name='Non-Color'


class Module:
    def __init__(self,name,low=False):
        self.low=low
        self.name='SM_'+name
        self.slots=[]
        self.bm=bmesh.new()
        self.hulls=[]
        self.signs=[]
        self.sockets={}
        self.bevels=[]
        self.burnish=self.bm.faces.layers.float.new('EdgeWear')

    def slot(self,mat):
        assert mat in materials,mat
        if mat not in self.slots: self.slots.append(mat)
        return self.slots.index(mat)

    def socket(self,name,p,yaw=0):
        assert name not in self.sockets
        self.sockets[name]=[*p,yaw]

    def hull(self,p,size):
        assert min(size)>.1
        self.hulls.append([list(p),list(size)])

    def box(self,p,size,mat='Steel',b=0,angle=0,axis='X',solid=False):
        if solid:
            assert angle==0
            self.hull(p,size)
        assert min(size)>0 and b*2<min(size)+.0001,(self.name,p,size,b)
        # Never spend the far LOD on screws or sub-centimetre bevels.
        if self.low and b<.65: b=0
        t=Matrix.Translation(p) @ Matrix.Rotation(angle,4,axis) @ Matrix.Diagonal((*size,1))
        vs=bmesh.ops.create_cube(self.bm,matrix=t,size=1.)['verts']
        idx=self.slot(mat)
        for vert in vs:
            for face in vert.link_faces: face.material_index=idx
        if b:
            edges={e for v in vs for e in v.link_edges}
            self.bm.edges.index_update()
            self.bm.normal_update()
            result=bmesh.ops.bevel(self.bm,geom=sorted(edges,key=lambda e:e.index),
                offset=b,segments=1 if self.low else 2,affect='EDGES',material=idx,clamp_overlap=True)
            for f in result['faces']: f[self.burnish]=.88
            self.bevels.append(b)

    def tube(self,points,r,mat='Steel',sides=16,radii=None):
        pts=list(map(V,points))
        assert len(pts)>=2 and all((a-b).length>.001 for a,b in zip(pts,pts[1:]))
        idx=self.slot(mat)
        if self.low: sides=max(6,2*(sides//4))
        ring=[]
        for i,p in enumerate(pts):
            t=(pts[min(len(pts)-1,i+1)]-pts[max(i-1,0)]).normalized()
            if i==0: side=t.orthogonal().normalized()
            else: side=(side-t*side.dot(t)).normalized()
            up=t.cross(side)
            rr=r if radii is None else radii[i]
            prev=ring
            ring=[self.bm.verts.new(p+rr*(side*cos(j*2*pi/sides)+up*sin(j*2*pi/sides))) for j in range(sides)]
            if not prev:
                self.bm.faces.new(ring[::-1]).material_index=idx
            else:
                for j in range(sides):
                    f=self.bm.faces.new((prev[j-1],prev[j],ring[j],ring[j-1]))
                    f.smooth=sides>7
                    f.material_index=idx
                    if radii and abs(rr-radii[i-1])>.075: f[self.burnish]=.52
        self.bm.faces.new(ring).material_index=idx

    def rod(self,a,b,r,mat='Steel',sides=16,end=None):
        self.tube((a,b),r,mat,sides,[r,end] if end else None)

    def ring(self,p,r,wire,mat='Red',axis=0,steps=36):
        idx=self.slot(mat)
        if self.low: steps=steps//2
        sides=6 if self.low else 12
        u=V((int(axis==2),int(axis==0),int(axis==1)))
        v=V((int(axis==1),int(axis==2),int(axis==0)))
        w=u.cross(v)
        loops=[]
        for i in range(steps):
            a=i*2*pi/steps
            radial=u*cos(a)+v*sin(a)
            loops.append([self.bm.verts.new(V(p)+radial*(r+wire*cos(t*2*pi/sides))+w*wire*sin(t*2*pi/sides)) for t in range(sides)])
        for i,b in enumerate(loops):
            a=loops[i-1]
            for j in range(sides):
                f=self.bm.faces.new((a[j-1],b[j-1],b[j],a[j]))
                f.material_index=idx
                f.smooth=True

    def screw(self,x,y,z,r=.62,sign=1):
        if self.low: return
        self.rod((x,y,z),(x+.29*sign,y,z),r,'Steel',12,r*.84)
        self.box((x+.307*sign,y,z),(.045,1.4*r,.23*r),'Rubber',0,(z+y)*1.19)
    def nut(self,p,axis=0,r=1.1,length=1.,sign=1,mat='Iron'):
        if self.low: return
        d=V([float(j==axis)*sign for j in range(3)])
        self.rod(p,V(p)+d*.21,r*1.13,'Steel',12)
        self.rod(V(p)+d*.21,V(p)+d*length,r,mat,6)
        self.rod(V(p)+d*length,V(p)+d*(length+.16),r*.57,'Steel',8)

    def face(self,key,p,w,h,right=(0,1,0),up=(0,0,1),disc=False):
        self.signs.append((key,V(p),V(right)*w,V(up)*h,disc))

    def finish(self):
        bm=self.bm
        bm.normal_update()
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges),self.name
        assert bm.calc_volume(signed=True)>0,self.name
        for vert in bm.verts: vert.co.y*=-1
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.normal_update()
        for e in bm.edges:
            if e.calc_face_angle(0)>.73: e.smooth=False
        uv=bm.loops.layers.uv.new('Surface')
        color=bm.loops.layers.color.new('Wear')
        for f in bm.faces:
            n=f.normal
            k=max(range(3),key=lambda i:abs(n[i]))
            i,j=[(1,2),(0,2),(0,1)][k]
            sign=(-1 if n[k]<0 else 1)*(-1 if k==1 else 1)
            mat=self.slots[f.material_index]
            span=fields[palette[mat]['source']]['span'] if palette[mat]['source'] else 80
            for loop in f.loops:
                p=loop.vert.co
                u,v=p[i]*sign/span,p[j]/span
                if mat=='Pane' and k==0: u,v=.5+sign*p.y/133,(p.z-100)/132
                loop[uv].uv=(u,v)
                loop[color]=(f[self.burnish],max(0,n.z),max(0,-n.z),1.)
        # Labels are single-sided applied reliefs. Draw the front winding after reflection.
        for key,p,right,up,disc in self.signs:
            loops=16 if self.low else 48
            coords=[(cos(i*2*pi/loops)*.5,sin(i*2*pi/loops)*.5) for i in range(loops)] if disc else [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
            coords.reverse()
            f=bm.faces.new([bm.verts.new(mirror(p+right*i+up*j)) for i,j in coords])
            f.material_index=self.slot('Index')
            x,y,w,h=marks[key]
            for loop,(i,j) in zip(f.loops,coords):
                loop[uv].uv=((x+w*(.5-i))/2048,1-(y+h*(.5-j))/2048)
                loop[color]=(0.,0.,0.,1.)
        name=self.name+('_LOD1' if self.low else '')
        mesh=bpy.data.meshes.new(name)
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        for slot in self.slots: mesh.materials.append(materials[slot])
        assert not mesh.validate(),name
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)
        mesh.uv_layers.new(name='Lightmap')
        mesh.uv_layers.active_index=1
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=.85,island_margin=.006,correct_aspect=False,scale_to_bounds=True)
        bpy.ops.object.mode_set(mode='OBJECT')
        obj.select_set(False)
        mesh.uv_layers.active_index=0
        mesh.uv_layers[0].active_render=True
        collisions=[]
        if not self.low:
            for i,(center,size) in enumerate(self.hulls):
                part=old.Part(f'UCX_{self.name}_{i:02d}')
                part.box(mirror(center),size,'Steel')
                col=part.finish()
                col.parent=obj
                col.hide_render=True
                col.display_type='WIRE'
                collisions.append(col)
        bpy.context.view_layer.update()
        old.export(obj,collisions)
        bounds=list(zip(*[mirror(vec) for vec in obj.bound_box]))
        record=dict(tri=len(mesh.loop_triangles),vertices=len(mesh.vertices),
                    bounds=[[round(f(c),4) for c in bounds] for f in (min,max)],
                    slots=self.slots,labels=len(self.signs), bevels=len(self.bevels))
        if self.bevels:
            record['radii']=[min(self.bevels),max(self.bevels)]
        return obj,record

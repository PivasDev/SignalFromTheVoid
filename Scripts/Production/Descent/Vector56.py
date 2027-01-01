"""D-17. Blender 5.3 headless, in centimetres. One mesh, four working axes."""
import json
from math import cos, sin, pi
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'Checkpoint'), str(HERE.parent/'Kit')]
import Geometry
import Export56
from VectorArt56 import PIVOTS, COATS, PLATES

OUT = Export56.checked(HERE.parents[2]/'Saved/Descent56/Vector')
SLOTS = ('M_Vector', 'M_VectorInk', 'MI_VectorLive', 'MI_VectorMemo')


def fastener(a, x, y, z, r=.19):
    a.rod((x,y+.055,z),(x,y-.025,z),r,'Pewter',16)
    a.rod((x,y-.025,z),(x,y-.048,z),r*.81,'Steel',14,end_radius=r*.71)
    a.box((x,y-.051,z),(r*1.1,.017,r*.25),'Ink',angle=(x+z)*1.31,axis='Y')


def case():
    a = Geometry.Part('root')
    # Cast rear tray, oil seal, crimped silver rim, painted front.
    a.box((0,1.08,0),(9.63,2.84,17.76),'Edge',.55)
    a.box((0,.57,0),(9.9,1.09,17.92),'Rubber',.32)
    a.box((0,.06,0),(10,.43,18),'Pewter',.19)
    a.box((0,-.70,0),(9.88,1.39,17.94),'Hammertone',.60)
    a.box((0,-1.384,0),(8.98,.16,17.04),'Panel',.067)
    for s in (-1,1):
        a.box((s*4.68,.78,-2.36),(.64,2.55,9.25),'Rubber',.25)
        for k in range(13):
            a.box((s*4.89,.78,-6.29+.65*k),(.22,1.92,.17),'Knurl',.069)
        for z in (-8.07,8.07):
            fastener(a,s*4.13,-1.47,z)
        fastener(a,s*4.15,-1.47,-1.87,.15)
        # Strap ears and charging pads on the underside.
        a.box((s*4.71,.66,6.81),(.56,2,1.1),'Pewter',.20)
        a.box((s*4.77,.67,6.81),(.45,1.27,.53),'Rubber',.16)
        a.box((s*1.56,.36,-8.965),(1.54,1.03,.07),'Brass',.027)
    a.box((0,2.415,-3.96),(7.32,.17,7.36),'Panel',.078)
    for n in range(6):
        a.box((0,2.48,-6.42+.5*n),(5.85,.04,.16),'Rubber')
    # Identification band and two independent display modules.
    a.box((0,-1.493,7.77),(7.62,.105,.94),'Ink',.049)
    a.box((-3.75,-1.556,7.77),(.17,.032,.72),'Safety')
    a.box((-.89,-1.55,7.77),(.044,.018,.69),'Brass')
    a.box((0,-1.501,5.08),(8.73,.19,4.52),'Rubber',.076)
    for s in (-1,1):
        x = s*2.12
        a.box((x,-1.59,5.36),(4.13,.14,3.38),'Pewter',.059)
        a.box((x,-1.655,5.36),(3.99,.10,3.23),'Bakelite',.048)
        a.box((x,-1.621,3.33),(3.94,.09,.59),'Edge',.043)
        for z in (3.85,6.87):
            a.box((x,-1.72,z),(3.82,.044,.058),'Steel' if z<5 else 'Rubber')
    # Analog direction strip and the tapered needle. The pivot stays in the bezel.
    a.box((0,-1.493,1.69),(7.62,.12,2.10),'Pewter',.058)
    a.box((0,-1.571,1.69),(7.39,.12,1.96),'Ink',.055)
    a.box((0,-1.643,1.74),(5.58,.12,1.76),'Scale',.054)
    for i in range(-10,11):
        t = i*.099
        x,z = sin(t)*1.275,cos(t)*1.275+.98
        a.box((x,-1.713,z),(.054 if i%5==0 else .024,.027,.29 if i%5==0 else .13),
              'Lacquer' if i==0 else 'Ink',angle=t,axis='Y')
    a.box((0,-1.709,2.503),(.42,.03,.232),'Ink')
    for s in (-1,1):
        for k in range(4):
            a.box((s*(1.71+k*.24),-1.715,1.52-k*.087),(.12,.026,.29),
                  'Lacquer' if k>=2 else 'Ink',angle=s*.35,axis='Y')
    # Disk, mode switch and record key are seated in separate bezels.
    x,_,z = PIVOTS['Wheel']
    a.rod((x,-1.43,z),(x,-1.533,z),1.984,'Ink',48)
    a.rod((x,-1.53,z),(x,-1.69,z),1.654,'Steel',48,end_radius=1.575)
    for k in range(-16,17):
        angle = k*pi/20
        a.box((x+1.79*sin(angle),-1.553,z+1.79*cos(angle)),(.054,.038,.263 if k%4==0 else .127),
              'Safety' if k==0 else 'Cream',angle=angle,axis='Y')
    x,_,z = PIVOTS['Range']
    a.box((x,-1.528,z),(1.64,.18,3.55),'Pewter',.081)
    a.box((x,-1.637,z),(1.38,.096,3.08),'Ink',.04)
    for dz in (-1.04,0,1.04):
        a.box((x+.86,-1.58,z+dz),(.18,.059,.054),'Safety')
    x,_,z = PIVOTS['Record']
    a.rod((x,-1.42,z),(x,-1.77,z),1.124,'Rubber',36)
    a.rod((x,-1.72,z),(x,-1.83,z),1.04,'Steel',36,end_radius=.95)
    a.rod((x,-1.79,z),(x,-1.90,z),.87,'Ink',36)
    # Slotted speaker and serial plaque, rubber feet at the lower end.
    a.box((1.91,-1.485,-5.88),(4.12,.1,1.95),'Hammertone',.044)
    for i in range(-3,4):
        width=3.24-.094*i*i
        a.box((1.91,-1.562,-5.90+i*.244),(width,.08,.146),'Ink',.036)
    a.box((2.29,-1.51,-7.54),(3.43,.14,.72),'Pewter',.058)
    a.box((2.29,-1.58,-7.54),(3.26,.035,.61),'Bakelite')
    a.box((-.13,-1.506,-5.93),(.075,.067,3.77),'Steel')
    return a


def wheel():
    a = Geometry.Part('Wheel')
    x,_,z=PIVOTS['Wheel']
    a.rod((x,-1.634,z),(x,-2.21,z),1.421,'Bakelite',60)
    for i in range(30):
        angle=i*pi/15
        a.box((x+sin(angle)*1.4177,-1.991,z+cos(angle)*1.4177),(.195,.52,.163),
              'Knurl',.048,angle,'Y')
    a.rod((x,-2.18,z),(x,-2.40,z),1.437,'Bakelite',60,end_radius=1.256)
    a.rod((x,-2.398,z),(x,-2.43,z),.976,'Pewter',48)
    a.rod((x,-2.43,z),(x,-2.48,z),.926,'Panel',48,end_radius=.83)
    a.box((x,-2.43,z+.893),(.171,.14,.87),'Safety',.053)
    fastener(a,x,-2.44,z,.238)
    return a


def needle():
    a = Geometry.Part('Bearing')
    x,y,z=PIVOTS['Bearing']
    a.rod((x,y,z),(x,y,z+1.459),.073,'Lacquer',8,end_radius=.019)
    a.rod((x,y+.084,z),(x,y-.06,z),.204,'Bakelite',20)
    a.rod((x,y-.06,z),(x,y-.125,z),.143,'Brass',20,end_radius=.11)
    return a


def rocker():
    a = Geometry.Part('Range')
    x,y,z=PIVOTS['Range']
    a.box((x,y-.114,z),(1.04,.39,.893),'Bakelite',.141)
    a.box((x,y-.302,z),(.88,.143,.143),'Safety',.047)
    for k in (-1,1):
        a.box((x,y-.281,z+k*.239),(.82,.101,.091),'Knurl',.033)
    return a


def key():
    a = Geometry.Part('Record')
    x,y,z=PIVOTS['Record']
    a.rod((x,y+.11,z),(x,y-.478,z),.753,'Lacquer',36,end_radius=.69)
    a.rod((x,y-.473,z),(x,y-.573,z),.69,'Lacquer',36,end_radius=.599)
    a.rod((x,y-.569,z),(x,y-.588,z),.304,'Cream',20)
    return a


def flatten(a):
    """Project onto a labelled patch in one shared 4 x 4 PBR atlas."""
    for name in a.slots:
        Geometry.MATERIALS[name] = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    obj = a.finish()
    uv = obj.data.uv_layers.new(name='Surface')
    mesh = obj.data
    coords = [(v.co.copy()) for v in mesh.vertices]
    minimum = [min(v[i] for v in coords) for i in range(3)]
    maximum = [max(v[i] for v in coords) for i in range(3)]
    for face in mesh.polygons:
        material = list(COATS).index(a.slots[face.material_index])
        axis = max(range(3),key=lambda i: abs(face.normal[i]))
        p,q = [(1,2),(0,2),(0,1)][axis]
        def norm(v, i):
            return .044+.912*(v[i]-minimum[i])/max(.001,maximum[i]-minimum[i])
        for k in face.loop_indices:
            v = mesh.vertices[mesh.loops[k].vertex_index].co
            u = norm(v,p) if face.normal[axis]*(1 if axis!=1 else -1)>0 else 1-norm(v,p)
            uv.data[k].uv = ((material%4+u)*.25, 1-(material//4+1-norm(v,q))*.25)
        face.material_index = 0
    mesh.materials.clear()
    mesh.materials.append(bpy.data.materials[SLOTS[0]])
    return obj


def faces(obj):
    for mat in SLOTS[1:]:
        obj.data.materials.append(bpy.data.materials[mat])
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv['Surface']

    def face(slot, centre, size, index=None):
        x,y,z = centre
        w,h = size
        corners = [(0,0),(1,0),(1,1),(0,1)]
        poly = bm.faces.new([bm.verts.new((x+(u-.5)*w,y,z+(v-.5)*h)) for u,v in corners])
        poly.material_index=slot
        for loop,(u,v) in zip(poly.loops,corners):
            loop[uv].uv = ((index%4+u)/4, 1-(index//4+1-v)/16) if index is not None else (u,v)

    for i,(_,_,point,size) in enumerate(PLATES):
        face(1,point,size,i)
    for i,x in enumerate((-2.12,2.12)):
        face(2+i,(x,-1.716,5.36),(3.8,3.))
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def skeleton(parts):
    armature = bpy.data.armatures.new('Armature')
    rig = bpy.data.objects.new('Armature',armature)
    bpy.context.collection.objects.link(rig)
    rig.select_set(True)
    ctx = bpy.context
    ctx.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name,position in PIVOTS.items():
        bone = armature.edit_bones.new(name)
        bone.head = position
        bone.tail = Vector(position)+Vector((0,0,1.))
        if name != 'root':
            bone.parent = armature.edit_bones['root']
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    for obj in parts:
        obj.vertex_groups.new(name=obj.name).add(list(range(len(obj.data.vertices))),1.,'REPLACE')
        obj.select_set(True)
    main = parts[0]
    ctx.view_layer.objects.active = main
    bpy.ops.object.join()
    main.name=main.data.name='SK_Vector'
    main.parent=rig
    main.modifiers.new('Armature','ARMATURE').object=rig
    ctx.view_layer.update()
    assert [s.name for s in main.material_slots]==list(SLOTS)
    assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in main.data.vertices)
    main.data.calc_loop_triangles()
    assert all(t.area>1e-8 for t in main.data.loop_triangles)
    return rig,main


def validate(obj):
    size=list(obj.dimensions)
    triangles=len(obj.data.loop_triangles)
    stats=dict(size=size,tri=triangles,pivots=PIVOTS,slots=list(SLOTS))
    print('Receiver:',size,triangles,flush=True)
    assert triangles<=16000 and all(abs(v-d)<.012 for v,d in zip(size,[10.,5.,18.])),stats
    assert not obj.data.validate()
    for slot in (2,3):
        face,=[p for p in obj.data.polygons if p.material_index==slot]
        points=[obj.data.vertices[i].co for i in face.vertices]
        assert face.normal.y<-.999 and abs((points[1]-points[0]).length-3.8)<.001
        assert abs((points[2]-points[1]).length-3.)<.001
    def group(name):
        idx=obj.vertex_groups[name].index
        return [v.co for v in obj.data.vertices if v.groups[0].group==idx]
    centre=Vector(PIVOTS['Wheel'])
    radius=max(((v-centre).x**2+(v-centre).z**2)**.5 for v in group('Wheel'))
    assert abs(radius-1.5)<.001,radius
    stats['dialDiameter']=round(2*radius,4)
    stats['windows']=[[3.8,3.],[3.8,3.]]
    return stats


def build():
    if not bpy.app.background or not __debug__:
        raise RuntimeError('Run headless with assertions enabled')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=.01
    OUT.mkdir(exist_ok=True,parents=True)
    for slot in SLOTS:
        bpy.data.materials.new(slot)
    parts=[flatten(make()) for make in (case,wheel,needle,rocker,key)]
    faces(parts[0])
    rig,obj=skeleton(parts)
    spec=validate(obj)
    rig.select_set(True)
    path=Export56.checked(OUT/'SK_Vector.fbx')
    result=bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,
        axis_forward='-Y',axis_up='Z',use_mesh_modifiers=False,mesh_smooth_type='FACE',
        use_triangles=True,add_leaf_bones=False,apply_unit_scale=True,use_armature_deform_only=True,
        bake_anim=False,path_mode='STRIP')
    assert result=={'FINISHED'}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=.01
    bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
    mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    arm,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert set(arm.data.bones.keys())==set(PIVOTS)
    assert {g.name for g in mesh.vertex_groups}==set(PIVOTS)
    mesh.data.calc_loop_triangles()
    assert len(mesh.data.loop_triangles)==spec['tri'] and len(mesh.material_slots)==4
    for name,p in PIVOTS.items():
        assert (arm.data.bones[name].head_local-Vector(p)).length<.001
    assert all(abs(a-b)<.01 for a,b in zip(mesh.dimensions,spec['size']))
    Export56.checked(OUT/'Vector.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf8')
    print('PASS D-17',spec)


if __name__=='__main__':
    build()

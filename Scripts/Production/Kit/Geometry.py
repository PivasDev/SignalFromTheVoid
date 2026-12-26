"""Closed components in Blender centimetres. UE import reflects local Y."""
from math import pi, sin, cos
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "ArtSource/Production"
OUT = ROOT / "Saved/Production"
FBX = OUT / "FBX"
MATERIALS = {}
PARAMETERS = {}


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    bpy.context.preferences.filepaths.save_version = 0
    FBX.mkdir(exist_ok=True, parents=True)
    for name in ('Sage', 'Limewash', 'Paving', 'Zinc'):
        surface(name, (.5, .5, .5), texture=True)
    surface('Gasket', (.022, .026, .024), .69)
    surface('Enamel', (.087, .112, .096), .32)
    surface('Marker', (.76, .665, .43), .42)
    surface('Oxide', (.26, .058, .027), .36)
    surface('Copper', (.72, .29, .12), .34, .94)
    surface('Bakelite', (.018, .011, .008), .23)
    surface('Tube', (.66, .87, .96), .32, glow=5.)
    surface('Amber', (1., .30, .046), .24, glow=4.)
    surface('Screen', (.065, .39, .19), .3, glow=1.4)
    surface('Glazing', (.52, .65, .61), .16, glass=True)


def surface(name, color, rough=.6, metal=0., texture=False, glow=0., glass=False):
    m = bpy.data.materials.new("MI_" + name)
    MATERIALS[name] = m
    if not texture:
        PARAMETERS[m.name] = dict(color=color, roughness=rough, metallic=metal,
                                  glow=glow, glass=glass)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    bs = nodes.get("Principled BSDF")
    inputs = bs.inputs
    inputs['Base Color'].default_value = (*color, 1)
    inputs['Roughness'].default_value = rough
    inputs['Metallic'].default_value = metal
    if glow:
        inputs['Emission Color'].default_value = (*color, 1)
        inputs['Emission Strength'].default_value = glow
    if glass:
        mix = nodes.new('ShaderNodeMixShader')
        mix.location = (340, 350)
        mix.inputs[0].default_value = .10
        trans = nodes.new('ShaderNodeBsdfTransparent')
        trans.location = (20, 590)
        output = nodes.get('Material Output')
        output.location = (600, 350)
        link(trans.outputs[0], mix.inputs[1])
        link(bs.outputs[0], mix.inputs[2])
        link(mix.outputs[0], output.inputs[0])
    if not texture:
        return

    def node(kind, x, y):
        n = nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        return n

    def read(suffix, y):
        path = ART / 'Textures' / f'T_{name}_{suffix}.png'
        tex = node('TexImage', -1320, y)
        tex.image = bpy.data.images.load(str(path), check_existing=True)
        if suffix != 'BC':
            tex.image.colorspace_settings.name = 'Non-Color'
        return tex.outputs[0]

    orm = node('SeparateColor', -910, 0)
    link(read('ORM', 0), orm.inputs[0])
    link(orm.outputs[1], inputs['Roughness'])
    link(orm.outputs[2], inputs['Metallic'])
    ao = node('MixRGB', -590, 380)
    ao.blend_type = 'MULTIPLY'
    ao.inputs[0].default_value = 1.
    link(read('BC', 380), ao.inputs[1])
    link(orm.outputs[0], ao.inputs[2])
    link(ao.outputs[0], inputs['Base Color'])
    # Unreal consumes DirectX normals as-is. Only Blender needs a Y inversion.
    split = node('SeparateColor', -1000, -330)
    link(read('N', -330), split.inputs[0])
    inv = node('Math', -790, -455)
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.
    link(split.outputs[1], inv.inputs[1])
    rgb = node('CombineColor', -570, -330)
    for idx in range(3):
        link(inv.outputs[0] if idx == 1 else split.outputs[idx], rgb.inputs[idx])
    normal = node('NormalMap', -360, -310)
    normal.uv_map = 'Surface'
    link(rgb.outputs[0], normal.inputs['Color'])
    link(normal.outputs[0], inputs['Normal'])


class Part:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.slots = []
        self.hulls = []

    def primitive(self, op, material, matrix, bevel, **kw):
        result = op(self.bm, matrix=matrix, **kw)
        vertices = result['verts']
        if material not in self.slots:
            self.slots.append(material)
        index = self.slots.index(material)
        for vert in vertices:
            for face in vert.link_faces:
                face.material_index = index
        if bevel:
            edges = {e for v in vertices for e in v.link_edges}
            # Keep loop order stable for FBX and lightmap packing.
            self.bm.edges.index_update()
            self.bm.normal_update()
            bmesh.ops.bevel(self.bm, geom=sorted(edges, key=lambda e: e.index),
                            offset=bevel, segments=2, affect='EDGES', material=index,
                            clamp_overlap=True, loop_slide=True)

    def box(self, center, size, mat='Zinc', bevel=0., angle=0., axis='X'):
        assert min(size) > 0
        transform = Matrix.Translation(center) @ Matrix.Rotation(angle, 4, axis)
        transform @= Matrix.Diagonal((*size, 1))
        self.primitive(bmesh.ops.create_cube, mat, transform, bevel, size=1)

    def rod(self, a, b, radius, mat='Zinc', sides=12, end_radius=None):
        direction = Vector(b) - Vector(a)
        assert direction.length > 0 and radius > 0
        rotation = direction.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        transform = Matrix.Translation((Vector(a) + Vector(b)) * .5) @ rotation
        self.primitive(bmesh.ops.create_cone, mat, transform, 0, cap_ends=True,
                       cap_tris=False, segments=sides, radius1=radius,
                       radius2=end_radius or radius, depth=direction.length)

    def hull(self, center, size):
        self.hulls.append((center, size))

    def screw(self, x, y, z, r=.58):
        self.rod((x, y, z), (x-.32, y, z), r, sides=10)
        self.box((x-.33, y, z), (.04, 1.5*r, .22*r), 'Gasket',
                 angle=(y+z) % pi)

    def finish(self):
        assert all(e.is_manifold and e.is_contiguous for e in self.bm.edges), self.name
        assert self.bm.calc_volume(signed=True) > 0
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.slots:
            mesh.materials.append(MATERIALS[m])
        assert not mesh.validate(), self.name
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    def build(self):
        obj = self.finish()
        mesh = obj.data
        uv = mesh.uv_layers.new(name="Surface")
        for face in mesh.polygons:
            n = face.normal
            axis = max(range(3), key=lambda i: abs(n[i]))
            u, v = ((1, 2), (0, 2), (0, 1))[axis]
            sign = (-1 if n[axis] < 0 else 1) * (-1 if axis == 1 else 1)
            span = 100 if self.slots[face.material_index] == "Zinc" else 200
            for i in face.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = (sign * p[u]/span, p[v]/span)
        mesh.uv_layers.new(name="Lightmap")
        mesh.uv_layers.active_index = 1
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=.98, island_margin=.0035,
                                 correct_aspect=False, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode='OBJECT')
        obj.select_set(False)
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
        collisions = []
        for i, (center, size) in enumerate(self.hulls):
            h = Part(f'UCX_{self.name}_{i:02d}')
            h.box(center, size)
            proxy = h.finish()
            proxy.display_type = 'WIRE'
            proxy.hide_render = True
            proxy.parent = obj
            collisions.append(proxy)
        return obj, collisions


def export(obj, collisions):
    path = FBX / (obj.name + ".fbx")
    for item in [obj, *collisions]:
        item.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=True, object_types={'MESH'},
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=False, use_triangles=True, bake_anim=False,
        add_leaf_bones=False, apply_unit_scale=True, path_mode='STRIP')
    assert result == {'FINISHED'} and path.stat().st_size > 10000
    for item in [obj, *collisions]:
        item.select_set(False)
    for item in collisions:
        item.hide_set(True)

"""Blender geometry, UV projection and FBX export for R-17 parts and cabinets."""
from math import cos, pi, sin, tau
from pathlib import Path


import bpy
from mathutils import Vector as V


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Saved/R17"
EXPORT = OUT / "Export"
EXPORT.mkdir(parents=True, exist_ok=True)
if not bpy.app.background:
    raise RuntimeError('Run R-17 production scripts in a fresh Blender background process.')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = .01
scene.unit_settings.length_unit = 'CENTIMETERS'


# Preview colours only. Import assigns the shared R-17 PBR material instances.
swatches = {
    "Iron": (95, 96, 85), "Leather": (77, 49, 34), "Rubber": (38, 35, 34),
    "Black": (15, 17, 19), "Cloth": (89, 96, 73), "Green": (53, 68, 57),
    "Glass": (25, 48, 49), "Ivory": (209, 195, 150), "Amber": (255, 101, 22),
    "Steel": (143, 146, 144), "Rim": (164, 125, 68), "Paper": (213, 205, 179),
    "Blue": (33, 71, 104), "Card": (163, 130, 87),
    "Yellow": (201, 142, 39), "Red": (121, 36, 27),
}
mats = {}
for name, rgb in swatches.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = [pow(x/255, 2.2) for x in rgb] + [1]
    mat.roughness = dict(Glass=.12, Iron=.29, Leather=.49, Cloth=.9).get(name, .54)
    mat.metallic = .8 if name in {"Iron", "Steel", "Rim"} else 0.
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Metallic"].default_value = mat.metallic
    bsdf.inputs["Roughness"].default_value = mat.roughness
    if name == "Amber":
        bsdf.inputs["Emission Color"].default_value = mat.diffuse_color
        bsdf.inputs["Emission Strength"].default_value = 5
    mats[name] = mat


class Piece:
    """Batch closed surfaces into one mesh with shared material slots per joint."""

    def __init__(self, name, pivot):
        global part
        part = self
        self.pivot = V(pivot)
        self.name = "SM_" + name
        self.verts, self.faces, self.uv, self.indices, self.smooth, self.slots = [], [], [], [], [], []

    def face(self, ids, material, uv, smooth=True):
        if material not in self.slots:
            self.slots.append(material)
        self.faces.append(ids)
        self.indices.append(self.slots.index(material))
        self.smooth.append(smooth)
        self.uv.extend([(u*.01, v*.01) for u, v in uv])

    def shell(self, rows, material, smooth=True):
        """Rows run base to tip with CCW winding facing the tip."""
        base = len(self.verts)
        n = len(rows[0])
        self.verts.extend(v-self.pivot for row in rows for v in row)
        u = [0]
        for i in range(n):
            u.append(u[-1] + sum((row[i]-row[(i+1)%n]).length for row in rows)/len(rows))
        v = 0
        for k in range(len(rows)-1):
            w = v + sum((b-a).length for a, b in zip(rows[k], rows[k+1]))/n
            for i in range(n):
                a, b = base+k*n+i, base+k*n+(i+1)%n
                self.face((a, b, b+n, a+n), material,
                          [(u[i], v), (u[i+1], v), (u[i+1], w), (u[i], w)], smooth)
            v = w
        for k in (0, len(rows)-1):
            row = rows[k]
            center = sum(row, V())/n
            axis = (row[0]-center).normalized()
            normal = axis.cross(row[n//4]-center).normalized()
            side = normal.cross(axis)
            order = list(range(n)) if k else list(reversed(range(n)))
            coords = [((row[i]-center).dot(axis), (row[i]-center).dot(side)) for i in order]
            self.face([base+k*n+i for i in order], material, coords, False)

    def finish(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        for slot in self.slots:
            mesh.materials.append(mats[slot])
        for poly, slot, smooth in zip(mesh.polygons, self.indices, self.smooth):
            poly.material_index, poly.use_smooth = slot, smooth
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set('uv', [x for uv in self.uv for x in uv])
        assert not mesh.validate(), self.name
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        obj.location = self.pivot
        mesh.calc_loop_triangles()
        print(self.name, "triangles", len(mesh.loop_triangles), self.slots)
        return obj


def angles(n):
    return [tau*i/n for i in range(n)]


def wrap(points, radii, mat, n=10, depth=1., hint=(1, 0, 0)):
    """Parallel-transport frame for hoses, stitches, curved straps and fingers."""
    points = [V(p) for p in points]
    if isinstance(radii, (float, int)):
        radii = [radii]*len(points)
    assert len(points) == len(radii)
    axis = V(hint)
    rows = []
    for i, (p, r) in enumerate(zip(points, radii)):
        t = (points[min(len(points)-1, i+1)] - points[max(i-1, 0)]).normalized()
        if abs(t.dot(axis)) > .98:
            axis = t.orthogonal().normalized()
        b = t.cross(axis).normalized()
        axis = b.cross(t).normalized()
        rows.append([p + r*(axis*cos(a)+depth*b*sin(a)) for a in angles(n)])
    part.shell(rows, mat)


def barrel(c, axis, profile, mat, n=16):
    t = V(axis).normalized()
    wrap([V(c)+t*h for h, r in profile], [r for h, r in profile], mat, n)


def egg(c, size, mat, n=12, stacks=7):
    x, y, z = size
    rows = []
    for i in range(stacks):
        a = (.025+.95*i/(stacks-1)-.5)*pi
        rows.append([V(c) + V((x*cos(a)*cos(t), y*cos(a)*sin(t), z*sin(a))) for t in angles(n)])
    part.shell(rows, mat)


def block(c, size, mat, edge=.22, yaw=0, tilt=0):
    """Chamfered case, with optional yaw and tilt about the horizontal Y axis."""
    x, y, z = (d/2 for d in size)
    e = min(edge, min(x, y, z)*.65)
    def p(a, b, h):
        u = a*cos(tilt)+h*sin(tilt)
        return V(c)+V((u*cos(yaw)-b*sin(yaw), u*sin(yaw)+b*cos(yaw), h*cos(tilt)-a*sin(tilt)))
    rows = []
    for h, f in [(-z, .23), (-z+e, 1.), (z-e, 1.), (z, .23)]:
        a, b = x-e, y-e
        rows.append([p(i, j, h) for i, j in [(a+f*e, b), (a, b+f*e), (-a, b+f*e), (-a-f*e, b),
                                              (-a-f*e, -b), (-a, -b-f*e), (a, -b-f*e), (a+f*e, -b)]])
    part.shell(rows, mat, False)


def signpow(x, e):
    return abs(x)**e if x >= 0 else -abs(x)**e


def garment(profile, mat, n=20, folds=0., phase=0., shape=1.):
    """Sections from the hem upwards, each specified as (z, x, y, depth, width).

    Compress the planes of the folds on alternating sides to make oblique fabric
    creases around elbows, waist and knees. The end sections are held in place.
    """
    rows = []
    for k, (z, x, y, rx, ry) in enumerate(profile):
        row = []
        for a in angles(n):
            w = folds*min(1, k/2, (len(profile)-1-k)/2)
            b = a+phase
            dr = w*(.39*sin(4*b+z*.11)+.23*cos(7*b-.09*z)+.47*sin(2*b-.22*z))
            dr -= w*(.5+.5*cos(z*.29+b))*(.5+.5*cos(z*.87+1.4*cos(2*b)))**4*1.95
            dz = w*(1.8*cos(b+z*.054)+.8*sin(3*b+z*.112)+.55*cos(5*b+z*.083))
            row.append(V((x+(rx+dr)*signpow(cos(a), shape), y+(ry+dr)*signpow(sin(a), shape), z+dz)))
        rows.append(row)
    part.shell(rows, mat)


def export(parts, label):
    for obj in parts:
        pivot = obj.location.copy()
        obj.location = (0, 0, 0)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.context.view_layer.update()
        path = EXPORT / (obj.name + ".fbx")
        status = bpy.ops.export_scene.fbx(
            filepath=str(path), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z',
            add_leaf_bones=False, bake_anim=False, apply_unit_scale=True, mesh_smooth_type='FACE',
            use_triangles=True, use_mesh_modifiers=False)
        assert status == {'FINISHED'} and path.stat().st_size > 10000, path
        obj.location = pivot
        obj.select_set(False)

    print(label, "totals", sum(len(x.data.loop_triangles) for x in parts), "triangles,",
          sum(len(x.material_slots) for x in parts), "material slots")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / (label+".blend")))

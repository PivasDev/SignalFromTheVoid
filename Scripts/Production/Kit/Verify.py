"""Read back both packed scenes. Run with Blender's --python-exit-code 1."""
from pathlib import Path
from math import isclose, isfinite
import sys
import json
import hashlib
import bmesh
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from Geometry import OUT, ART


def require(ok, *details):
    if not ok:
        raise ValueError(details)


def overlap(a, b):
    # A shared edge/point is OK. The separating axes of convex triangles
    # are the normals of their six edges. Work in UV space before bake.
    for tri in (a, b):
        for i, (x, y) in enumerate(tri):
            dx, dy = tri[i-1][0]-x, tri[i-1][1]-y
            pa = [u*dy-v*dx for u, v in a]
            pb = [u*dy-v*dx for u, v in b]
            if min(max(pa), max(pb))-max(min(pa), min(pb)) <= 1e-11:
                return False
    return True


def charts(mesh):
    require([l.name for l in mesh.uv_layers] == ['Surface', 'Lightmap'], mesh.name)
    for channel in mesh.uv_layers:
        triangles = []
        for t in mesh.loop_triangles:
            require(t.area > 0., mesh.name, t.index, t.area)
            a, b, c = pts = [tuple(channel.data[i].uv) for i in t.loops]
            area = abs((b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]))
            require(isfinite(area) and area > 1e-14, mesh.name, channel.name, t.index, area)
            if channel.name == 'Lightmap':
                u, v = zip(*pts)
                require(min(*u, *v) >= -1.e-6 and max(*u, *v) <= 1.000001, mesh.name, pts)
                triangles.append((min(u), max(u), min(v), max(v), t.index, pts))
        pending = []
        for left, right, low, high, i, pts in sorted(triangles):
            pending = [item for item in pending if item[0] > left]
            for _, y0, y1, j, other in pending:
                if y0 < high and low < y1:
                    require(not overlap(pts, other), mesh.name, 'UV overlap', i, j)
            pending.append((right, low, high, i, pts))


def open_source(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    require(isclose(bpy.context.scene.unit_settings.scale_length, .01, abs_tol=1.e-7), path)
    images = [i for i in bpy.data.images if i.name.startswith('T_')]
    require(len(images) == 12, path, len(images))
    for i in images:
        digest = hashlib.sha256((ART / 'Textures' / i.name).read_bytes()).digest()
        require(i.packed_file and hashlib.sha256(i.packed_file.data).digest() == digest, i.name)
    print("Embedded texture match", path.name, len(images))


def kit(folder):
    open_source(folder / 'TransferKit.blend')
    manifest = json.loads((OUT / 'Kit.json').read_text())
    names = {o.name for o in bpy.context.scene.objects if o.name.startswith('SM_')}
    require(names == set(manifest), names.symmetric_difference(manifest))
    for name, spec in manifest.items():
        obj = bpy.data.objects[name]
        mesh = obj.data
        require(all(abs(a-b) < .001 for a, b in zip(obj.dimensions, spec['size'])), name)
        require(len(mesh.loop_triangles) == spec['triangles'], name)
        require([m.name for m in mesh.materials] == spec['materials'], name)
        require(len(obj.children) == spec['hulls'] > 0, name)
        for child in obj.children:
            require(child.name.startswith("UCX_" + name + "_") and len(child.data.vertices) == 8,
                    child.name)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        require(all(e.is_manifold and e.is_contiguous for e in bm.edges), name)
        bm.free()
        charts(mesh)
    print("Mesh dimensions, UV0, UV1, manifold, hulls and materials OK", len(manifest))


def study(folder):
    open_source(folder / 'DescentStudy.blend')
    scene = bpy.context.scene
    require(len(scene.timeline_markers) == scene.frame_end >= 11, scene.frame_end)
    for marker in scene.timeline_markers:
        scene.frame_set(marker.frame)
        require(scene.camera == marker.camera, marker.name)
        require(abs(scene.camera.location.z-165) < .01, marker.name)
        intact = bpy.data.objects['SealIntact']
        torn = bpy.data.objects['SealTorn']
        require(intact.hide_render != torn.hide_render, marker.name)
        require(intact.hide_viewport == intact.hide_render == (marker.frame >= 8), marker.name)
        on = {o.data.name.split('.')[0] for o in scene.objects if o.type == 'LIGHT' and o.data.energy > 0}
        require(on == {dict(Reserve='reserve', Torch='torch').get(marker.name, 'work')},
                marker.name, on)
    print("Camera bindings, height, lights and seal variants OK", scene.frame_end)


if __name__ == '__main__':
    folder = ART / 'Blender' if '--masters' in sys.argv else OUT
    kit(folder)
    if '--kit-only' not in sys.argv:
        study(folder)

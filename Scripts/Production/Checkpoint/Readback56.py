"""Read each R03 FBX into an empty centimetre scene. No UE compatibility claim."""
from itertools import product
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from Export56 import METER, NAMES, OUT, checked, open_master, arguments, packed_images


def box(proxy, at):
    """UE world cm. Reject anything other than the eight axis-aligned corners."""
    assert len(proxy.data.vertices) == 8 and len(proxy.data.polygons) == 12, proxy.name
    # load_mesh checks the identity transform, including its effect on every vertex.
    # Use exact local coordinates to avoid expanding the box by FBX rotation noise.
    points = {(at[0] + x, at[1] - y, at[2] + z)
              for x, y, z in (v.co for v in proxy.data.vertices)}
    low = list(map(min, zip(*points)))
    high = list(map(max, zip(*points)))
    assert len(points) == 8 and points == set(product(*zip(low, high))), proxy.name
    center = sum((v.co for v in proxy.data.vertices), Vector()) / 8
    assert all((f.center - center).dot(f.normal) > 0 for f in proxy.data.polygons), proxy.name
    return dict(name=proxy.name, min=low, max=high)


def manifest(out=OUT):
    return json.loads(checked(out / 'Source.json').read_text(encoding='utf8'))


def load_mesh(name, out=OUT):
    """Return local Blender object and UE world boxes. Invalidates prior Blender objects."""
    if not bpy.app.background or name not in (*NAMES, METER):
        raise ValueError(name)
    data = manifest(out)
    record = data['meter'] if name == METER else data['meshes'][name]
    path = checked(out / 'FBX' / (name + '.fbx'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    units = bpy.context.scene.unit_settings
    units.system = 'METRIC'
    units.scale_length = .01
    units.length_unit = 'CENTIMETERS'
    result = bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    assert result == {'FINISHED'}, path
    obj = bpy.data.objects[name]
    proxies = sorted(obj.children, key=lambda h: h.name)
    assert [h.name for h in proxies] == [f'UCX_{name}_{i:02}' for i in range(record['hulls'])]
    assert len(bpy.data.objects) == 1 + len(proxies)
    for item in [obj, *proxies]:
        # Blender 5.3.1 reads sin(pi) as +/-8.742278e-8 after FBX axis conversion.
        # Worst observed displacement for this set is 6.103515625e-5 cm per axis.
        world = item.matrix_world
        delta = world - Matrix.Identity(4)
        assert all(abs(v) < 1e-7 for row in delta for v in row), item.name
        assert all(abs(d) < 1e-4 for v in item.data.vertices
                   for d in (world @ v.co) - v.co), item.name
        assert all(len(f.vertices) == 3 for f in item.data.polygons), item.name
    assert len(obj.data.polygons) == record['tri'], name
    assert [s.name for s in obj.material_slots] == record['slots'], name
    if name == METER:
        assert tuple(obj.dimensions) == (100, 100, 100)
    else:
        assert obj.data.uv_layers.keys() == ['Surface', 'Contact'], name
    return obj, [box(h, record['at']) for h in proxies]


def snapshot(obj, master=False):
    """Preserve loop order, winding and duplicate corners, including seams."""
    result = {'dimensions': tuple(obj.dimensions)}
    for item in [obj, *obj.children]:
        mesh = item.data
        if master:
            # Mirror Blender's FBX triangulation on a copy before comparing normals.
            mesh = mesh.copy()
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
        result[item.name, 'vertices'] = [tuple(v.co) for v in mesh.vertices]
        result[item.name, 'faces'] = [(f.material_index, *f.vertices) for f in mesh.polygons]
        if item == obj:
            assert all(f.area > 0 for f in mesh.polygons), item.name
            assert all(abs(n.vector.length - 1) < 1e-6 for n in mesh.corner_normals), item.name
            result['normals'] = [tuple(n.vector) for n in mesh.corner_normals]
            for layer in mesh.uv_layers:
                result[layer.name] = [tuple(loop.uv) for loop in layer.data]
        if master:
            bpy.data.meshes.remove(mesh)
    return result


def main():
    out, seal_windows, seal_doors = arguments()
    expected = open_master(seal_windows, seal_doors)
    assert manifest(out) == expected, 'Source.json differs from master'
    for path, content in packed_images(expected, out):
        assert path.read_bytes() == content, path
        image = bpy.data.images.load(str(path), check_existing=False)
        assert image.file_format == 'PNG' and min(image.size) > 0 and image.has_data, path
        bpy.data.images.remove(image)
    reference = {name: snapshot(bpy.data.objects[name], master=True) for name in NAMES}
    count = blank = tris = 0
    for name in (*NAMES, METER):
        obj, hulls = load_mesh(name, out)
        if name != METER:
            actual = snapshot(obj)
            surface, contact = obj.data.uv_layers
            for face in obj.data.polygons:
                tris += 1
                a, b, c = [surface.data[i].uv for i in face.loop_indices]
                assert abs((b-a).cross(c-a)) > 0, (name, face.index, 'zero-area UV0')
                if all(tuple(contact.data[i].uv) == (2027/2048, 37/2048) for i in face.loop_indices):
                    blank += 1
            assert actual.keys() == reference[name].keys(), name
            for key, original in reference[name].items():
                assert actual[key] == original, (name, key)
        count += len(hulls)
        print(name, 'cm', [round(x, 4) for x in obj.dimensions], len(obj.data.polygons),
              'tris', len(hulls), 'UCX', obj.data.uv_layers.keys())
    assert count == 65 and (tris, blank) == (29228, 29150), (count, tris, blank)
    print('UV0 valid on', tris, 'triangles. UV1 Contact unused on', blank, 'triangles.')
    print('Verified pivots, winding, normals, materials, UVs, 65 boxes and packed PNGs in', out)


if __name__ == '__main__':
    main()

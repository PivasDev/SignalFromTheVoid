"""R03 source subset. Run headless, with --factory-startup --disable-autoexec."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / 'ArtSource/Production/Checkpoint'
BASE = ROOT / 'Saved/Post56'
OUT = BASE / 'Source'
NAMES = ('SM_Fabric', 'SM_Returns', 'SM_Portals', 'SM_Sash', 'SM_Windows')
METER = 'SM_Meter'


def checked(path):
    """Reject junctions and symlinks, including dangling links in parent paths."""
    current = ROOT
    for part in path.relative_to(ROOT).parts:
        current /= part
        if part == '..' or current.is_symlink() or current.is_junction():
            raise ValueError(f'Unsafe path: {current}')
    if path.resolve() != path:
        raise ValueError(f'Redirected path: {path}')
    return path


def arguments():
    """Blender ... --python <script> -- --output Repeat01"""
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output', default=OUT.name, help='Folder name inside Saved/Post56')
    parser.add_argument('--seal-windows', action='store_true',
                        help='Extend both window UCX to the edges of the steel frames in memory')
    parser.add_argument('--seal-doors', action='store_true',
                        help='Also cover edge gaps in the two closed, stationary side doors')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}', args.output):
        raise ValueError('Expected a simple folder name inside Saved/Post56')
    if args.seal_doors and not args.seal_windows:
        parser.error('--seal-doors requires --seal-windows')
    return checked(BASE / args.output), args.seal_windows, args.seal_doors


def cover_frame(name, center, half_size, add_x, add_z):
    """Expand just the X/Z boundary of a local UCX in memory, preserving pivot and depth."""
    hull = bpy.data.objects[name]
    mesh = hull.data
    assert hull.parent.name == name[4:-3] and mesh.users == 1 and len(mesh.vertices) == 8
    for v in mesh.vertices:
        point = hull.matrix_world @ v.co
        assert all(abs(p - c) == r for p, c, r in zip(point, center, half_size)), name
        v.co.x += add_x if point.x > center[0] else -add_x
        v.co.z += add_z if point.z > center[2] else -add_z
    mesh.update()


def open_master(seal_windows=False, seal_doors=False):
    if not bpy.app.background:
        raise RuntimeError('Use a separate background Blender process')
    blend = checked(ART / 'Post01.blend')
    # LFS oid for the corrected master. Reject pointers and unrelated local scenes.
    with blend.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != '23ca4064725623c7de1b3d4fa2f985ecfaadf222aeecb3adaff2c676d21af748':
        raise ValueError(f'Unexpected Post01.blend SHA256: {digest}')
    master = json.loads(checked(ART / 'Post01.json').read_text(encoding='utf8'))
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
    assert abs(bpy.context.scene.unit_settings.scale_length - .01) < 1e-7
    meshes = {}
    for name in NAMES:
        obj = bpy.data.objects[name]
        record = master['meshes'][name]
        meshes[name] = {k: record[k] for k in ('at', 'tri', 'hulls', 'slots')}
        x, y, z = record['at']
        assert obj.parent is None and obj.matrix_world == Matrix.Translation((x, -y, z)), name
        assert obj.data.uv_layers.keys() == ['Surface', 'Contact'], name
        assert [s.name for s in obj.material_slots] == record['slots'], name
        assert sum(len(f.vertices)-2 for f in obj.data.polygons) == record['tri'], name
        assert sorted(h.name for h in obj.children) == [
            f'UCX_{name}_{i:02}' for i in range(record['hulls'])], name
        assert all(h.matrix_local == Matrix.Identity(4) for h in obj.children), name
    assert sum(r['hulls'] for r in meshes.values()) == 65
    maps = {}
    for slot in sorted({s for r in meshes.values() for s in r['slots']}):
        assert re.fullmatch(r'MI_[a-zA-Z0-9]+', slot)
        key = slot[3:]
        assert key not in master['opengl']
        nodes = bpy.data.materials[slot].node_tree.nodes
        images = {n.image.name for n in nodes if n.type == 'TEX_IMAGE'}
        maps[key] = {}
        for channel in ('BC', 'N', 'ORM'):
            filename = f'T_{key}_{channel}.png'
            assert master['maps'][key][channel] == 'Maps/' + filename and filename in images
            maps[key][channel] = 'Textures/' + filename
    meter = dict(name=METER, at=[0, 0, 0], tri=12, hulls=0, slots=[])
    data = dict(meshes=meshes, maps=maps, contact='Textures/T_PostContact.png', meter=meter,
                blendSHA256=digest)
    if seal_windows:
        # Blender Y is opposite UE Y. The glass is inset inside the 140 cm steel frames.
        for i, x in ((9, 900), (10, 1100)):
            cover_frame(f'UCX_SM_Returns_{i:02}', (x, 300, 170), (62.5, .5, 63), 7.5, 7)
        data['windowCollision'] = 'frame'
    if seal_doors:
        # Only the closed side props. The walk-through jambs at X=800 and 1400 stay clear.
        for i, x, y in ((9, 1300, 307), (13, 1100, -300)):
            cover_frame(f'UCX_SM_Portals_{i:02}', (x, y, 110), (59.5, 3, 109), .5, 1)
        data['sideDoorCollision'] = 'frame'
    return data


def packed_images(data, out=OUT):
    paths = [v for maps in data['maps'].values() for v in maps.values()]
    for rel in paths + [data['contact']]:
        key = 'T_PostContact' if rel == data['contact'] else Path(rel).name
        packed = bpy.data.images[key].packed_file
        assert packed and packed.size > 0, key
        content = packed.data
        assert content.startswith(b'\x89PNG\r\n\x1a\n'), key
        yield checked(out / rel), content


def export(obj, out):
    bpy.ops.object.select_all(action='DESELECT')
    obj.location = (0, 0, 0)  # Children already share the assembly's local basis.
    for item in [obj, *obj.children]:
        item.hide_set(False)
        item.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    path = checked(out / 'FBX' / (obj.name + '.fbx'))
    if path.exists():
        raise FileExistsError(path)
    result = bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=True, object_types={'MESH'},
        axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
        use_mesh_modifiers=False, use_triangles=True, bake_anim=False,
        add_leaf_bones=False, apply_unit_scale=True, path_mode='STRIP')
    assert result == {'FINISHED'} and path.stat().st_size > 0, path


def main():
    out, seal_windows, seal_doors = arguments()
    if out.exists():
        raise FileExistsError(f'{out} already exists. Choose another name with -- --output NAME')
    data = open_master(seal_windows, seal_doors)
    checked(out).mkdir(parents=True, exist_ok=False)
    for subdir in ('Textures', 'FBX'):
        checked(out / subdir).mkdir()
    for path, content in packed_images(data, out):
        with path.open('xb') as stream:
            stream.write(content)
    for name in NAMES:
        export(bpy.data.objects[name], out)
    bpy.ops.mesh.primitive_cube_add(size=100, location=(0, 0, 0))
    cube = bpy.context.object
    cube.name = cube.data.name = METER
    assert cube.name == METER
    export(cube, out)
    with checked(out / 'Source.json').open('x', encoding='utf8') as stream:
        json.dump(data, stream, indent=2)
    print('Exported', len(NAMES), 'assemblies + meter,', 3*len(data['maps'])+1, 'PNGs to', out)


if __name__ == '__main__':
    main()

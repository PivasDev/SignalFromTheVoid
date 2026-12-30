"""Blender 5.3.1, background. Prepare FBX/PNG inputs for the team 5.6.1 importer."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import bpy
import bmesh

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'Checkpoint'), str(HERE.parent/'Kit')]
import Export56
import Counter56

ROOT = HERE.parents[2]
ART = ROOT / 'ArtSource/Production'
SOURCE = ART / 'Descent'
OUT = ROOT / 'Saved/Descent56/Source'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def trim(obj, reject, shift=None):
    """Remove whole disconnected objects only. Never clip a shared edge."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    seen, drop = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        queue = [v]
        seen.add(v)
        part = []
        while queue:
            p = queue.pop()
            part.append(p)
            for e in p.link_edges:
                other = e.other_vert(p)
                if other not in seen:
                    queue.append(other)
                    seen.add(other)
        points = [obj.matrix_world @ w.co for w in part]
        center = [sum(p[i] for p in points) / len(points) for i in range(3)]
        if reject(*center):
            drop += part
        elif shift:
            dx = shift(*center)
            for w in part:
                w.co.x += dx
    assert drop or shift, obj.name
    bmesh.ops.delete(bm, geom=drop, context='VERTS')
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    used = {p.material_index for p in obj.data.polygons}
    for i in reversed(range(len(obj.data.materials))):
        if i not in used:
            obj.data.materials.pop(index=i)


def connect():
    # R03 was a sealed test. Remove only the Post 04 leaf and its UCX.
    # The frame, sill, both window ledges and sealed LK leaf remain.
    obj = bpy.data.objects['SM_Portals']
    trim(obj, lambda x, y, z: 1240 < x < 1360 and y > 282 and .8 < z < 220)
    hulls = sorted(obj.children, key=lambda a: a.name)
    assert len(hulls) == 14
    assert min((hulls[9].matrix_world @ p.co).x for p in hulls[9].data.vertices) == 1240
    bpy.data.objects.remove(hulls.pop(9), do_unlink=True)
    for i, hull in enumerate(hulls):
        hull.name = hull.data.name = 'UCX_SM_Portals_%02d' % i

    # The utility room reaches Y=-900. Fold the two AC leads down behind
    # the desk and slide the file stacks out to either side of the clock.
    monitor = bpy.data.objects['SM_Terminal']
    for p in monitor.data.vertices:
        if p.co.y > -20:
            p.co.y = -20 + (p.co.y+20)*.17
    shelf = bpy.data.objects['SM_Watch']
    trim(shelf, lambda *p: False,
         lambda x,y,z: -155 if x < 904 else 123 if x > 1154 and y < 607 and z < 207 else 0)
    # R03's right-hand pass tray carried an ID. Replace this insert and loose
    # pen with an empty drawer. Leave the left tray, ledges and jambs untouched.
    trim(bpy.data.objects['SM_Sash'],
         lambda x,y,z: 1068 < x < 1148 and 258 < y < 291 and 102.2 < z < 105.5)
    for name in ('SM_Fixtures', 'SM_Emergency', 'SM_Fluorescence'):
        trim(bpy.data.objects[name], lambda x,y,z: x > 1412)
    # A degenerate folded cable end in the original fixture has coincident
    # vertices. Limit welding to the affected zero-area faces.
    me = bpy.data.objects['SM_Fixtures'].data
    me.calc_loop_triangles()
    ids = {v for t in me.loop_triangles if t.area == 0 for v in t.vertices}
    if ids:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.remove_doubles(bm, verts=[bm.verts[i] for i in sorted(ids)], dist=.00001)
        bm.to_mesh(me)
        bm.free()
        me.update()
    bpy.data.objects['SM_Lamp'].location.x = 1110
    bpy.context.view_layer.update()


def extract():
    inputs = json.loads((SOURCE/'Inputs.json').read_text())
    for name, sha in inputs['files'].items():
        assert digest(SOURCE/name) == sha, name
    assert digest(ART/'Arrival/Arrival01.blend') == inputs['arrivalSHA256']
    sealed = Export56.open_master(seal_windows=True, seal_doors=True)
    assert sealed['blendSHA256'] == inputs['blendSHA256']
    post = json.loads((Export56.ART/'Post01.json').read_text(encoding='utf8'))
    out = dict(meshes=inputs['meshes'], paint=post['paint'], opengl=post['opengl'],
               contact='Textures/T_PostContact.png', detail='Textures/T_Patina.png', maps={}, sizes={})
    out['meshes'] = {'SM_Dock': out['meshes']['SM_Dock']}
    for folder in ('Textures','FBX'):
        (OUT/folder).mkdir(parents=True, exist_ok=True)
    # Reference imports are addressed relative to the project, even in a fresh checkout.
    for rel in inputs['files']:
        shutil.copyfile(SOURCE/rel, OUT/rel)
    for key in list(post['maps']) + ['Vector', 'Tread', 'Legend']:
        out['maps'][key] = {}
        for role in ('BC', 'N', 'ORM'):
            ext = '.jpg' if key in post['opengl'] else '.png'
            rel = f'Textures/T_{key}_{role}{ext}'
            path = OUT/rel
            out['maps'][key][role] = rel
            if key in ('Legend','Tread'):
                shutil.copyfile(ART/'Arrival'/rel, path)
            elif key not in ('Vector','Scope'):
                tex = bpy.data.images[Path(post['maps'][key][role]).name]
                path.write_bytes(tex.packed_file.data)
                out['sizes'][key] = list(tex.size)
            if key not in out['sizes']:
                out['sizes'][key] = list(bpy.data.images.load(str(path), check_existing=False).size)
    connect()
    extras = Counter56.make()
    for name in list(post['meshes']) + extras:
        if name == 'SM_Returns':  # Sealed R03 walls replaced by the walkable office.
            continue
        obj = bpy.data.objects[name]
        obj.data.calc_loop_triangles()
        x, y, z = obj.location
        spec = dict(at=[x, -y, z], slots=[s.name for s in obj.material_slots],
                    hulls=len(obj.children), tri=len(obj.data.loop_triangles), size=[round(v,4) for v in obj.dimensions],
                    state=post['meshes'].get(name,{}).get('state',''))

        out['meshes'][name] = spec
        if name in ('SM_Fabric','SM_Windows'):
            assert all(spec[k] == sealed['meshes'][name][k] for k in ('tri','at','slots','hulls'))
        assert not any(t.area == 0 for t in obj.data.loop_triangles), name
        dest = OUT/'FBX'/(name+'.fbx')
        if dest.exists():
            dest.unlink()
        Export56.export(obj, OUT)
    out['sha256'] = {p.name:digest(p) for p in sorted((OUT/'Textures').iterdir())}
    (OUT/'Source.json').write_text(json.dumps(out, indent=2)+'\n', encoding='utf8')
    print('DESCENT source:', len(out['meshes']), 'meshes', len(out['sha256']), 'textures')


if __name__ == '__main__':
    extract()

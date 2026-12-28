"""R05. Inspect packed sources in headless Blender. No edits to the master files."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / 'ArtSource'
OUT = ROOT / 'docs/Production/Environment/Roster/Sources.json'
SCENES = {
    'Production/Arrival/Arrival01.blend': ('SM_RadioGrille', 'SM_RadioNeedle', 'SM_RadioKey'),
    'Production/Blender/DescentStudy.blend': (),
    'Production/Blender/TransferKit.blend': (),
    'Production/Checkpoint/Post01.blend': (
        'SM_Desk', 'SM_Sash', 'SM_Returns', 'SM_Intercom', 'SM_Terminal', 'SM_Windows'),
    'Production/Transit/TransitHall.blend': (),
    'Production/Transit/TransitKit.blend': ('SM_Leaf', 'SM_Terminal', 'SM_Tray', 'SM_Relay'),
    'R17/Blender/Watchman.blend': ('SM_WardenHandL', 'SM_WardenHandR', 'SM_WardenArmL', 'SM_WardenArmR'),
}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def size(points, scale):
    return [round((max(a) - min(a)) * scale, 3) for a in zip(*points)]


def inspect(path, picks):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    data = bpy.data
    scale = bpy.context.scene.unit_settings.scale_length * 100
    models = [obj for obj in data.objects if obj.type == 'MESH']
    images = [im for im in data.images if im.source in {'FILE', 'MOVIE', 'SEQUENCE', 'TILED'}]
    if abs(scale - 1) > 1e-5:
        raise ValueError(f'Expected centimetres in {path.name}')
    if data.libraries or any(not im.packed_files for im in images):
        raise ValueError(f'Unpacked sources or external libraries in {path.name}')
    report = dict(sha256=digest(path), cmPerUnit=round(scale, 6),
                  meshObjects=len(models), meshData=len(data.meshes), packedImages=len(images),
                  armatures=len(data.armatures), actions=len(data.actions),
                  withVertexGroups=sum(bool(obj.vertex_groups) for obj in models),
                  withModifiers=sum(bool(obj.modifiers) for obj in models), selected={})
    for name in picks:
        obj = data.objects[name]
        if obj.type != 'MESH' or not obj.data.polygons or not obj.material_slots:
            raise ValueError(f'Expected a textured mesh for {name}')
        mesh = obj.data
        rec = dict(localSizeCm=[round(v * scale, 3) for v in obj.dimensions],
                   triangles=len(mesh.loop_triangles), slots=len(obj.material_slots))
        if 'MI_Scope' in obj.material_slots:
            slot = obj.material_slots.find('MI_Scope')
            screen = [tri for tri in mesh.loop_triangles if tri.material_index == slot]
            rec['scopeTriangles'] = len(screen)
            rec['scopeWorldCm'] = size(
                [obj.matrix_world @ mesh.vertices[i].co for tri in screen for i in tri.vertices], scale)
        report['selected'][name] = rec
    if path.name == 'Post01.blend' and report['selected']['SM_Terminal'].get('scopeTriangles') != 2:
        raise ValueError('Check the CRT face before selecting a display')
    if path.name == 'Watchman.blend':
        parts = [o for o in models if o.name.startswith('SM_Warden')]
        report['warden'] = dict(
            parts=len(parts), triangles=sum(len(o.data.loop_triangles) for o in parts),
            slots=sum(len(o.material_slots) for o in parts),
            worldSizeCm=size([o.matrix_world @ v.co for o in parts for v in o.data.vertices], scale))
    return report


def verify_sources(group):
    folder = ART / 'Production' / group
    entries = json.loads((folder / 'Manifest.json').read_text(encoding='utf-8'))['files']
    counts = Counter()
    for key, expected in entries.items():
        path = folder / key
        if path.suffix not in {'.png', '.blend', '.fbx'}:
            continue
        if not path.resolve().is_relative_to(folder) or digest(path) != expected:
            raise ValueError(f'Check source or LFS: {group}/{key}')
        counts[path.suffix] += 1
    if set(counts) != {'.blend', '.png', '.fbx'}:
        raise ValueError(f'Incomplete source set: {group}')
    return dict(counts)


def main():
    if not bpy.app.background:
        raise RuntimeError('Run in a separate background process')
    report = {'blender': bpy.app.version_string,
              'checkedFiles': {g: verify_sources(g) for g in ('Arrival', 'Transit')},
              'scenes': {key: inspect(ART / key, picks) for key, picks in SCENES.items()}}
    # Explicit regeneration only, never replace the checked-in reference from a test.
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if args == ['--snapshot']:
        path = ROOT / 'Saved/ProductionChecks/R05/Sources.json'
        if path.resolve() != path:
            raise ValueError(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print('Snapshot:', path)
    elif args:
        raise ValueError('Expected no arguments or --snapshot')
    elif report != json.loads(OUT.read_text(encoding='utf-8')):
        raise ValueError('Source inventory changed. Generate a snapshot and compare with R05.')
    else:
        print('R05 PASS', len(SCENES), 'masters,', report['checkedFiles'])


if __name__ == '__main__':
    main()

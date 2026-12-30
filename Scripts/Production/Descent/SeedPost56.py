"""Verify the sealed 5.6.1 delivery and seed the parts unchanged in the playable post."""
from hashlib import sha256
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[3]
NATIVE = ROOT/'ArtSource/Production/Checkpoint/Unreal56'
FOLDER = 'Content/SFV/Production/Chapter01/Checkpoint/'


def seed():
    table = json.loads((NATIVE/'Manifest.json').read_text(encoding='utf8'))
    assert sum(name.endswith(('.umap', '.uasset')) for name in table) == 74
    assert len(table) == 77
    selected = []
    for name, digest in table.items():
        path = NATIVE / name
        assert path.resolve().is_relative_to(NATIVE), name
        raw = path.read_bytes()
        if path.suffix in ('.csv', '.json'):
            raw = raw.replace(b'\r\n', b'\n')
        assert sha256(raw).hexdigest() == digest, name
        # The scale fixture and closed test map stay in ArtSource. The test
        # end walls and sealed office door cannot be used for the through route.
        if (name.startswith(FOLDER + 'Textures/T_') and path.stem != 'T_PostContact'
                or name in (FOLDER + 'Meshes/SM_Fabric.uasset', FOLDER + 'Meshes/SM_Windows.uasset')):
            selected.append(name)
    assert len(selected) == 50
    for name in selected:
        dest = ROOT / name
        assert dest.resolve().is_relative_to(ROOT / FOLDER)
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(NATIVE/name, dest)
    print('SFV56 PASS R03 74 packages, 50 starting packages, 24 superseded or lab-only')


if __name__ == '__main__':
    seed()

"""Read the actual project package classes from UE, then register only our chapter paths."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPORT = ROOT / 'Saved/Descent56/Registry.json'
MANIFEST = ROOT / 'docs/ASSET_MANIFEST.csv'
BASE = '/Game/SFV/Production/Chapter01/'
EXTERNAL = BASE + 'Audio/'


def scan():
    import unreal as u
    sys.path.insert(0, str(HERE))
    from Mode56 import guard
    guard()
    registry = u.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous([BASE.rstrip('/')], force_rescan=True)
    found = {}
    for item in registry.get_assets_by_path(BASE.rstrip('/'), recursive=True):
        name = str(item.package_name)
        if name.startswith(EXTERNAL):
            continue
        kind = str(item.asset_class_path.asset_name)
        assert kind != 'ObjectRedirector' and name.startswith(BASE), (name, kind)
        if kind in ('World', 'Blueprint', 'StaticMesh', 'Material', 'MaterialInstanceConstant', 'Texture2D',
                    'SkeletalMesh', 'Skeleton', 'PhysicsAsset', 'AnimSequence', 'DataAsset', 'PrimaryDataAsset'):
            assert name not in found, (name, kind)
            found[name] = kind
        else:
            raise ValueError(f'Unexpected asset {name}, type {kind}')
    assert found.get(BASE+'L_Descent') == 'World'
    assert found.get(BASE+'BP_DescentMode') == 'Blueprint'
    disk = {'/Game/'+p.relative_to(ROOT/'Content').with_suffix('').as_posix()
            for p in (ROOT/'Content'/BASE[6:]).rglob('*') if p.is_file() and
            'Audio' not in p.relative_to(ROOT/'Content'/BASE[6:]).parts}
    assert set(found) == disk, set(found) ^ disk
    REPORT.write_text(json.dumps(found, indent=2, sort_keys=True)+'\n', encoding='utf8')
    print('SFV56 PASS Registry', len(found))


def sync(write):
    current = MANIFEST.read_text(encoding='utf-8-sig').splitlines()
    found = json.loads(REPORT.read_text(encoding='utf8'))
    other = [row for row in current if not row.startswith(BASE) or row.startswith(EXTERNAL)]
    def source(name):
        return {'Communications':'SFV-026', 'Housing':'SFV-026', 'Vector':'SFV-027',
                'Hands':'SFV-028', 'Officer':'SFV-029'}.get(name[len(BASE):].split('/')[0], 'SFV-025')
    rows = other + [f'{name},{kind},{source(name)}' for name, kind in sorted(found.items())]
    if write:
        MANIFEST.write_text('\n'.join(rows)+'\n', encoding='utf8', newline='\n')
    elif current != rows:
        raise ValueError('Run Registry56.py --write after an editor scan')
    print('Manifest:', len(found), 'chapter packages,', len(other)-1, 'other packages')


if __name__ == '__main__':
    if 'unreal' in sys.modules:
        scan()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--write', action='store_true')
        sync(parser.parse_args().write)

"""Freeze and validate the Sealed R03 QA delivery without Unreal."""
import hashlib
import json
from pathlib import Path
import re
import stat

BASE = 'SFV/Production/Chapter01/Checkpoint/'
CONTACT = 'T_PostContact.png'
CONTACT_SHA = 'f91f13a5b6f8ae31fde7130ee72655e24614b93473210f5c054848b123024e6a'
# Reviewed Sealed 5.6.1 geometry, slots and texture settings, independent of key order.
REPORT_SHA = '66186aec91dc39310d8285b883075071c0d93d9707630d174c43ed4ce0b0f8b5'
MAGIC = bytes.fromhex('c1832a9e')
VERSION = bytes.fromhex('050006000100f469a50212000000') + b'++UE5+Release-5.6'
SOURCE = re.compile(rb'\x00\[{ "RelativeFilename" : "([^"]{1,150})", "Timestamp" : "[0-9]+", '
                    rb'"FileMD5" : "([a-f0-9]{32})", "DisplayLabelName" : "" }\]\x00')
# Ignore short random runs inside compressed bulk data.
LOCAL = re.compile(rb'(?<=[a-z]):[/\\][ -~]{6}|(?<=[a-z]\0):\0[/\\]\0(?:[ -~]\0){6}'
                   rb'|\\\\[a-z0-9_.-]{2,}[/\\][ -~]{4}|\\\0\\\0(?:[a-z0-9_.-]\0){2,}[/\\]\0')
PRIVATE = ('securitytoken', '/users/', '\\users\\', '/home/', 'unreal59')
FORBIDDEN = [word.encode(enc) for word in PRIVATE for enc in ('ascii', 'utf-16le')]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def local(path):
    require('..' not in path.parts and path.resolve() == path.absolute(), 'Unsafe delivery path')
    return path


def info(path):
    meta = local(path).lstat()
    require(not getattr(meta, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            'Unexpected reparse point')
    return meta


def read(path):
    meta = info(path)
    require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1, 'Expected a regular local file')
    data = path.read_bytes()
    return data.replace(b'\r\n', b'\n') if path.suffix in ('.json', '.csv') else data


def inventory(root, names):
    """Check each directory before descending, including case on Windows."""
    tree = {}
    for name in names:
        path = Path(name)
        while path.name:
            tree.setdefault(path.parent, set()).add(path.name)
            path = path.parent
    for directory in sorted(tree, key=lambda d: len(d.parts)):
        folder = root / directory
        info(folder)
        require({p.name for p in folder.iterdir()} == tree[directory], 'Unexpected delivery inventory')


def packages(raw):
    report = json.loads(raw.decode('ascii'))
    require(hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest() == REPORT_SHA
            and report['contactSHA256'] == CONTACT_SHA and report['source'] == 'Sealed'
            and raw == (json.dumps(report, indent=2) + '\n').encode(), 'Unexpected Sealed readback')
    items = {'QA/L_Post56': 'World', 'Materials/M_Surface': 'Material',
             'Materials/M_WiredGlass': 'Material'}
    for name in report['meshes']:
        items[('QA/' if name == 'SM_Meter' else 'Meshes/') + name] = 'StaticMesh'
    for name in report['textures']:
        items['Textures/' + name] = 'Texture2D'
        if name.endswith('_BC'):
            items['Materials/MI_' + name[2:-3]] = 'MaterialInstanceConstant'
    return {'/Game/' + BASE + name: items[name] for name in sorted(items)}


def validate(data, package, kind, allowed, rel, source):
    error = 'Invalid native package ' + package
    require(data.startswith(MAGIC) and data.endswith(MAGIC) and VERSION in data[:2048]
            and b'/Script/Engine.' + kind.encode() + b'\0' in data, error)
    refs = re.findall(rb'/Game/[\w/]+', data)
    require(refs and refs[0] == package.encode() and set(refs) <= allowed, error)
    lower = data.lower()
    require(not LOCAL.search(lower) and not any(word in lower for word in FORBIDDEN), error)
    count = 2 if rel else 0  # Registry tag and serialized UAssetImportData.
    entries = SOURCE.findall(data)
    require(len(entries) == lower.count(b'relativefilename') == count
            and 'relativefilename'.encode('utf-16le') not in lower, error)
    if rel:
        filename, md5 = entries[0]
        require(entries[1] == entries[0] and filename == ('../' * 6 + 'Import/' + rel).encode(), error)
        if source is not None:
            require(hashlib.md5(source, usedforsecurity=False).hexdigest().encode() == md5, error)


def collect(root, freezing):
    report = read(root / ('Saved/verify.json' if freezing else 'Readback.json'))
    items = packages(report)
    paths = {'Content/' + key.removeprefix('/Game/') + ('.umap' if kind == 'World' else '.uasset'): key
             for key, kind in items.items()}
    sources = {key: ('FBX/' + Path(key).name + '.fbx' if kind == 'StaticMesh'
                     else 'Textures/' + Path(key).name + '.png')
               for key, kind in items.items() if kind in ('StaticMesh', 'Texture2D')}
    csv = 'Package,Class,LicenseId\n' + ''.join(f'{k},{v},SFV-023\n' for k, v in items.items())
    output = {'Readback.json': report, 'Packages.csv': csv.encode()}
    if freezing:
        inventory(root / 'Content/SFV', [name.removeprefix('Content/SFV/') for name in paths])
        inventory(root / 'Import', sources.values())
    else:
        inventory(root, [*paths, *output, CONTACT, 'Manifest.json'])
        require(read(root / 'Packages.csv') == output['Packages.csv'], 'Bad package ledger')
    contact = read(root / ('Import/Textures/' + CONTACT if freezing else CONTACT))
    require(hashlib.sha256(contact).hexdigest() == CONTACT_SHA, 'Bad contact texture')
    output[CONTACT] = contact
    allowed = {key.encode() for key in items}
    for name, key in paths.items():
        rel = sources.get(key)
        source = contact if rel == 'Textures/' + CONTACT else None
        if freezing and rel and source is None:
            source = read(root / 'Import' / rel)
        output[name] = read(root / name)
        validate(output[name], key, items[key], allowed, rel, source)
    return output


def delivery(dest, lab=None):
    try:
        local(dest)
        if lab is not None:
            require(not dest.exists(), 'Delivery already exists')
        output = collect(lab if lab is not None else dest, lab is not None)
        hashes = {name: hashlib.sha256(raw).hexdigest() for name, raw in output.items()}
        manifest = (json.dumps(hashes, indent=2, sort_keys=True) + '\n').encode()
        if lab is None:
            require(read(dest / 'Manifest.json') == manifest, 'Delivery hash mismatch')
        else:
            dest.mkdir(parents=True)
            output['Manifest.json'] = manifest
            for name, raw in output.items():
                path = local(dest / name)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
        return hashes
    except (OSError, ValueError, RecursionError) as exc:
        raise RuntimeError('Delivery failed: ' + type(exc).__name__) from None


def freeze(lab: Path, dest: Path) -> dict[str, str]:
    return delivery(dest, lab)


def check(dest: Path) -> dict[str, str]:
    return delivery(dest)

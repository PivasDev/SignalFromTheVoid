"""Exercise the R03 delivery checks in memory. No files are modified."""
from pathlib import Path
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from Run56 import DELIVERY, Delivery56 as kit, require


def main():
    hashes = kit.check(DELIVERY)
    require(len(hashes) == 77, 'Unexpected number of files')
    mesh = next(p for p in hashes if p.endswith('/SM_Returns.uasset'))
    path = DELIVERY / mesh
    data = kit.read(path)
    read = kit.read
    errors = []

    def reject(rel, damaged, reason):
        target = DELIVERY / rel
        require(damaged != read(target), f'No mutation for {rel}')
        with patch.object(kit, 'read', lambda p: damaged if p == target else read(p)):
            try:
                kit.check(DELIVERY)
            except RuntimeError as err:
                require(str(err).startswith(reason), f'Wrong failure for {rel}: {err}')
                errors.append(reason)
            else:
                raise RuntimeError(f'Accepted mutated file {rel}')

    for name, message in [('Manifest.json', 'Delivery hash mismatch'), ('Packages.csv', 'Bad package ledger'),
                          ('Readback.json', 'Unexpected Sealed readback'), (kit.CONTACT, 'Bad contact texture')]:
        reject(name, read(DELIVERY / name) + b' ', message)

    filename, digest = kit.SOURCE.findall(data)[0]
    for damaged in (data[4:], data[:-1], data.replace(kit.VERSION, b'++UE5+Release-5.9'),
                    data.replace(b'/Script/Engine.StaticMesh', b'/Script/Engine.World'),
                    data.replace(b'/Game/SFV/', b'/Game/Other/'), data[:-4] + b'/Game/Foreign' + data[-4:],
                    data.replace(filename, b'X:/local/mesh.fbx'), data.replace(filename, b'../out/mesh.fbx'),
                    data.replace(digest, b'c' * 32, 1),
                    data[:-4] + 'D:\\records\\QA'.encode('utf-16le') + data[-4:]):
        reject(mesh, damaged, 'Invalid native package')
    reject(mesh, data[:-4] + b'changed' + data[-4:], 'Delivery hash mismatch')
    try:
        kit.freeze(DELIVERY, DELIVERY)
    except RuntimeError as err:
        require(str(err) == 'Delivery already exists', str(err))
    else:
        raise RuntimeError('Expected overwrite protection')
    require(kit.check(DELIVERY) == hashes, 'Delivery changed during test')
    print(f'PASS: rejected {len(errors)} mutations and refused a second freeze.')


if __name__ == '__main__':
    main()

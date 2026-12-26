"""Fetch the four CC0 source meshes into the local scratch folder, verify the API digests."""
from pathlib import Path
import hashlib, json, urllib.request

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[2] / 'Saved/Post01/Poly'
ASSETS = {'Cart':'industrial_storage_cart', 'Cabinet':'utility_box_02',
          'Lamp':'desk_lamp_arm_01', 'Stool':'metal_stool_02'}


def get(url):
    assert url.startswith(('https://dl.polyhaven.org/', 'https://api.polyhaven.com/'))
    req = urllib.request.Request(url, headers={'User-Agent':'SFV-Post01-AssetReview/1.0'})
    with urllib.request.urlopen(req, timeout=35) as response:
        return response.read()


def fetch():
    report = {}
    for key, name in ASSETS.items():
        folder = CACHE / key
        folder.mkdir(exist_ok=True, parents=True)
        meta = json.loads(get('https://api.polyhaven.com/info/' + name))
        asset = json.loads(get('https://api.polyhaven.com/files/' + name))['gltf']['1k']['gltf']
        report[key] = dict(page='https://polyhaven.com/a/'+name, authors=list(meta['authors']),
                           license='https://polyhaven.com/license', files={})
        for rel, entry in [(name+'.gltf', asset), *asset['include'].items()]:
            target = (folder/rel).resolve()
            assert target.is_relative_to(folder) and target.suffix in ('.gltf','.bin','.jpg','.png')
            data = target.read_bytes() if target.exists() else get(entry['url'])
            assert len(data)==entry['size'] and hashlib.md5(data).hexdigest()==entry['md5'], rel
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(data)
            report[key]['files'][rel] = dict(url=entry['url'],sha256=hashlib.sha256(data).hexdigest())
            print(key, rel, len(data), flush=True)
    (CACHE/'Sources.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    fetch()

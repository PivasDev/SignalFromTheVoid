"""Compare two sets of in-game Post01 inspect/inspect720 sequences. Requires Pillow."""
from pathlib import Path
import json, sys
from PIL import Image, ImageStat

def measure(folder, scale, name):
    files=sorted(folder.glob(name+'_*.png'))
    assert len(files)==12, (folder,name,len(files))
    means=[]
    for i,p in enumerate(files):
        assert p.stem==f'{name}_{i:03d}'
        with Image.open(p) as image:
            assert image.size==(1280*scale,720*scale)
            region=image.crop(tuple(scale*x for x in (797,225,811,360)))
            means.append(round(ImageStat.Stat(region.convert('L')).mean[0],3))
    return dict(means=means,span=round(max(means)-min(means),3),
                largest_step=round(max(abs(a-b) for a,b in zip(means,means[1:])),3))

def summarize(folder):
    result={}
    for key,scale in (('Inspect',2),('Inspect720',1)):
        result[key]={name:measure(folder/key,scale,name) for name in ('00_lit','01_unlit','11_lit')}
    return result

if __name__=='__main__':
    before,after=map(Path,sys.argv[1:])
    data={'before':summarize(before),'after':summarize(after)}
    print(json.dumps(data,indent=2))
    for key in data['after']:
        for name in ('00_lit','01_unlit'):
            assert data['after'][key][name]['span']<5,(key,name)

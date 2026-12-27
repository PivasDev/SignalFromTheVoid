"""Check the seven dark louvres between the six lit gaps in the Transit grille shot."""
import hashlib,json
import cv2
import numpy as np
from Run import OUT


def measure(path,x):
    img=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
    assert img is not None and img.shape==(1440,2560),path
    # Match the FOV 90 camera in Work.cpp. Project the door's front at X ~ -3 cm.
    forward=np.array([-500.,-193.,-68.])
    forward/=np.linalg.norm(forward)
    right=np.array([-forward[1],forward[0],0])
    right/=np.linalg.norm(right)
    up=np.cross(forward,right)
    bands=[]
    for z in range(52,77,2):
        samples=[]
        for y in np.linspace(-124,-76,18):
            delta=np.array([-2.9-x,y-60,z-160])
            scale=1280/(delta@forward)
            i=round(1280+scale*(delta@right))
            j=round(720-scale*(delta@up))
            samples.append(img[j,i-2:i+3].mean())
        bands.append(np.mean(samples))
    return round(float(np.mean(bands[1::2])-np.mean(bands[::2])),2)


def check(folder):
    cv2.setNumThreads(1)
    levels=[measure(folder/f'{n:04}.png',405.+3.5*abs(90-n)) for n in range(181)]
    info=dict(capture_sha256=hashlib.sha256((folder/'0030.png').read_bytes()).hexdigest(),
        forced_lod0=measure(folder/'Near.png',570),forced_lod1=measure(folder/'Far.png',570),
        frames=len(levels),contrast_min=min(levels),contrast_max=max(levels),
        weak_frames_below_5=sum(t<5 for t in levels),
        largest_delta=round(max(abs(a-b) for a,b in zip(levels,levels[1:])),2))
    print(json.dumps(info,indent=2))
    assert min(info['forced_lod0'],info['forced_lod1'],min(levels))>=5,info
    assert abs(info['forced_lod0']-info['forced_lod1'])<5 and info['largest_delta']<5,info
    return info


if __name__=='__main__':
    check(OUT/'grille')

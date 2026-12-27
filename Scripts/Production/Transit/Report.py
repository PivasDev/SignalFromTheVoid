"""Check and copy raw captures, compare LODs and aggregate reproducible D3D11 runs."""
import csv
import numpy as np
import cv2
from Run import LAB,OUT,DOC,ART,sha
from Delivery import copy,write,read
CHECK=DOC/'Checks'
VIEW=DOC/'UE'
cv2.setNumThreads(2)
STEPS=('before','after','lod0','eco','limit','pacing','bench')


def log(name):
    return (LAB/(name+'.log')).read_text(errors='replace')


def summary(nums):
    a=np.array(nums,dtype='float64')
    return dict(zip(('min','mean','p50','p95','p99','max'),[round(float(y),4) for y in
        (min(a),np.mean(a),*np.percentile(a,[50,95,99]),max(a))]))


def metrics(name):
    assert 'TRANSIT bench PASS' in log(name)
    file=LAB/(name+'.csv')
    rows=np.genfromtxt(file,delimiter=',',names=True)
    assert len(rows)>100 and np.isfinite(rows['vram']).all() and min(rows['vram'])>0
    duration=float(rows[-1]['time'])
    assert (180. if name in ('limit','pacing') else 30.)<=duration<181
    assert (rows['time'][1:]>rows['time'][:-1]).all() and set(rows['reserve'])=={0.,1.}
    assert set(rows['w'])=={1280 if name=='eco' else 2560}
    for k in ['tex','nonstream','vram','rss','required']:
        assert min(rows[k])>0,k
    result=dict(frames=len(rows),seconds=round(duration,4),fps=round(len(rows)/duration,2),
        ms33=int(sum(rows['wall']>33.33)),ms50=int(sum(rows['wall']>50)),sha256=sha(file),
        main=summary(rows[rows['reserve']==0]['wall']),reserve=summary(rows[rows['reserve']==1]['wall']))
    for k in rows.dtype.names[2:-1]:
        result[k]=summary(rows[k])
    gpu=LAB/(name+'.gpu.csv')
    if gpu.exists():
        with gpu.open(encoding='utf8') as f:
            samples=[line for line in list(csv.reader(f))[1:] if len(line)==10]
        if samples:
            result.update(card=samples[-1][1].strip(),adapterTotalMaxMiB=max(int(line[-2]) for line in samples))
    # Compact per-second series. Raw per-frame files stay under the local lab with recorded hashes.
    with (CHECK/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('second,frames,average_ms,p95_ms,max_ms,gpu_mean_ms,draws_mean,triangles_mean,tex_MiB,nonstream_MiB,vram_MiB,budget_MiB,required_MiB,overbudget_MiB,rss_MiB'.split(','))
        for i in range(round(duration)):
            a=rows[(rows['time']>=i)&((rows['time']<i+1) if i+1<round(duration) else True)]
            assert len(a)
            w.writerow([i,len(a)]+[round(float(v),4) for v in (np.mean(a['wall']),np.percentile(a['wall'],95),max(a['wall']),
                *(np.mean(a[k]) for k in ['gpu','draws','tris']),*(max(a[k]) for k in ['tex','nonstream','vram','budget','required','overbudget','rss']))])
    return result


def capture():
    cases={'shots':24,'ecoshots':24,'inspect':12,'ecoinspect':12,'compare':6}
    inventory={}
    for mode,n in cases.items():
        console=log(mode)
        assert 'TRANSIT capture PASS 0 camera errors' in console
        assert not any(s in console for s in ('Failed to compile Material','LogMaterial: Warning:','LogNavigation: Error:','Overlap=1'))
        files=sorted((OUT/mode).glob('*.png'))
        assert len(files)==n
        info={}
        for i,p in enumerate(files):
            assert 'TRANSIT shot '+p.stem+' ' in console,p
            w,h=(2560,1440) if mode in ('compare','shots') else (1280,720)
            img=cv2.imread(str(p),cv2.IMREAD_GRAYSCALE)
            assert img.shape==(h,w) and img.std()>3,(p,img.std())
            percentiles=np.percentile(img,[1,50,99])
            stats=dict(file=p.name,sha256=sha(p),px=[w,h],luma_p01_p50_p99=[round(float(t),2) for t in percentiles],
                       blackPct=round((img==0).mean()*100,3),whitePct=round((img==255).mean()*100,3))
            if mode=='shots' and i+1 in (1,2,3,4,5,6,7,8,9,10,11,12,14,15,16,17,18,19,21,23,24):
                target=VIEW/p.name
            elif mode=='ecoshots' and i+1 in (1,5,6,10):
                target=VIEW/'Eco'/p.name
            elif mode=='inspect' or (mode=='ecoinspect' and i==6):
                target=CHECK/mode/p.name
            elif mode=='compare' and i in (0,2,4):
                target=CHECK/mode/p.name
            else: target=None
            if target is not None:
                copy(p,target)
                stats['path']=target.relative_to(DOC).as_posix()
            info[p.stem]=stats
        assert len({v['sha256'] for v in info.values()})>n//2
        inventory[mode]=info
    write(CHECK/'Capture.json',inventory)
    pairs={}
    comp=sorted((OUT/'compare').glob('*.png'))
    for i in [0,1]:
        ref=cv2.imread(str(comp[i])).astype('float32')
        for j in [2,4]:
            delta=np.abs(cv2.imread(str(comp[i+j])).astype('float32')-ref)
            pairs[comp[i+j].stem]=dict(reference=comp[i].stem,meanAbsolute8bit=round(float(delta.mean()),4),
                changedOver20Pct=round(float((delta.max(axis=2)>20).mean()*100),4))
    write(CHECK/'Lod.json',pairs)


def checks():
    for name in ('pie','route','ecoroute'):
        console=log(name)
        assert 'TRANSIT route PASS checks=1267 errors=0 PIE='+str(int(name=='pie')) in console
        assert sum('LogTemp: Display: TRANSIT leg ' in a and ' PASS ' in a for a in console.splitlines())==16
        if name=='pie': assert 'Result={Success}' in console
    for name in ['pie','route','ecoroute','shots','inspect','compare','ecoshots','ecoinspect','film','verify',*STEPS]:
        keep=[]
        if name=='before' and not (LAB/'before.log').is_file() and (CHECK/'before.txt').exists():
            continue
        for r in log(name).splitlines():
            if 'LogAutomationController: LogTemp:' in r: continue
            if ('TRANSIT ' in r and 'Command Line' not in r) or 'Test Completed. Result=' in r or (
                name in STEPS and 'LastSetBy:' in r and any(k in r for k in ['sg.','r.ScreenPercentage','r.ForceLOD','r.Streaming.PoolSize','t.MaxFPS'])):
                keep.append(r.strip())
        assert keep,name
        (CHECK/(name+'.txt')).write_text('\n'.join(keep)+'\n',encoding='utf8',newline='\n')
    assert 'TRANSIT capture PASS film 540' in log('film')
    assert 'TRANSIT mesh validation PASS 66' in log('verify')
    cold=LAB.parent/'Transit01Clean'
    if (cold/'route.log').exists():
        assert read(cold/'Restored.json')=={name.split('/Transit/',1)[1]:digest for name,digest in
            read(ART/'Manifest.json')['files'].items() if name.startswith('Unreal59/Content/')}
        route=(cold/'route.log').read_text(errors='replace')
        assert 'TRANSIT route PASS checks=1267 errors=0' in route
        selected=[line.rstrip() for line in route.splitlines() if 'LogTemp: Display: TRANSIT ' in line]
        (CHECK/'Restore.txt').write_text('\n'.join(selected)+'\n',encoding='utf8',newline='\n')
    data={n:metrics(n) for n in STEPS if (LAB/(n+'.csv')).is_file()}
    if 'before' not in data and (CHECK/'Performance.json').exists():
        data={'before':read(CHECK/'Performance.json')['before'],**data}
    write(CHECK/'Performance.json',data)


if __name__=='__main__':
    CHECK.mkdir(parents=True,exist_ok=True)
    capture()
    checks()
    assert len(read(CHECK/'Performance.json'))==len(STEPS)

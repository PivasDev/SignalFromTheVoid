"""Verify the unaltered viewport PNGs, encode the direct game take and record the test runs."""
import subprocess,shutil,re,csv
import imageio_ffmpeg as ff
import cv2,numpy as np
from Run import LAB,OUT,DOC,sha,read,write
from Delivery import copy
cv2.setNumThreads(2)
checks=DOC/'Checks'
views=DOC/'UE'
checks.mkdir(parents=True,exist_ok=True)
views.mkdir(exist_ok=True)
def log(key):
    return (LAB/(key+'.log')).read_text(encoding='utf8',errors='replace')
def extract(key,extra='Result={Success}'):
    lines=[a[a.find('ARRIVAL '):].strip() if 'ARRIVAL ' in a else a.strip() for a in log(key).splitlines()
           if 'ARRIVAL ' in a or (extra in a and 'Arrival01.Path' in a)]
    assert lines and not any('MISMATCH' in k or 'FAIL' in k for k in lines)
    (checks/(key+'.txt')).write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
def metrics(key):
    if key=='previous':
        p=LAB/'Original/bench.csv'
        assert 'ARRIVAL bench PASS' in log('Original/bench')
    else:
        assert 'ARRIVAL bench PASS' in log(key)
        extract(key)
        p=LAB/(key+'.csv')
    values=np.genfromtxt(p,delimiter=',',names=True)
    assert len(values)>100 and np.isfinite(values['wall']).all() and np.min(values['vram'])>0
    assert np.max(values['time'])>=30 and set(values['reserve'])=={0.,1.}
    def stats(v):
        return {k:round(float(m),4) for k,m in zip(('mean','p50','p95','p99','max'),
               [np.mean(v),*np.percentile(v,[50,95,99]),max(v)])}
    report=dict(frames=len(values),seconds=round(values[-1]['time'],4),fps=round(len(values)/values[-1]['time'],2),
        above33=int(sum(values['wall']>33.33)),sha256=sha(p),normal=stats(values[values['reserve']==0]['wall']),
        reserve=stats(values[values['reserve']==1]['wall']))
    for k in values.dtype.names[2:-1]:report[k]=stats(values[k])
    with (checks/(key+'.csv')).open('w',encoding='utf8',newline='') as out:
        f=csv.writer(out,lineterminator='\n')
        f.writerow(['second','frames','mean_ms','p95_ms','max_ms','gpu_mean_ms','draws_mean','triangles_mean','tex_max_MiB','local_max_MiB','overbudget_max_MiB'])
        for i in range(30):
            a=values[(values['time']>=i)&((values['time']<i+1) if i<29 else True)]
            assert len(a)
            f.writerow([i,len(a)]+[round(float(x),4) for x in (np.mean(a['wall']),np.percentile(a['wall'],95),max(a['wall']),
                 np.mean(a['gpu']),np.mean(a['draws']),np.mean(a['tris']),max(a['tex']),max(a['vram']),max(a['overbudget']))])
    print(key,report['fps'],report['wall'],report['vram']['max'],report['overbudget']['max'])
    return report
def pixels(path):
    im=cv2.imread(str(path),cv2.IMREAD_COLOR)
    assert im is not None,path
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    return dict(width=gray.shape[1],height=gray.shape[0],sha256=sha(path),mean=round(gray.mean(),3),peak=int(gray.max()),
        pctBlack=round(float(np.mean(gray==0)*100),4),pctWhite=round(float(np.mean(gray==255)*100),4))
def captures():
    report={}
    initial=LAB/'Initial/quick.log'
    def cameras(raw):
        return [s[s.index('ARRIVAL shot '):] for s in raw.splitlines() if re.search('ARRIVAL shot 0[234]_',s)]
    if initial.exists():
        assert cameras(initial.read_text(errors='replace'))==cameras(log('quick'))
        (checks/'before.txt').write_text('\n'.join(cameras(log('quick')))+'\n',newline='\n')
    for key in ('shots','ecoshots','inspect','quick'):
        assert 'ARRIVAL capture PASS' in log(key)
        data={}
        for line in log(key).splitlines():
            if 'ARRIVAL shot ' not in line: continue
            name,info=line.split('ARRIVAL shot ')[1].split(' ',1)
            im=OUT/key/(name+'.png')
            v=pixels(im)
            assert 'overlap=0' in info
            assert (v['width'],v['height'])==((1280,720) if key in ('quick','ecoshots') else (2560,1440))
            if 'Out' in name:
                assert v['mean']<.15,v
            elif key!='inspect': assert 1<v['mean']<170,(key,name,v)
            data[name]=dict(**v,camera=info)
            if key=='shots':target=views/im.name
            elif key=='inspect' and name in ('diag_0','diag_1','diag_2'):target=checks/'collision'/im.name
            elif key=='ecoshots' and name[:2] in ('02','03','04','21'):target=checks/'eco'/im.name
            elif key=='quick' and name[:2] in ('02','03','04'):target=checks/'after'/im.name
            else:continue
            copy(im,target)
            if key=='quick':
                original=LAB/'Initial'/im.name
                if original.exists():copy(original,checks/'before'/im.name)
                assert (checks/'before'/im.name).exists()
        assert len(data)==(5 if key=='inspect' else 32)
        report[key]=data
        extract(key)
    for x in ('02_First','03_Sill','04_Reverse','20_ReserveCab','21_ReserveSill','22_ReserveBack','24_OutSill','27_TorchSill'):print(x,report['shots'][x])
    report['before']={x.stem:pixels(x) for x in (checks/'before').glob('*.png')}
    report['reference']={x.stem:pixels(x) for x in (DOC.parent/'Checkpoint/UE/01_Wide.png',DOC.parent/'Checkpoint/UE/08_Return.png',DOC.parent/'Views/Arrival.png')}
    write(checks/'Captures.json',report)
def movie():
    assert 'ARRIVAL capture PASS' in log('film')
    frames=sorted((OUT/'film').glob('*.png'))
    assert [p.name for p in frames]==[f'{n:04}.png' for n in range(270)]
    target=views/'Opening.mp4'
    subprocess.run([ff.get_ffmpeg_exe(),'-y','-loglevel','warning','-framerate','30','-i',str(OUT/'film/%04d.png'),
        '-an','-c:v','libx264','-threads','6','-crf','14','-pix_fmt','yuv420p','-preset','medium','-movflags','+faststart',str(target)],check=True)
    assert ff.count_frames_and_secs(str(target))==(270,9.)
    cap=cv2.VideoCapture(str(target))
    images=[]
    while True:
        ok,im=cap.read()
        if not ok:break
        assert im.shape[:2]==(720,1280) and im.mean()>5
        images.append(cv2.resize(im,(160,90)))
    cap.release()
    assert len(images)==270 and np.abs(images[1].astype(float)-images[76]).mean()>2
    print('Film verified',sha(target))
if __name__=='__main__':
    for trial in ('route','ecoroute','pie'):
        assert 'ARRIVAL route PASS' in log(trial)
        extract(trial)
    assert 'Result={Success}' in log('pie')
    perf=checks/'Performance.json'
    base=metrics('before') if (LAB/'before.csv').exists() else read(perf)['before']
    result=dict(before=base,bench=metrics('bench'),eco=metrics('eco'))
    if (LAB/'Original/bench.csv').exists(): result['previous']=metrics('previous')
    write(perf,result)
    captures()
    movie()

"""Check capture provenance and report wall-clock frame times for the Post01 lab."""
import csv, hashlib, json, re, statistics, struct, math, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
LAB=ROOT/'Saved/Post01'
ART=ROOT/'ArtSource/Production/Checkpoint'
DOC=ROOT/'docs/Production/Environment/Checkpoint'
OUT=DOC/'Checks'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def log(step): return (LAB/(step+'.log')).read_text(encoding='utf8',errors='replace')

def summary(rows):
    out={}
    for col in ('wall_ms','game_ms','render_ms','gpu_ms','draws','primitives'):
        a=sorted(float(r[col]) for r in rows)
        q=lambda k:a[math.ceil(k*len(a))-1]
        out[col]=dict(mean=round(statistics.mean(a),4),p50=q(.5),p95=q(.95),p99=q(.99),worst=a[-1])
    out.update(fps=round(1000/statistics.mean(float(r['wall_ms']) for r in rows),3),frames=len(rows),
               over_25ms=sum(float(r['wall_ms'])>25 for r in rows),over_33ms=sum(float(r['wall_ms'])>1000/30 for r in rows))
    return out

def bench(step):
    txt=log(step)
    assert 'RHI D3D11 with Feature Level SM5 is supported and will be used.' in txt
    assert 'LogLoad: Game class is \'SFVPostMode\'' in txt and 'Error:' not in txt
    checks,blocked,stream,other,pool=re.search(
        r'POST capsule checks (\d+) blocked (\d+), streaming ([.\d]+) MiB non-streaming ([.\d]+) MiB pool ([.\d]+)',txt).groups()
    assert not int(blocked)
    rows=list(csv.DictReader((LAB/(step+'.csv')).open()))
    low=step.startswith('eco')
    long=step in ('long','limit')
    size=(1280,720) if step=='eco' else (2560,1440)
    assert all((int(r['width']),int(r['height']))==size for r in rows)
    assert all(int(a['frame'])+1==int(b['frame']) for a,b in zip(rows,rows[1:]))
    assert 'r.ScreenPercentage = "100"' in txt
    assert 'r.SSR.Quality = "'+('0' if low else '2')+'"' in txt
    elapsed=0
    batches=[[] for i in range(3 if long else 1)]
    for row in rows:
        batches[min(len(batches)-1,int(elapsed/60000))].append(row)
        elapsed+=float(row['wall_ms'])
    assert abs(elapsed-(180000 if long else 6000))<250
    shutil.copyfile(LAB/(step+'.csv'),OUT/(step+'.csv'))
    return dict(size=size,profile='reduced' if low else 'high',screen_pct=100,ssr=0 if low else 2,
                fps_limit=60 if step=='limit' else 0,finished_frame=step.startswith('sync'),
                elapsed_s=round(elapsed/1000,4),streaming_mib=float(stream),nonstreaming_mib=float(other),
                pool_mib=float(pool),capsule_checks=int(checks),blocked=int(blocked),
                total=summary(rows),minutes=[summary(s) for s in batches] if long else [])

if __name__=='__main__':
    report={'engine':'UE 5.9.0 CL 61469031, Development Editor -game -RenderOffscreen', 'api':'D3D11 SM5',
            'gpu':'RTX 5070 12227 MiB, driver 610.88','cpu':'Ryzen 7 7700',
            'capture':'C++ FPlatformTime::Seconds and RHI frame counters, no screenshot during measurements',
            'measurement':'nearest rank percentiles. 20 s warmup + 9 x 20 s long or 6 s warmup + 6 s quick. Times in ms.',
            'runs':{k:bench(k) for k in ('long','limit','eco1440','eco','sync_short')}}
    (OUT/'Performance.json').write_text(json.dumps(report,indent=2)+'\n')
    proof={}
    for shot in sorted((DOC/'UE').glob('*.png')):
        assert struct.unpack('>II',shot.read_bytes()[16:24])==(2560,1440)
        assert f'Tracing Screenshot "{shot.stem}" taken with size: 2560 x 1440' in log('shots')
        proof[shot.name]=digest(shot)
    assert len(proof)==9
    for path in (ART/'Unreal59/Content').rglob('*.*'):
        assert digest(path)==digest(LAB/path.relative_to(ART/'Unreal59')),path
    assert 'POST walking result PASS' in log('travel')
    assert 'POST reloaded /Game/SFV/Post01/L_Post01' in log('verify')
    assert 'Verified master: 18 assemblies, 79 packed PBR sources including contact' in log('readback')
    def excerpt(name,keys):
        return [line for line in log(name).splitlines() if any(k in line for k in keys)]
    proof['UE']=(excerpt('shots',('RHI D3D11 with Feature Level SM5 is supported and will be used.',
                                 'POST shot ','Tracing Screenshot ','LogLoad: Game class'))+
                 excerpt('verify',('POST reloaded','Success -'))+excerpt('travel',('POST walking',))+
                 excerpt('readback',('Verified master:',)))
    (OUT/'Capture.json').write_text(json.dumps(proof,indent=2)+'\n')
    for step,run in report['runs'].items():
        print(step,run['total'],flush=True)

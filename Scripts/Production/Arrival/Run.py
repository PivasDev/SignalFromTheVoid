"""Isolated Arrival01. All engine writes stay below Saved/Arrival01*."""
from pathlib import Path
import hashlib, json, os, sys, subprocess, shutil, csv, statistics
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ART=ROOT/'ArtSource/Production/Arrival'
DOC=ROOT/'docs/Production/Environment/Arrival'
LAB=Path(os.getenv('ARRIVAL_LAB',ROOT/'Saved/Arrival01')).absolute()
ENGINE=Path(os.getenv('ARRIVAL_ENGINE',Path.home()/'Epic Games/UE_5.9'))/'Engine'
APP=ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'
BLENDER=Path(os.getenv('ARRIVAL_BLENDER','C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'))
USER=LAB/'User'
OUT=USER/'Saved'
PROJECT=LAB/'Arrival01.uproject'
BASE='/Game/SFV/Production/Chapter01/Arrival'
MAP=BASE+'/Maps/L_ArrivalTest'
REL=Path('Content')/BASE[6:]
CORE='ac16bcdd4e38d528f59daa21db8a69845b9f3440'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf8'))
def write(p,v): p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
def guard():
    assert LAB.resolve()==LAB and LAB.parent==ROOT/'Saved' and LAB.name.startswith('Arrival01')
    for p in (PROJECT,LAB/'Content',USER,LAB/REL,LAB/'Source'): assert p.resolve()==p
    if PROJECT.exists(): assert read(PROJECT)==read(HERE/'Lab/Arrival01.uproject')
    (LAB/'Content').mkdir(parents=True,exist_ok=True)
def launch(step,cmd,**env):
    print(step,flush=True)
    log=LAB/(step+'.log')
    with log.open('wb') as f:
        run=subprocess.run(list(map(str,cmd)),cwd=ROOT,env=dict(os.environ,**env),stdout=f,stderr=subprocess.STDOUT)
    msg=log.read_text(errors='replace',encoding='utf8')
    if run.returncode or 'Fatal error:' in msg or 'Error: Traceback' in msg:
        print('\n'.join(a[-500:] for a in msg.splitlines() if any(k in a for k in ['Error:','error C','Exception','Traceback','AssertionError','RuntimeError','fatal error']))[-3100:])
        print(msg[-1160:])
        raise RuntimeError(f'{run.returncode} in {log}')
    return msg
def restore(fresh):
    # Only immutable reference packages, never any pre-existing level from the other labs.
    paths={}
    for group in ['Transit','Checkpoint']+(['Arrival'] if fresh else []):
        src=ART.parent/group/'Unreal59'
        for p in src.rglob('*'):
            if p.is_file() and (p.suffix!='.umap' or group=='Arrival'):
                assert p.stat().st_size>260,'git lfs pull: '+str(p)
                paths[p.relative_to(src).as_posix()]=p
    if fresh:
        expected=read(ART/'Manifest.json')['packages']
        assert expected=={k:sha(p) for k,p in paths.items()},'Restore exact LFS versions first'
    stamp=LAB/'Snapshot.json'
    before=read(stamp) if stamp.is_file() else {}
    for k,p in paths.items():
        dest=LAB/k
        assert dest.resolve()==dest
        digest=sha(p)
        if dest.exists():
            found=sha(dest)
            if found==digest: continue
            if found!=before.get(k): raise RuntimeError('Modified '+k+'. Set ARRIVAL_LAB to a new Saved/Arrival01* path.')
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest)
    write(stamp,{k:sha(p) for k,p in paths.items()})
    print(len(paths),'lab packages',flush=True)
def build(check=False):
    assert read(ENGINE/'Build/Build.version')['MinorVersion']==9
    files={p.relative_to(HERE/'Lab'):p for p in (HERE/'Lab').rglob('*') if p.is_file()}
    for p in (ROOT/'Source/SignalFromTheVoid/Private/Interaction').glob('SFV*'):
        if p.name in ('SFVUsePoint.cpp','SFVUsePoint.h','SFVInteraction.h'):
            files[Path('Source/Arrival01')/p.name]=p
    dll=LAB/'Binaries/Win64/UnrealEditor-Arrival01.dll'
    if check and dll.exists() and all((LAB/k).is_file() and sha(LAB/k)==sha(p) and (LAB/k).stat().st_mtime<=dll.stat().st_mtime for k,p in files.items()): return
    for k,p in files.items():
        (LAB/k).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,LAB/k)
    launch('ubt',[ENGINE/'Build/BatchFiles/Build.bat','Arrival01Editor','Win64','Development',
        '-Project='+str(PROJECT),'-gather','-WaitMutex','-MaxParallelActions=5'])
def game(mode):
    assert PROJECT.exists()
    args=[APP,PROJECT,'-nop4','-nosound','-NoSplash','-NoLiveCoding','-dx11','-NoVSync','-NoLoadingScreen',
          '-NoSteam','-stdout','-FullStdOutLogOutput','-userdir='+str(USER),'-DDC=(ZenLocal(Sandbox=Arrival01))']
    if mode!='walk': args+=['-unattended','-RenderOffscreen']
    if mode in ('import','stage','verify','materials','meshes','contact'):
        flags=['-allowcommandletrendering','-asynctexturecompilation=0','-asyncstaticmeshcompilation=0'] if mode=='verify' else ['-nullrhi','-NoShaderCompile']
        return launch(mode,args+flags+['-run=pythonscript','-script='+str(HERE/'Stage.py'),'-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities'],ARRIVAL_STEP=mode)
    low=mode.startswith('eco')
    w,h=(1280,720) if low or mode in ('film','quick','stability') else (2560,1440)
    args+=[MAP,'-windowed','-ResX='+str(w),'-ResY='+str(h),'-ForceRes','-NoPause','-NoScreenMessages']
    if mode!='pie': args+=['-game']
    cats='ViewDistance AntiAliasing Shadow GlobalIllumination Reflection PostProcess Texture Effects Foliage Shading Landscape'.split()
    vals=[1,2,0,0,0,1,1,0,0,1,0] if low else [3,3,2,0,3,3,3,3,0,3,0]
    cmds=[f'sg.{k}Quality {v}' for k,v in zip(cats,vals)]
    cmds+=['r.Streaming.PoolSize 768','r.VSync 0','r.VolumetricFog 0','r.SSR.Quality '+('0' if low else '2'),
           'r.ScreenPercentage '+('85' if low else '100'),'t.MaxFPS '+('60' if mode in ('walk','route','pie','ecoroute') else '0')]
    if mode in ('shots','ecoshots','quick','film','inspect','stability','ecostability','detail'):
        (OUT/mode).mkdir(parents=True,exist_ok=True)
        args+=['-ArrivalCapture='+mode]
        if mode in ('film','stability','ecostability'): args+=['-benchmark','-fps=30']
        expect='capture'
    elif mode in ('route','pie','ecoroute'):
        args+=['-ArrivalRoute']
        if mode=='pie':
            cmds+=['Automation RunTests Arrival01.Path']
            args+=['-TestExit=Automation Test Queue Empty']
        expect='route'
    elif mode in ('bench','eco','before'):
        args+=['-ArrivalBench','-ArrivalPacing']
        expect='bench'
    elif mode!='walk': raise ValueError(mode)
    else: expect=''
    log=launch(mode,args+['-ExecCmds='+','.join(cmds)])
    if expect:
        lines=[s for s in log.splitlines() if 'ARRIVAL '+expect+' ' in s or 'ARRIVAL MISMATCH' in s]
        print('\n'.join(lines[-8:]),flush=True)
        assert 'ARRIVAL '+expect+' PASS' in log
    if mode=='pie': assert 'Result={Success}' in log
    if expect=='bench':
        shutil.copyfile(OUT/'Arrival.csv',LAB/(mode+'.csv'))
        with (LAB/(mode+'.csv')).open() as f: data=list(csv.DictReader(f))
        assert data and all((int(p['w']),int(p['h']))==(w,h) for p in data)
        for key in ('wall','gpu','draws','tex','vram'):
            v=sorted(float(p[key]) for p in data)
            print(key,'avg, p95, max',*[round(t,3) for t in [statistics.mean(v),v[int(.95*len(v))],v[-1]]])
if __name__=='__main__':
    guard()
    for step in sys.argv[1:]:
        if step=='prepare': restore(True); build(True)
        elif step=='deps': restore(False)
        elif step=='build': build()
        elif step in ('model','assemble','occlusion','clearance'): launch(step,[BLENDER,'-b','--factory-startup','--python-exit-code','1','-P',HERE/(step.title()+'.py'),'--','--source'])
        elif step in ('surfaces','layout','report','delivery'): launch(step,[sys.executable,'-B',HERE/(step.title()+'.py')])
        else: game(step)

"""Offline Transit workflow. Does not open the team project or write to its Content.
Use the art Python for generation. Playback requires only the engine's Python and UBT.
"""
from pathlib import Path
import subprocess, sys, shutil, os, json, hashlib, csv, filecmp, statistics, tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ART=ROOT/'ArtSource/Production/Transit'
LAB=ROOT/'Saved/Transit01'
if os.getenv('TRANSIT_LAB'):
    LAB=Path(os.environ['TRANSIT_LAB']).absolute()
DOC=ROOT/'docs/Production/Environment/Transit'
UE=Path(os.getenv('TRANSIT_ENGINE',str(Path.home()/'Epic Games/UE_5.9')))/'Engine'
APP=UE/'Binaries/Win64/UnrealEditor-Cmd.exe'
BLENDER=Path(os.getenv('TRANSIT_BLENDER','C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'))
PROJECT=LAB/'Transit01.uproject'
REL=Path('Content/SFV/Production/Chapter01/Transit')
MAP='/Game/SFV/Production/Chapter01/Transit/Maps/L_TransitTest'
USER=LAB/'User'
OUT=USER/'Saved'


def guard():
    assert LAB.resolve()==LAB and LAB.parent==ROOT/'Saved' and LAB.name.startswith('Transit01')
    assert all(q.resolve()==q for q in (PROJECT,LAB/'Content',USER,LAB/REL))
    if PROJECT.exists():
        assert json.loads(PROJECT.read_text())==json.loads((HERE/'Lab/Transit01.uproject').read_text())
    LAB.mkdir(parents=True,exist_ok=True)
    (LAB/'Content').mkdir(exist_ok=True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snapshot():
    source=ART/'Unreal59'/REL
    dest=LAB/REL
    stamp=LAB/'Restored.json'
    def digests(folder):
        return {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}
    saved=digests(source)
    manifest=json.loads((ART/'Manifest.json').read_text(encoding='utf8'))['files']
    prefix='Unreal59/'+REL.as_posix()+'/'
    expected={f[len(prefix):]:digest for f,digest in manifest.items() if f.startswith(prefix)}
    if not saved or saved!=expected: raise ValueError('Check Transit binary content and git lfs pull')
    for filename in ('Modules.json','Layout.json'):
        assert sha(ART/filename)==manifest[filename],filename
    assert 'Maps/L_TransitTest.umap' in saved,'Get Transit data with Git LFS first.'
    for rel in saved:
        if (source/rel).stat().st_size<260: raise ValueError('Missing LFS binary '+rel)
    local=digests(dest)
    if local!=saved:
        if local:
            if not stamp.is_file() or local!=json.loads(stamp.read_text()):
                raise RuntimeError('Modified lab detected. Use a new TRANSIT_LAB under Saved, starting with Transit01.')
            archive=Path(tempfile.mkdtemp(prefix='backup-',dir=LAB))
            assert dest.resolve()==LAB/REL
            dest.rename(archive/'Transit')
            print('Previous unmodified snapshot backed up to',archive)
        shutil.copytree(source,dest,dirs_exist_ok=True)
        assert digests(dest)==saved
    stamp.write_text(json.dumps(saved,indent=2))
    for rel in ('Modules.json','Layout.json'): shutil.copyfile(ART/rel,LAB/rel)
    print('Loaded',len(saved),'verified packages',flush=True)


def launch(name,args,env=None,watch=False):
    print(name,flush=True)
    log=LAB/(name+'.log')
    with log.open('wb') as f:
        p=subprocess.Popen([str(a) for a in args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,env=env)
        if watch:
            with (LAB/(name+'.gpu.csv')).open('w',newline='') as out:
                mon=subprocess.Popen(['nvidia-smi','--query-gpu=timestamp,name,pstate,clocks.gr,clocks.mem,utilization.gpu,power.draw,power.limit,memory.used,memory.total','--format=csv,nounits','-lms','500'],stdout=out,stderr=subprocess.STDOUT)
                try: p.wait()
                finally:
                    mon.terminate()
                    mon.wait()
        else: p.wait()
    raw=log.read_text(errors='replace')
    if p.returncode or 'Fatal error:' in raw or 'Error: Traceback' in raw:
        print('\n'.join(a[-710:] for a in raw.splitlines() if any(k in a for k in ['Error:','error C','Exception','Traceback','AssertionError','RuntimeError','fatal error']))[-3400:])
        print(raw[-1320:])
        raise RuntimeError(f'{p.returncode} in {log}')
    print('OK',log,flush=True)
    return raw


def build(conditional=False):
    dll=LAB/'Binaries/Win64/UnrealEditor-Transit01.dll'
    pairs=[(p,LAB/p.relative_to(HERE/'Lab')) for p in (HERE/'Lab').rglob('*') if p.is_file()]
    if conditional and dll.exists() and all(q.is_file() and q.stat().st_mtime<=dll.stat().st_mtime and filecmp.cmp(p,q,shallow=False) for p,q in pairs):
        return
    assert json.loads((UE/'Build/Build.version').read_text())['MinorVersion']==9
    shutil.copytree(HERE/'Lab',LAB,dirs_exist_ok=True)
    launch('ubt',[UE/'Build/BatchFiles/Build.bat','Transit01Editor','Win64','Development',
        '-Project='+str(PROJECT),'-gather','-WaitMutex','-MaxParallelActions=5'])


def game(mode):
    base=[APP,PROJECT,'-nop4','-nosound','-NoSplash','-NoLiveCoding','-dx11','-NoVSync','-NoLoadingScreen',
          '-NoSteam','-stdout','-FullStdOutLogOutput','-userdir='+str(USER),'-DDC=(ZenLocal(Sandbox=Transit01))']
    if mode!='walk': base+=['-unattended']
    if mode in ('import','materials','meshes','stage','verify','api','relink'):
        render=['-allowcommandletrendering','-RenderOffscreen','-asynctexturecompilation=0','-asyncstaticmeshcompilation=0'] if mode in ('verify','relink') else ['-nullrhi','-NoShaderCompile']
        launch(mode,base+render+['-run=pythonscript','-script='+str(HERE/'Import.py'),
                          '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities'],
               dict(os.environ,TRANSIT_STEP=mode))
        return
    low=mode.startswith('eco')
    res=(1280,720) if low or '720' in mode or mode in ('film','inspect') else (2560,1440)
    args=base+[MAP,'-windowed','-ResX='+str(res[0]),'-ResY='+str(res[1]),'-ForceRes','-NoPause','-NoScreenMessages']
    if low: args+=['-TransitEco']
    if mode!='pie': args+=['-game']
    if mode not in ['walk','window']: args+=['-RenderOffscreen']
    cats=['ViewDistance','AntiAliasing','Shadow','GlobalIllumination','Reflection','PostProcess','Texture','Effects','Foliage','Shading','Landscape']
    values=[1,2,0,0,0,1,1,0,0,1,0] if low else [3,3,2,0,3,3,3,3,0,3,0]
    cmds=[f'sg.{k}Quality {v}' for k,v in zip(cats,values)]
    cmds+=['r.Streaming.PoolSize 768','r.VSync 0','r.VolumetricFog 0','r.SSR.Quality '+('0' if low else '2'),
           'r.ScreenPercentage '+('85' if low else '100'),'t.MaxFPS '+('60' if mode in ('walk','limit','pie','pacing') else '0')]
    if mode in ('shots','ecoshots','inspect','ecoinspect','compare','film','grille'):
        (OUT/mode).mkdir(parents=True,exist_ok=True)
        args+=['-TransitCapture='+mode]
        if mode=='film': args+=['-benchmark','-fps=30']
        if mode=='grille': args+=['-benchmark','-fps=60']
    elif mode in ('route','pie','window','ecoroute'):
        args+=['-TransitRoute']
        if mode=='pie':
            cmds+=['Automation RunTests Transit01.Path']
            args+=['-TestExit=Automation Test Queue Empty']
    elif mode in ('long','bench','eco','limit','before','after','lod0','pacing'):
        args+=['-TransitBench']
        if mode in ('long','limit','pacing'): args+=['-TransitLong']
        if mode in ('pacing','bench'): args+=['-TransitPacing']
        if mode=='lod0': cmds+=['r.ForceLOD 0']
    elif mode!='walk': raise ValueError('Unknown step '+mode)
    args+=['-ExecCmds='+','.join(cmds)]
    watch='-TransitBench' in args
    log=launch(mode,args,watch=watch)
    if low: assert 'TRANSIT lite glass 2' in log
    if mode=='pie': assert 'Result={Success}' in log
    if '-TransitRoute' in args: assert 'TRANSIT route PASS' in log
    if any(str(a).startswith('-TransitCapture=') for a in args):
        assert 'TRANSIT capture PASS' in log
    if mode=='grille':
        launch('grille-check',[sys.executable,'-B',HERE/'Grille.py'])
    if watch:
        assert 'TRANSIT bench PASS' in log
        shutil.copyfile(OUT/'Transit.csv',LAB/(mode+'.csv'))
        with (LAB/(mode+'.csv')).open() as f: data=list(csv.DictReader(f))
        assert data and all((int(p['w']),int(p['h']))==res for p in data)
        for key in ('wall','gpu','draws','tex','nonstream','rss','vram'):
            v=sorted(float(p[key]) for p in data)
            print(key, 'mean, p95, p99, max',*[round(t,3) for t in [statistics.mean(v),v[int(.95*len(v))],v[int(.99*len(v))],v[-1]]])


if __name__=='__main__':
    guard()
    for step in sys.argv[1:]:
        if LAB!=ROOT/'Saved/Transit01' and step in ('surfaces','model','audit','layout','assemble','seams','plates','occlusion','delivery','report','catalog','movie'):
            raise ValueError('Use the primary art lab for generation. TRANSIT_LAB supports isolated playback and testing.')
        if step in ('prepare','restore'):
            snapshot()
            if step=='prepare': build(True)
        elif step=='build': build()
        elif step in ('model','audit','assemble','plates','source','seams','occlusion'):
            tool={'model':'Build','audit':'Audit','source':'Audit'}.get(step,step.title())
            launch(step,[BLENDER,'-b','--factory-startup','--python-exit-code','1','-P',
                         HERE/(tool+'.py'),'--']+(['--source'] if step=='source' else []))
        elif step in ('surfaces','layout','report','catalog','movie','delivery'):
            launch(step,[sys.executable,'-B',HERE/(step.title()+'.py')])
        else: game(step)

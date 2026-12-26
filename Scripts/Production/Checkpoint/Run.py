"""From the repo root, use Saved/SurfaceVenv/Scripts/python.exe -B Scripts/Production/Checkpoint/Run.py build props maps model import shots bench."""
import os, sys, subprocess, shutil, json, statistics, hashlib, tempfile, filecmp
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[2]
LAB = ROOT/'Saved/Post01'
ENGINE = Path(os.getenv('POST_ENGINE', str(Path.home()/'Epic Games/UE_5.9')))/'Engine'
BLENDER = Path(os.getenv('POST_BLENDER','C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'))
PROJECT = LAB/'Post01.uproject'
BIN = ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'


def fingerprint(folder):
    if folder.resolve()!=folder: raise RuntimeError('Unexpected path: '+str(folder))
    digest=hashlib.sha256()
    for f in sorted(folder.rglob('*')):
        if f.resolve()!=f: raise RuntimeError('Unexpected path: '+str(f))
        if f.is_file():
            digest.update(f.relative_to(folder).as_posix().encode())
            digest.update(hashlib.sha256(f.read_bytes()).digest())
    return digest.hexdigest()


def snapshot():
    source=ROOT/'ArtSource/Production/Checkpoint'
    saved=source/'Unreal59/Content/SFV/Post01'
    target=LAB/'Content/SFV/Post01'
    if any(f.stat().st_size<256 for f in saved.rglob('*.*')) or not (saved/'L_Post01.umap').exists():
        raise RuntimeError('Unresolved snapshot. Run git lfs pull in this branch.')
    if target.exists():
        local=fingerprint(target)
        if local==fingerprint(saved): return
        # Only migrate the unmodified 503b7a0 snapshot. Preserve hand-edited labs.
        if local!='f44ac926aedd17c5362dcf413012c7e1ec4cbd4f854fd57c87c24fd3b36fc398':
            raise RuntimeError('Custom Post01 content detected. Preserve Saved/Post01 and run from a clean worktree.')
        archive=Path(tempfile.mkdtemp(prefix='pre-fix-',dir=LAB))
        shutil.copytree(target,archive/'Post01')
        if (LAB/'Post01.json').exists(): shutil.copyfile(LAB/'Post01.json',archive/'Post01.json')
        print('Previous snapshot:', archive)
    shutil.copytree(saved,target,dirs_exist_ok=True)
    shutil.copyfile(source/'Post01.json',LAB/'Post01.json')
    if fingerprint(target)!=fingerprint(saved): raise RuntimeError('Incomplete Post01 snapshot')


def launch(name, args, env=None):
    print(name, flush=True)
    log = LAB/(name+'.log')
    with log.open('wb') as stream:
        code = subprocess.call(list(map(str,args)),cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,env=env)
    if code:
        print(log.read_text(errors='replace')[-3600:])
        raise RuntimeError(f'{code}: {log}')
    print('OK',log,flush=True)


def game(step):
    args=[BIN,PROJECT,'-nop4','-unattended','-nosound','-NoLiveCoding','-NoSplash','-NoVerifyGC',
          '-dx11','-NoVSync','-NoScreenMessages','-NoLoadingScreen','-NoSteam','-stdout','-FullStdOutLogOutput',
          '-userdir='+str(LAB/'User'),'-DDC=(ZenLocal(Sandbox=SFVPost01))']
    if step in ('import','stage','verify'):
        env=dict(os.environ,SFV_POST_STEP=step)
        launch(step,args+['-run=pythonscript','-script='+str(SRC/'Stage.py'),'-nullrhi','-NoShaderCompile',
                          '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities'],env)
        return
    low=step in ('eco','eco1440','eco_shots')
    resolution=(1280,720) if step in ('eco','eco_shots','inspect720','route720','film') else (2560,1440)
    args.insert(2, '/Engine/Maps/Entry' if step=='warmup' else '/Game/SFV/Post01/L_Post01')
    args += ['-game','-windowed','-ResX='+str(resolution[0]),'-ResY='+str(resolution[1]),'-ForceRes','-NoSound','-NoPause','-unfocusedvolume=0']
    groups=['ViewDistance','AntiAliasing','Shadow','GlobalIllumination','Reflection','PostProcess',
            'Texture','Effects','Foliage','Shading','Landscape']
    settings=[1,2,1,0,1,2,1,0,0,1,0] if low else [2,2,2,0,2,2,2,2,0,2,0]
    commands=[f'sg.{k}Quality {v}' for k,v in zip(groups,settings)]
    commands+=['t.MaxFPS '+('60' if step in ('walk','limit') else '0'),'r.ScreenPercentage 100','r.VSync 0',
               'r.SSR.Quality '+('0' if low else '2'),'r.VolumetricFog 0','r.Streaming.PoolSize 768']
    if step in ('sync','sync_short'): commands.append('r.FinishCurrentFrame 1')
    args.append('-ExecCmds='+','.join(commands))
    if step not in ('walk','window'): args+=['-RenderOffscreen']
    if step in ('route','route720','window','baseline'):
        args+=['-PostRoute']
    if step in ('inspect','inspect720'):
        (LAB/'User/Saved/Inspect').mkdir(parents=True,exist_ok=True)
        args+=['-PostInspect']
    if step=='keys':
        args+=['-PostKeys','-benchmark','-fps=60']
    if step=='film':
        (LAB/'User/Saved/Walk').mkdir(parents=True,exist_ok=True)
        args+=['-PostFilm','-benchmark','-fps=30']
    if step=='pie':
        args.remove('-game')
        args=[a for a in args if not str(a).startswith('-ExecCmds=')]
        args+=['-PostRoute','-ExecCmds=Automation RunTests Post01.Walk','-TestExit=Automation Test Queue Empty']
    if step=='travel': args+=['-PostWalkTest']
    if step=='warmup':
        args+=['-PostBench']
    if step in ('shots','eco_shots'):
        (LAB/'User/Saved/Shots').mkdir(parents=True,exist_ok=True)
        args+=['-PostShots']
    if step in ('bench','eco','eco1440','long','sync','sync_short','limit'):
        args+=['-PostBench']
    if step in ('long','sync','limit'): args+=['-PostLong']
    launch(step,args)
    if step=='keys':
        assert 'POST controls PASS' in (LAB/'keys.log').read_text(errors='replace')
    if step=='pie':
        assert 'Result={Success}' in (LAB/'pie.log').read_text(errors='replace')
    if step in ('route','route720','window','pie'):
        assert 'POST route PASS' in (LAB/(step+'.log')).read_text(errors='replace')
    if step=='travel': assert 'POST walking result PASS' in (LAB/'travel.log').read_text(errors='replace')
    if step in ('bench','eco','eco1440','long','sync','sync_short','limit'):
        import csv
        data=list(csv.DictReader((LAB/'User/Saved/Post.csv').open()))
        assert len(data)>0 and all((int(r['width']),int(r['height']))==resolution for r in data)
        shutil.copyfile(LAB/'User/Saved/Post.csv',LAB/(step+'.csv'))
        for k in ['wall_ms','game_ms','render_ms','gpu_ms','draws','primitives']:
            v=sorted(float(r[k]) for r in data)
            print(k, 'mean, p50, p95, p99, max:',*[round(i,3) for i in (statistics.mean(v),statistics.median(v),v[int(.95*len(v))],v[int(.99*len(v))],v[-1])])


if __name__=='__main__':
    assert LAB.resolve()==LAB and (LAB/'Content').resolve()==LAB/'Content'
    if PROJECT.exists():
        assert json.loads(PROJECT.read_text())==json.loads((SRC/'Lab/Post01.uproject').read_text())
    LAB.mkdir(parents=True, exist_ok=True)
    (LAB/'Content').mkdir(exist_ok=True)
    for step in sys.argv[1:]:
        if step in ('restore','prepare'):
            snapshot()
            if step=='restore': continue
            binary=LAB/'Binaries/Win64/UnrealEditor-Post01.dll'
            pairs=[(p,LAB/p.relative_to(SRC/'Lab')) for p in (SRC/'Lab').rglob('*') if p.is_file()]
            if binary.exists() and all(q.exists() and filecmp.cmp(p,q,shallow=False)
                                       and q.stat().st_mtime<=binary.stat().st_mtime for p,q in pairs):
                continue
            step='build'
        if step=='build':
            shutil.copytree(SRC/'Lab',LAB,dirs_exist_ok=True)
            launch(step,[ENGINE/'Build/BatchFiles/Build.bat','Post01Editor','Win64','Development',
                         '-Project='+str(PROJECT),'-gather','-WaitMutex','-MaxParallelActions=5'])
        elif step in ('props','maps'):
            launch(step,[sys.executable,'-B',SRC/(step.title()+'.py')])
        elif step in ('model','readback'):
            launch(step,[BLENDER,'--background','--factory-startup','--python-exit-code','1','--python',
                         SRC/('Model.py' if step=='model' else 'Readback.py')])
        elif step in ('keys','film','inspect','inspect720','baseline','route','route720','window','pie','warmup','import','stage','shots','bench','walk','verify','eco','eco1440','eco_shots','long','travel','sync','sync_short','limit'):
            game(step)
        else:
            raise ValueError(step)

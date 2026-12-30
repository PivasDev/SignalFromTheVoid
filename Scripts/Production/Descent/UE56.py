"""Run a chapter editor script with the installed UE 5.6.1 and an isolated log."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'Saved/Descent56'
MAP = '/Game/SFV/Production/Chapter01/L_Descent'


def engine():
    home = os.environ.get('UE_ROOT')
    if not home:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\EpicGames\Unreal Engine\5.6') as key:
                home = winreg.QueryValueEx(key, 'InstalledDirectory')[0]
        except OSError:
            home = r'C:\Program Files\Epic Games\UE_5.6'
    for root in (Path(home), Path.home() / 'Epic Games/UE_5.6'):
        version = root / 'Engine/Build/Build.version'
        if version.exists():
            meta = json.loads(version.read_text(encoding='utf-8-sig'))
            if tuple(meta[k] for k in ('MajorVersion', 'MinorVersion', 'PatchVersion', 'Changelist')) != (5, 6, 1, 44394996):
                raise ValueError('Expected UE 5.6.1 CL 44394996')
            return root / 'Engine'
    raise FileNotFoundError('Set UE_ROOT to your UE 5.6.1 folder')


def run(script, step, *, pie=False, extra=(), timeout=900):
    if not re.fullmatch(r'[A-Za-z0-9_]+', script) or not re.fullmatch(r'[-A-Za-z0-9_]+', step):
        raise ValueError('Invalid script or step')
    path = HERE / (script + '.py')
    if not path.exists():
        raise FileNotFoundError(path)
    OUT.mkdir(exist_ok=True, parents=True)
    name = script + '-' + step
    log = OUT / (name + '.log')
    cmd = [engine() / 'Binaries/Win64/UnrealEditor-Cmd.exe', ROOT / 'SignalFromTheVoid.uproject',
           MAP if pie else '/Engine/Maps/Entry', '-unattended', '-nop4', '-NoLiveCoding', '-nosound',
           '-nosplash', '-NoScreenMessages', '-ddc=InstalledNoZenLocalFallback', '-NoAnalytics',
           '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities', '-abslog=' + str(log),
           '-stdout', '-FullStdOutLogOutput', '-UserDir=' + str(OUT / 'User')]
    if pie:
        cmd.extend(['-dx11', '-RenderOffscreen', '-NoVSync', '-ForceRes', '-ResX=1920', '-ResY=1080',
                    '-UseFixedTimeStep', '-FPS=30', '-culture=en', '-ExecutePythonScript=' + str(path)])
    else:
        cmd.extend(['-nullrhi', '-NoShaderCompile', '-run=pythonscript', '-script=' + str(path)])
    cmd.extend(extra)
    with (OUT / (name + '.console.txt')).open('wb') as console:
        result = subprocess.run(cmd, cwd=ROOT, env=dict(os.environ, SFV_DESCENT_STEP=step),
                                stdout=console, stderr=subprocess.STDOUT, timeout=timeout)
    text = log.read_text(encoding='utf8', errors='replace')
    errors = re.findall(r'(?im)^.*(?:\bError:|Fatal error|Ensure condition failed|Failed to compile Material|Traceback \(most recent).*$',
                        text)
    lines = [line for line in text.splitlines() if 'SFV56 ' in line or 'SFV_ANCHORS' in line or 'Log file closed' in line]
    print('\n'.join(lines[-15:]))
    if result.returncode or errors or 'Log file closed' not in text or not any('PASS' in line for line in lines):
        print('\n'.join(errors[-18:]))
        sys.exit(f'{name} failed ({result.returncode}), see Saved/Descent56/{log.name}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('script', help='Python module name in Scripts/Production/Descent')
    parser.add_argument('step', nargs='?', default='check')
    parser.add_argument('--pie', action='store_true')
    args = parser.parse_args()
    run(args.script, args.step, pie=args.pie)

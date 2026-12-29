"""Reproduce the G03 input issue on an isolated local copy of a clean core tree."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

APP = 'SignalFromTheVoid'
PROBE = 'RTXInputProbeV2.cpp'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def prepare(core, folder):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=core)

    require(not folder.exists() and not folder.is_relative_to(core)
            and not folder.is_relative_to(Path(__file__).resolve().parents[4]),
            'Choose a new disposable directory outside both trees')
    require(Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve() == core
            and not git('status', '--porcelain'), 'Expected a clean checkout of production-core')
    revision = git('rev-parse', 'HEAD').decode().strip()
    print('Core', revision, flush=True)
    names = git('ls-files', '-z', '--', 'Config', 'Content', 'Source', 'Scripts',
                APP + '.uproject').decode().split('\0')[:-1]
    require('Source/SignalFromTheVoid/Private/Production/Tests/SFVLabTest.cpp' in names,
            'No G02 Lab in core tree')
    folder.mkdir()
    for name in names:
        src = core / name
        dst = folder / name
        require(src.resolve() == src and src.is_file() and src.is_relative_to(core)
                and dst.resolve() == dst and dst.is_relative_to(folder), 'Invalid project file')
        with src.open('rb') as stream:
            require(not stream.read(64).startswith(b'version https://git-lfs.'), f'Hydrate LFS: {name}')
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dst)
        require(dst.read_bytes() == src.read_bytes(), name)
    probe = folder / 'Source/SignalFromTheVoid/Private/Production/Tests' / PROBE
    with probe.open('xb') as data:
        data.write(Path(__file__).with_name(PROBE).read_bytes())
    print('Copied', len(names), 'tracked files + standalone test', flush=True)
    (folder / 'CoreSHA.txt').write_text(revision + '\n', encoding='ascii')


def run(folder, editor, cap, disable):
    tag = f"Probe{cap}{'No' if disable else 'Auto'}"
    profile = folder / 'Saved/Probe' / tag
    profile.mkdir(parents=True)
    log = profile / 'Run.log'
    cmd = f't.MaxFPS {cap},'
    if disable:
        cmd += 'Input.AutoReconcilePressedEventsOnFirstRepeat 0,'
    cmd += 'Automation RunTests SFV.RTX.InputProbeV2;SoftQuit'
    args = [editor, folder / (APP + '.uproject'), '/Engine/Maps/Entry?game=/Script/SignalFromTheVoid.SFVLabMode',
            '-game', '-NullRHI', '-SFVLabQA', '-unattended', '-nosound', '-NoLiveCoding', '-nop4', '-NoSplash',
            '-UserDir=' + str(profile), '-abslog=' + str(log), '-SFVRunId=' + tag,
            '-LogCmds=LogPlayerInput VeryVerbose', '-ExecCmds=' + cmd]
    print(tag, log, flush=True)
    with (profile / 'Console.txt').open('xb') as output:
        subprocess.run(args, cwd=folder, stdout=output, stderr=subprocess.STDOUT, timeout=300, check=True)
    text = log.read_text(encoding='utf-8-sig', errors='replace')
    require('Log file closed,' in text and 'Fatal error' not in text and '=== Handled ensure: ===' not in text
            and re.findall(r'LogTemp: Display: RTX_PROBE BEGIN .*?reconcile=(\d+)', text) == [str(int(not disable))]
            and re.findall(r'Test Started\. Name=\{[^}]+\} Path=\{([^}]+)\}', text) == ['SFV.RTX.InputProbeV2'],
            f'Engine or input mismatch: {log}')
    results = re.findall(r'LogTemp: Display: RTX_PROBE COMPLETE steps=102 failures=(\d+)', text)
    failed = re.findall(r'LogTemp: Display: RTX_PROBE CHECK trial=(\S+) pass=0 ', text)
    require(results == [str(len(failed))] and re.findall(r'TEST COMPLETE\. EXIT CODE: (-?\d+)', text)
            == ['-1' if failed else '0'], f'Incomplete trial: {log}')
    print(tag, 'FAIL ' + ' '.join(failed) if failed else 'PASS', flush=True)
    return bool(failed)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('core', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--matrix', action='store_true', help='30/60/120 with default and diagnostic override')
    args = parser.parse_args()
    engine = Path(os.environ['UE_ROOT']) / 'Engine'
    version = json.loads((engine / 'Build/Build.version').read_text())
    require([version[k] for k in ('MajorVersion', 'MinorVersion', 'PatchVersion', 'Changelist')]
            == [5, 6, 1, 44394996], 'Expected UE 5.6.1 CL 44394996')
    folder = args.destination.absolute()
    require(folder.resolve() == folder, 'Destination must be local and direct')
    prepare(args.core.resolve(), folder)
    with (folder / 'Build.txt').open('xb') as output:
        subprocess.run([folder / 'Scripts/UE.bat', 'build'], cwd=folder, timeout=1200,
                       stdout=output, stderr=subprocess.STDOUT, check=True)
    editor = engine / 'Binaries/Win64/UnrealEditor-Cmd.exe'
    cases = [(cap, off) for cap in (60, 30, 120) for off in (False, True)] if args.matrix else [(60, False)]
    count = sum(run(folder, editor, *case) for case in cases)
    print(f'{count} of {len(cases)} runs failed', flush=True)
    return int(count > 0)


if __name__ == '__main__':
    raise SystemExit(main())

"""Run a single native 5.6.1 QA fixture in Saved. No dependency on a 5.9 project."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = ROOT / 'Saved/Post56'
LOGS = ROOT / 'Saved/ProductionChecks/R03'
TEMPLATE = HERE / 'Lab'
OPTIONS = {'Original': [], 'Frame': ['--seal-windows'], 'Sealed': ['--seal-windows', '--seal-doors']}
STEPS = ('source', 'build', 'import', 'verify', 'game', 'pie', 'dx11', 'check', 'receive', 'freeze')
DELIVERY = ROOT / 'ArtSource/Production/Checkpoint/Unreal56'
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import Delivery56


def require(test, detail):
    if not test:
        raise RuntimeError(detail)


def local(path):
    require(path.is_relative_to(ROOT) and path.resolve() == path, f'Expected a local path: {path}')
    return path


def command(args, output, env=None, timeout=1200):
    print(output, flush=True)
    with output.open('xb') as stream:
        result = subprocess.run([str(x) for x in args], cwd=ROOT, env=env, timeout=timeout,
                                stdout=stream, stderr=subprocess.STDOUT, check=False)
    require(result.returncode == 0, f'{args[0].name} exited {result.returncode}, see {output}')


def source(label, run, blender):
    folder = local(BASE / label)
    scripts = ['Readback56', 'CheckPassage56']
    if not folder.exists():
        scripts.insert(0, 'Export56')
    for script in scripts:
        args = [blender, '--background', '--factory-startup', '--disable-autoexec',
                '--python-exit-code', '1', '--python', HERE.parent / (script + '.py'),
                '--', '--output', label] + OPTIONS[label]
        command(args, run / (script + '.txt'))
    report = (run / 'CheckPassage56.txt').read_text(encoding='utf-8', errors='replace')
    require('PASS UCX geometry only ' + label in report, 'Incomplete Blender run')
    target = local(BASE / 'Contact56/T_PostContact.png')
    if not target.exists():
        baked = local(DELIVERY / Delivery56.CONTACT)
        if baked.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            require(hashlib.sha256(baked.read_bytes()).hexdigest() == Delivery56.CONTACT_SHA,
                    'Missing or invalid T_PostContact.png. Hydrate LFS or regenerate in a source checkout.')
            shutil.copyfile(baked, target)
        else:
            command([blender, '--background', '--factory-startup', '--disable-autoexec',
                     '--python-exit-code', '1', '--python', HERE / 'Bake56.py'], run / 'Bake56.txt')


def receive(lab):
    """Populate only a new local QA project. Engine verify still needs to read it back."""
    require(local(lab / 'Saved/Build56.txt').read_text() == built(lab), 'Build a fresh lab first')
    require(all(not local(lab / p).exists() for p in ('Content/SFV', 'Import', 'Saved/Expected56.json',
            'Saved/import.json', 'Saved/verify.json')), 'Receive requires a fresh lab')
    hashes = Delivery56.check(local(DELIVERY))
    # Blender FBX timestamps may differ. The source step checks geometry independently.
    inputs = []
    for rel in hashes:
        path = Path(rel)
        if path.suffix != '.uasset' or not path.stem.startswith(('SM_', 'T_')):
            continue
        name = ('FBX/' + path.stem + '.fbx' if path.stem.startswith('SM_')
                else 'Textures/' + path.stem + '.png')
        src = BASE / ('Contact56/T_PostContact.png' if path.stem == 'T_PostContact' else 'Sealed/' + name)
        require(local(src).is_file(), 'Run source with the Sealed variant first')
        inputs.append((src, 'Import/' + name))
    require(len(inputs) == 55, 'Missing import sources')
    files = inputs + [(DELIVERY / p, p) for p in hashes if p.startswith('Content/')]
    files.append((DELIVERY / 'Readback.json', 'Saved/Expected56.json'))
    for src, name in files:
        dest = local(lab / name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with local(src).open('rb') as stream, dest.open('xb') as copy:
            shutil.copyfileobj(stream, copy)
        if name.startswith('Content/'):
            require(hashlib.sha256(dest.read_bytes()).hexdigest() == hashes[name], name)


def freeze(lab):
    """Create the Sealed delivery exactly once after a successful local import and three runs."""
    require(local(lab / 'Saved/Build56.txt').read_text() == built(lab), 'Stale lab build')
    require(local(lab / 'Saved/import.json').is_file(), 'Freeze only a local import')
    signature = verified(lab)
    for step in ('Verified', 'game', 'pie', 'dx11'):
        require(local(lab / f'Saved/{step}56.txt').read_text() == signature, f'Repeat {step}')
    require(Delivery56.freeze(lab, local(DELIVERY)) == Delivery56.check(DELIVERY), 'Copy mismatch')


def template_files():
    for path in TEMPLATE.rglob('*'):
        if local(path).is_file():
            require(path.suffix in {'.ini', '.uproject', '.cs', '.h', '.cpp'}, path)
            yield path.relative_to(TEMPLATE)


def fingerprint(paths):
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(local(path).relative_to(ROOT).as_posix().encode())
        with path.open('rb') as stream:
            digest.update(hashlib.file_digest(stream, 'sha256').digest())
    return digest.hexdigest()


def built(lab):
    # UE can append local project settings after its first launch. Never export them.
    files = [rel for rel in template_files() if rel.suffix != '.ini']
    for rel in files:
        require(local(lab / rel).read_bytes() == (TEMPLATE / rel).read_bytes(), f'Stale {rel}')
    return fingerprint([lab / f for f in files] + [lab / 'Binaries/Win64/UnrealEditor-Post56.dll'])


def verified(lab):
    # A verify.json from an older import must not be enough for a later game-only invocation.
    packages = [p for p in (lab / 'Content/SFV').rglob('*') if p.is_file()]
    require(len(packages) == 74, 'Expected exactly 74 QA packages')
    return fingerprint(packages + [lab / 'Saved/verify.json', HERE / 'Stage56.py', HERE / 'Run56.py',
                                   lab / 'Config/DefaultEngine.ini', lab / 'Saved/Build56.txt'])


def build(engine, lab, run):
    project = lab / 'Post56.uproject'
    if not lab.exists():
        for rel in template_files():
            (lab / rel).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(TEMPLATE / rel, lab / rel)
        (lab / 'Content').mkdir()
    for rel in template_files():
        require(local(lab / rel).read_bytes() == (TEMPLATE / rel).read_bytes(),
                f'Changed template: {rel}. Keep the existing folder and use a fresh --lab.')
    require(not (lab / 'Plugins').exists(), 'Unexpected plugins in QA copy')
    for path in (lab / 'Binaries', lab / 'Intermediate', lab / 'Saved', lab / 'Content'):
        local(path)
    log = run / 'Build.txt'
    command([engine / 'Build/BatchFiles/Build.bat', 'Post56Editor', 'Win64', 'Development',
             f'-Project={project}', '-WaitMutex', '-MaxParallelActions=2'], log)
    require((lab / 'Binaries/Win64/UnrealEditor-Post56.dll').is_file(), log)
    record = local(lab / 'Saved/Build56.txt')
    record.parent.mkdir(exist_ok=True)
    record.write_text(built(lab), encoding='ascii')


def require_once(text, pattern):
    matches = re.findall(pattern, text, re.MULTILINE)
    require(len(matches) == 1, f'Expected one {pattern}, found {len(matches)}')
    return matches[0]


XYZ = r'X=(-?\d+\.\d+) Y=(-?\d+\.\d+) Z=(-?\d+\.\d+)'


def tray_rays(eye):
    for x in (900, 1100):
        for dx, y, z in ((0, -272, 104), (-40, -285, 104), (40, -294, 107), (0, -298, 115)):
            yield (x + dx, -150, eye), (x, y, z)
    yield (1115, -150, eye), (1115, -274, 104.5)


def edge_rays():
    """Reference segments and expected Y face, in the same order as the map audit."""
    for x in (900, 1100):
        for dx in (-69.5, -65, 0, 65, 69.5):
            for z in (102.5, 104, 165, 236, 239.5):
                a, b = (x + dx, 0, z), (x + dx, -350, z)
                yield a, b, -299.5
                yield b, a, -300.5
    for x, sign, faces in ((1300, -1, (-304, -310)), (1100, 1, (297, 303))):
        for start, end, face in ((200, 370, faces[0]), (370, 200, faces[1])):
            for dx, z1, z2 in ((-59.75, 165, 130), (59.75, 165, 130), (0, .5, .5), (0, 219.5, 219.5)):
                yield (x + dx, sign * start, z1), (x + dx, sign * end, z2), face
    for x in (900, 1100):
        for dx in (-65, 0, 65):
            near = x + dx - (-32 if dx < 0 else 32)
            far = 2 * (x + dx) - near
            yield (near, -220, 165), (far, -380, 130), -299.5
            yield (far, -380, 165), (near, -220, 130), -300.5
    for a, b in tray_rays(165):
        yield a, b, None


def check_g03(text, expected):
    # Repeat each edge trace with only its intended wall actor excluded.
    ignored = re.findall(r'LogTemp: Display: POST56 g03Ignore=(\d+) PASS (\w+) owner=(\w+) '
                         r'actor=(\S+) original=(\w+) repeat=clear$', text, re.MULTILINE)
    require(len(ignored) == 128 == text.count('LogTemp: Display: POST56 g03Ignore='), 'G03 controls')
    actors = {}
    for (index, group, owner, actor, original), (ref, _, kind, mesh, hit) in zip(ignored, expected):
        require((index, group, owner, original) == (ref, kind, mesh, hit), f'G03 control {ref}')
        require(actor != 'None' and actors.setdefault(owner, actor) == actor, f'Wrong actor for {owner}')
    require(len(set(actors.values())) == 2, 'Shared owner for windows and doors')

    # G03 has the same 34 cm radius in both poses, with different base-to-eye offsets.
    queries = []
    for hh, eye in ((88, 162.15), (56, 102.15)):
        for y in (-20, 0, 20):
            for x1, x2 in ((660, 1780), (1780, 660)):
                for channel, z in (('Pawn', hh + 2.15), ('Visibility', eye)):
                    queries.append(('axis', channel, hh, (x1, y, z), (x2, y, z)))
    for hh, eye in ((88, 162.15), (56, 102.15)):
        queries.extend(('tray', 'Visibility', hh, a, b) for a, b in tray_rays(eye))
    lines = re.findall(r'LogTemp: Display: POST56 g03Probe=(\d+) PASS (\w+) (\w+) HH(\d+) '
                       + XYZ + ' -> ' + XYZ + r' actual=clear$', text, re.MULTILINE)
    require(len(lines) == len(queries) == text.count('LogTemp: Display: POST56 g03Probe='), 'G03 probes')
    for index, (line, (group, channel, hh, a, b)) in enumerate(zip(lines, queries), 1):
        require(line[:4] == (str(index), group, channel, str(hh)) and
                all(abs(float(v) - ref) <= .05 for v, ref in zip(line[4:], a + b)), f'G03 probe {index}')
    require_once(text, r'LogTemp: Display: POST56 g03 ignored=128 axis=24 tray=18 errors=0$')


def check_meshes(text, label):
    expected = {
        'SM_Fabric': (1100, 0, -14, 28, 0),
        'SM_Returns': (1226, -163, -12, 21, 7.5 if label == 'Original' else 0),
        'SM_Portals': (1100, 0, 0, 14, 0 if label == 'Sealed' else 1),
        'SM_Sash': (1000, -286, 56.6, 2, 0),
        'SM_Windows': (1000, -300, 108, 0, 0),
    }
    prefix = 'LogTemp: Display: POST56 mesh='
    rows = re.findall(prefix + r'(\w+) at=' + XYZ +
                      r' hulls=(\d+) max_delta=(\d+\.\d+)cm profile=(\w+)$', text, re.MULTILINE)
    require(len(rows) == text.count(prefix) == len(expected)
            and {r[0] for r in rows} == set(expected), 'Bad mesh roster')
    for name, x, y, z, count, delta, profile in rows:
        a, b, c, hulls, error = expected[name]
        require(int(count) == hulls and profile == ('BlockAll' if hulls else 'NoCollision')
                and all(abs(float(v) - ref) < .01
                        for v, ref in zip((x, y, z, delta), (a, b, c, error))), f'Invalid mesh: {name}')


def check_queries(text, label):
    check_meshes(text, label)
    # The controls must fail at the original gaps, not on a different wall.
    hulls = set()
    misses = set()
    if label in ('Frame', 'Original'):
        hulls.update(('UCX_SM_Portals_09', 'UCX_SM_Portals_13'))
        misses.update(range(587, 603))
    if label == 'Original':
        hulls.update(('UCX_SM_Returns_09', 'UCX_SM_Returns_10'))
        # At X = 900/1100, Z = 165 even the small pane blocks both rays.
        misses.update(set(range(487, 587)) - {511, 512, 561, 562})
        misses.update(set(range(603, 615)) - {605, 606, 611, 612})
    failed = re.findall(r'LogTemp: Display: POST56 FAIL (\S+)', text)
    require(sorted(failed) == sorted(hulls), f'Unexpected failed checks: {failed}')
    expected = []
    for first, end, group, mesh in ((487, 587, 'glass', 'SM_Returns'),
                                     (587, 603, 'leafEdge', 'SM_Portals'),
                                     (603, 615, 'glassAngle', 'SM_Returns'),
                                     (615, 624, 'tray', 'clear')):
        for index in range(first, end):
            missed = index in misses
            expected.append((str(index), 'FAIL' if missed else 'PASS', group,
                             mesh, 'clear' if missed else mesh))
    actual = re.findall(r'LogTemp: Display: POST56 point=(\d+) (PASS|FAIL) (\w+) Visibility HH0 '
                        + XYZ + ' -> ' + XYZ + r' expected=(\w+) actual=(\w+) centre=' + XYZ + '$',
                        text, re.MULTILINE)
    refs = list(edge_rays())
    require(len(actual) == len(expected) == len(refs) == text.count('LogTemp: Display: POST56 point='),
            f'Expected 137 detailed queries, got {len(actual)}')
    for line, reference, (a, b, face) in zip(actual, expected, refs):
        require(line[:3] + line[9:11] == reference, f'Query mismatch: {line} vs {reference}')
        centre = (0, 0, 0)
        if reference[-1] != 'clear':
            t = (face - a[1]) / (b[1] - a[1])
            centre = tuple(first + t * (last - first) for first, last in zip(a, b))
        require(all(abs(float(v) - ref) < .02 for v, ref in zip(line[3:9] + line[11:], a + b + centre)),
                f'Point or centre mismatch: {line[0]}')
    check_g03(text, expected)


def errors_in(text):
    return [match.strip() for match in re.findall(r'\b(Log\w+: (?:Error|Fatal): .*)$', text, re.MULTILINE)]


def check_automation(text, label, step):
    version = require_once(text, r'^LogInit: Engine Version: (.*)$')
    require(version == '5.6.1-44394996+++UE5+Release-5.6', 'Wrong engine version')
    mode = 'PIE' if step == 'pie' else 'Game'
    flags = require_once(text, r'^LogInit: Command Line: (.*)$').lower().split()
    require(('-game' in flags) == (step != 'pie') and ('-nullrhi' in flags) == (step != 'dx11')
            and ('-dx11' in flags) == (step == 'dx11')
            and ('-renderoffscreen' in flags) == (step == 'dx11')
            and ('-post56screens' in flags) == (step == 'dx11'), 'Wrong RHI, capture or game mode')
    check_queries(text, label)
    # Original and Frame are deliberately failing controls. A failure outside
    # the known edge cases, including a missing group, still rejects the run.
    readback, glass, doors, angles = {
        'Original': (4, 96, 16, 8), 'Frame': (2, 0, 16, 0), 'Sealed': (0, 0, 0, 0)
    }[label]
    errors = readback + glass + doors + angles
    require_once(text, r'LogAutomationCommandLine: Display: Found 1 automation tests based on')
    tests = re.findall(r'Test Started\. Name=\{[^}]+\} Path=\{([^}]+)\}', text)
    require(tests == ['Post56.' + mode], tests)
    require_once(text, f'LogTemp: Display: POST56 readback meshes=5 UCX=65 errors={readback}$')
    groups = [('passage', 138, 0), ('floor', 348, 0), ('glass', 100, glass),
              ('leafEdge', 16, doors), ('glassAngle', 12, angles), ('tray', 9, 0)]
    for group, probes, failed in groups:
        require_once(text, f'LogTemp: Display: POST56 {group} probes={probes} errors={failed}$')
    for leg, x in enumerate((660, 1780, 660), 1):
        pos = require_once(text, f'LogTemp: Display: POST56 leg={leg} target={x} pos='
                           + XYZ + ' grounded=1 PASS$')
        require(abs(float(pos[0]) - x) <= 12 and abs(float(pos[1])) <= 1 and
                abs(float(pos[2]) - 90) < 3.5, f'Unexpected leg {leg} position: {pos}')
    status = 'FAIL' if errors else 'PASS'
    result = 'Fail' if errors else 'Success'
    code = '-1' if errors else '0'
    summary = f'POST56 {mode} {status} errors={errors} probes=623 legs=3'
    require_once(text, 'LogTemp: Display: ' + summary + '$')
    unexpected = errors_in(text)
    if errors:
        require(len(unexpected) == 2 and unexpected[0] == (
            'LogAutomationController: Error: Test Completed. Result={Fail} Name={Game} Path={Post56.Game}')
            and re.fullmatch(r'LogAutomationController: Error: ' + summary
                             + r' \[.*Post56Audit.cpp\(\d+\)\]', unexpected[1]), unexpected)
    else:
        require(not unexpected, unexpected)
    ends = re.findall(r'Test Completed\. Result=\{(\w+)\} Name=\{[^}]+\} Path=\{([^}]+)\}', text)
    require(ends == [(result, 'Post56.' + mode)], ends)
    require(require_once(text, r'TEST COMPLETE\. EXIT CODE: (-?\d+)') == code, 'Automation exit')
    require_once(text, r'Automation Test Queue Empty 1 tests performed\.')
    require_once(text, 'Log file closed,')
    require(text.index('Test Started.') < text.index(summary) < text.index('Test Completed.')
            < text.index('TEST COMPLETE.') < text.index('Automation Test Queue Empty')
            < text.index('Log file closed,'), 'Incomplete or reordered log')
    if step == 'pie':
        require(re.search(r'UEDPIE_\d+_L_Post56\b', text), 'Missing PIE world')
    if step == 'dx11':
        require('LogD3D11RHI: Chosen D3D11 Adapter:' in text and
                'LogRHI: RHI D3D11 with Feature Level SM5 is supported and will be used.' in text,
                'Missing D3D11 SM5 evidence')
    print('Expected negative control:' if errors else 'Verified:', summary, flush=True)


def check_captures(text, run):
    names = ['Post56_01_Entry.png', 'Post56_02_Passage.png', 'Post56_03_FarPortal.png', 'Post56_04_Trays.png']
    captures = sorted(run.rglob('Post56_*.png'))
    require([p.name for p in captures] == names, 'Missing or unexpected DX11 screenshot')
    hashes = set()
    for path in captures:
        png = local(path).read_bytes()
        require(png[:8] == b'\x89PNG\r\n\x1a\n' and png[16:24] == b'\x00\x00\x05\x00\x00\x00\x02\xd0',
                f'Expected a 1280x720 PNG: {path.name}')
        require_once(text, r'POST56 screen=.*?' + re.escape(path.name) + f' bytes={len(png)}$')
        hashes.add(hashlib.sha256(png).digest())
    require(len(hashes) == 4, 'Duplicate screenshots')


def editor(engine, lab, label, step, run):
    project = local(lab / 'Post56.uproject')
    require(project.read_bytes() == (TEMPLATE / project.name).read_bytes(), 'Wrong project template')
    require(not (lab / 'Plugins').exists(), 'Unexpected plugins in QA copy')
    require(not os.environ.get('UE-CmdLineArgs'), 'Inherited UE-CmdLineArgs')
    require(local(lab / 'Saved/Build56.txt').read_text() == built(lab), 'Rebuild in a fresh --lab')
    receipt = local(lab / 'Saved/Verified56.txt')
    log = run / 'Run.log'
    args = [engine / 'Binaries/Win64/UnrealEditor-Cmd.exe', project]
    env = os.environ.copy()
    asset_step = step in ('import', 'verify')
    if asset_step:
        env.update(POST56_LAB=lab.name, POST56_EXPORT=label, POST56_STEP=step)
        args.extend(['/Engine/Maps/Entry', '-run=pythonscript', '-script=' + str(HERE / 'Stage56.py'),
                     '-NullRHI', '-NoShaderCompile', '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities'])
    else:
        require(label == 'Sealed' or step == 'game', 'Only use game for negative controls')
        require(receipt.is_file() and receipt.read_text() == verified(lab),
                'Packages or importer changed. Repeat verify before running the game.')
        audit = local(lab / 'Saved/verify.json')
        require(json.loads(audit.read_text())['source'] == label, 'Verify this variant in a fresh process')
        if step != 'pie':
            args.append('-game')
        mode = 'PIE' if step == 'pie' else 'Game'
        if step == 'dx11':
            args.extend(['-dx11', '-windowed', '-ResX=1280', '-ResY=720', '-RenderOffscreen',
                         '-Post56Screens'])
        else:
            args.append('-NullRHI')
        args.extend(['-culture=en', '-UserDir=' + str(run),
                     f'-ExecCmds=t.MaxFPS 60,Automation RunTests Post56.{mode};SoftQuit'])
    args.extend(['-nop4', '-unattended', '-nosound', '-NoLiveCoding', '-NoSplash',
                 '-abslog=' + str(log), '-SFVRunId=' + run.name])
    command(args, run / 'Console.txt', env)
    text = log.read_text(encoding='utf-8-sig', errors='replace')
    line = require_once(text, r'^LogInit: Command Line: (.*)$')
    require('-SFVRunId=' + run.name in line.split(), 'Wrong invocation')
    require('Log file closed,' in text and not any(value in text for value in (
        'Fatal error', 'Unhandled Exception:', '=== Handled ensure: ===', 'Failed to compile Material',
        'LogShaderCompilers: Error', 'LogPython: Error:', 'LogLinker: Warning:')), log)
    if asset_step:
        require_once(text, f'LogPython: POST56 PASS {step} {label} 5 assemblies, meter, 49 textures, 16 instances')
        require('Success - 0 error(s)' in text and not errors_in(text), log)
        if step == 'verify':
            receipt.write_text(verified(lab), encoding='ascii')
    else:
        check_automation(text, label, step)
        if step == 'dx11':
            check_captures(text, run)
        if label == 'Sealed':
            signature = verified(lab)
            require(receipt.read_text() == signature, 'Inputs changed during the test')
            local(lab / f'Saved/{step}56.txt').write_text(signature, encoding='ascii')


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('steps', choices=STEPS, nargs='+')
    parser.add_argument('--variant', choices=OPTIONS, default='Sealed')
    parser.add_argument('--lab', help='New folder name starting with Lab inside Saved/Post56')
    parser.add_argument('--blender', type=Path,
                        default=Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'))
    parser.add_argument('--engine', type=Path, default=os.environ.get('UE_ROOT'))
    args = parser.parse_args()
    label = args.variant
    name = args.lab or 'Lab' + label
    require(re.fullmatch(r'Lab[A-Za-z0-9_]{0,20}', name), name)
    lab = local(BASE / name)
    if set(args.steps).intersection(('freeze', 'check', 'receive')):
        require(label == 'Sealed', 'Delivery is for Sealed only')
    if any(step not in ('source', 'check', 'freeze', 'receive') for step in args.steps):
        require(args.engine and args.engine.is_absolute(), 'Set UE_ROOT to your UE 5.6.1 installation')
        engine = args.engine / 'Engine'
        version = json.loads((engine / 'Build/Build.version').read_text())
        require([version[k] for k in ('MajorVersion', 'MinorVersion', 'PatchVersion', 'Changelist')]
                == [5, 6, 1, 44394996], 'Expected UE 5.6.1 CL 44394996')
    for step in args.steps:
        if step in ('freeze', 'check', 'receive'):
            if step == 'freeze':
                freeze(lab)
            elif step == 'receive':
                receive(lab)
            else:
                Delivery56.check(local(DELIVERY))
            print('OK', step, 'Sealed 74 packages', flush=True)
            continue
        run = local(LOGS / f'{name}-{step}-{datetime.now():%Y%m%d-%H%M%S-%f}')
        run.mkdir(parents=True, exist_ok=False)
        if step == 'source':
            source(label, run, args.blender)
        elif step == 'build':
            build(engine, lab, run)
        else:
            editor(engine, lab, label, step, run)
        print('OK', name, step, flush=True)


if __name__ == '__main__':
    main()

"""Run a repeatable DX11 game or PIE walk on L_Descent, using a fresh save directory."""
import argparse
import csv
from datetime import datetime
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from UE56 import engine, ROOT, HERE, MAP, OUT
import Path56
import RouteProof56

PROFILES = {'high': 3, 'balanced': 2, 'low': 1}
SIZES = {'1440': [2560, 1440], '1080': [1920, 1080], '720': [1280, 720]}


def settings(profile):
    groups = ('ViewDistance', 'AntiAliasing', 'Shadow', 'PostProcess', 'Reflection', 'Texture',
              'Effects', 'Shading', 'GlobalIllumination', 'Foliage')
    result = {'sg.' + k + 'Quality': PROFILES[profile] for k in groups}
    result.update({'r.ScreenPercentage': 100, 'r.SecondaryScreenPercentage.GameViewport': 100,
                   'r.DynamicRes.OperationMode': 0, 'r.VSync': 0, 'r.AntiAliasingMethod': 2,
                   'r.TemporalAA.Upsampling': 0, 'r.MotionBlurQuality': 0, 'r.FilmGrain': 0,
                   'r.Streaming.PoolSize': 2048, 'r.SSR.Quality': 3 if profile == 'high' else 0})
    return result


def launch(folder, options, timeout=600):
    folder.mkdir(exist_ok=False, parents=True)
    (folder/'Options.json').write_text(json.dumps(options, indent=2)+'\n', encoding='utf8')
    width, height = options['size']
    cmd = [engine()/'Binaries/Win64/UnrealEditor-Cmd.exe', ROOT/'SignalFromTheVoid.uproject', MAP,
           '-dx11', '-windowed', '-RenderOffscreen', '-ForceRes', f'-ResX={width}', f'-ResY={height}',
           '-NoVSync', '-FixedSeed', '-UseFixedTimeStep', '-FPS=30', '-culture=en',
           '-ddc=InstalledNoZenLocalFallback', '-nosound', '-nop4', '-NoLiveCoding', '-NoScreenMessages',
           '-NoAnalytics', '-unattended', '-nosplash', '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
           '-UserDir='+str(folder), '-abslog='+str(folder/'Run.log'), '-stdout', '-FullStdOutLogOutput']
    if options['pie']:
        cmd += ['-ExecutePythonScript='+str(HERE/'Walk56.py')]
    else:
        cmd += ['-game', '-EnablePython', '-ExecCmds=py Walk56.py', '-benchmark', '-seconds=550']
    env = dict(os.environ, UE_PYTHONPATH=str(HERE), SFV_WALK_DIR=str(folder))
    if options['capture'] == 'movie':
        timeout = max(timeout, 1800)  # Lossless readback on the 3-minute chapter route.
    with (folder/'Console.txt').open('wb') as console:
        process = subprocess.run(cmd, cwd=ROOT, env=env, stdout=console, stderr=subprocess.STDOUT, timeout=timeout)
    if process.returncode:
        raise RuntimeError(f'Engine exited with code {process.returncode}')
    return verify(folder, options)


def verify_probes(folder, options, samples, summary, probes):
    stage = options['stage']
    doors = [(x, y, h, direction, offset, abs(offset) == 30)
             for x, y, _, h, direction, offset in Path56.gate_cases(stage)]
    glass = list(Path56.windows(stage))
    points = Path56.targets(stage)
    rays = [(tag, z, list(point[:3])) for tag, point in points.items() for z in (162.15, 102.15)]
    if (len(probes) != len(doors)+len(glass)+len(rays)
            or [(*p['door'], p['half'], p['direction'], p['offset'], p['blocked'])
                for p in probes if 'door' in p] != doors
            or [(*p['pane'], p['direction']) for p in probes if 'pane' in p] != glass
            or [(p['tag'], p['eye'][2], p['point']) for p in probes if 'tag' in p] != rays):
        raise ValueError('Missing or inconsistent geometry probes')
    route = Path56.route(stage, options['edges'], options.get('staff'), options.get('vector'), options.get('duty'))
    if options.get('vector'):
        if not all(s in summary['shots'] for s in ('Cradle','Scan','Tune','Record','Trace','Line','Lowered')):
            raise ValueError('Missing decoder views')
        if summary['instrumentTests'] < summary['frames'] - (summary['shots']['Scan']-95):
            raise ValueError('Incomplete decoder clearance sweeps')
        if 'duty' in options:
            axes=json.loads((folder/'Axes.json').read_text(encoding='utf8'))
            keys={'Wheel','Bearing','Range','Record'}
            expected=[(k,i+1) for cmd,k,n,*_ in route if cmd=='instrument' for i in range(n)]
            actual=[(s['view'],s['frame']) for s in axes['frames'] if set(s['knobs'])==keys]
            if (expected!=actual or set(axes['reference'])!=keys or not 0.<=axes['maxPositionErrorCm']<.001
                    or not {'Twist','Press'}<=summary['shots'].keys()):
                raise ValueError('Insufficient D-17 bone readback')
    sights = json.loads((folder/'Sights.json').read_text(encoding='utf8'))
    if (summary['steps'] != len(route) or
            [s['tag'] for s in sights] != ['Ch01.'+s[1] for s in route if s[0] == 'aim']
            or {s['tag'] for s in sights} != set(points)):
        raise ValueError('Missing live viewpoints')
    for s in sights:
        row = samples[s['frame']-95]
        eye = tuple(float(row[k]) for k in ('eyeX', 'eyeY', 'eyeZ'))
        aim = points[s['tag']]
        pitch, yaw, face = map(math.radians, [float(row['pitch']), float(row['yaw']), aim[3]])
        sight = (math.cos(pitch)*math.cos(yaw), math.cos(pitch)*math.sin(yaw), math.sin(pitch))
        delta = [a-b for a, b in zip(aim[:3], eye)]
        length = math.hypot(*delta)
        cosine = sum(a*b for a, b in zip(sight, delta))/length
        front = -(delta[0]*math.cos(face)+delta[1]*math.sin(face))/length
        if s['tag'] == 'Ch01.Staff.Operator':
            if RouteProof56.line_clearance(eye,aim) < 0.:
                raise ValueError('Operator contact ray goes through the staff post capsule')
        if not (s['ok'] and not s['blocked'] and s['target'] == list(aim[:3])
                and math.dist(eye, s['eye']) < .001 and 0 < length <= 200 and cosine >= .97 and front > 0
                and math.isclose(length, s['length'], abs_tol=.001) and math.isclose(cosine, s['cosine'], abs_tol=.001)):
            raise ValueError('Camera cannot use '+s['tag'])
    if stage != 'entry':
        RouteProof56.open_leaf_clearances(samples)
    if stage == 'full':
        RouteProof56.crossings(samples)
        before, after = [samples[summary['shots'][key]-95] for key in ('Before', 'After')]
        for k in ('eyeX','eyeY','eyeZ','pitch','yaw','fov'):
            if abs(float(before[k])-float(after[k])) > .05:
                raise ValueError('Mismatched B03/B08 camera '+k)
        if not (int(before['frame']) < summary['shots']['Report'] < int(after['frame']) < summary['shots']['Confirm']):
            raise ValueError('Missing report order')
        leaves = json.loads((folder/'DoorSweeps.json').read_text(encoding='utf8'))
        expected = [(tag,angle,angle<0.) for tag in ('Ch01.Transit.Gate','Ch01.Housing.Gate')
                    for angle in [0.]+[i+.5 for i in range(90)]+[90.,-1.]]
        if [(e['id'],e['angle'],e['blocked']) for e in leaves if e['ok']] != expected:
            raise ValueError('Hinge aperture or control test failed')
        nav = json.loads((folder/'Navigation.json').read_text(encoding='utf8'))
        if options['pie']:
            if not nav['recast'] or set(nav['goals']) != {'Post','Listen','Block'}:
                raise ValueError('Missing live navigation actors')
        elif not {'Post->Listen','Listen->Post','Block->Listen'} <= nav['routes'].keys():
            raise ValueError('Missing staff routes')
        if options.get('duty'):
            import DutyPath56
            if not set(DutyPath56.CUES)<=summary['shots'].keys():
                raise ValueError('Missing staff views')
            DutyPath56.verify(json.loads((folder/'Duty.json').read_text(encoding='utf8')),samples,nav)
        if options.get('staff'):
            if [r['target'] for r in summary['staff']] != ['Listen', 'Post']:
                raise ValueError('Staff did not return')
            for leg in summary['staff']:
                part = samples[leg['first']-95:leg['last']-94]
                def xy(row):
                    return float(row['x']), float(row['y'])
                speeds = [30*math.dist(xy(a),xy(b)) for a,b in zip(part, part[1:])]
                if (math.dist(xy(part[-1]),nav['goals' if options['pie'] else 'projected'][leg['target']][:2]) >= 43
                        or not speeds or max(speeds) > 140.1 or sum(speeds)/30 < 1000):
                    raise ValueError('Staff path following failed')
    if options['edges']:
        for x in (195, 800, 1400):
            crossed = set()
            for a, b in zip(samples, samples[1:]):
                start, end = float(a['x']), float(b['x'])
                if (start-x)*(end-x) <= 0 and end != start:
                    y = float(b['y'])
                    near_leaf = x == 1400 and stage != 'entry' and y > 0
                    if (16 <= y <= 21 if near_leaf else 20 <= abs(y) <= 26):
                        crossed.add((end > start, y > 0))
            if len(crossed) != 4:
                raise ValueError(f'Incomplete edge walk at {x}')


def verify(folder, options):
    text = (folder/'Run.log').read_text(encoding='utf8', errors='replace')
    errors = re.findall(r'(?im)^.*(?:\bError:|Fatal error|Ensure condition failed|Failed to compile Material|Traceback \(most recent).*$',
                        text)
    if errors:
        raise ValueError('\n'.join(errors[-10:]))
    for marker in ('SFV56 PASS walk', 'SFV56 pawn', 'SFVExplorer', 'BP_DescentMode_C', 'D3D11', 'Log file closed'):
        if marker not in text:
            raise ValueError('Missing '+marker)
    summary = json.loads((folder/'Summary.json').read_text(encoding='utf8'))
    probes = json.loads((folder/'Probes.json').read_text(encoding='utf8'))
    if not summary['ok'] or not probes or any(not item['ok'] for item in probes):
        raise ValueError('Probes or walk failed')
    with (folder/'Route.csv').open(encoding='utf8') as stream:
        samples = list(csv.DictReader(stream))
    if (len(samples) != summary['frames'] or samples[0]['shot'] != '' or
            samples[-1]['shot'] != 'Home' or math.hypot(float(samples[-1]['x']), float(samples[-1]['y'])) > 10 or summary['cm'] < 4000):
        raise ValueError('Incomplete route')
    verify_probes(folder, options, samples, summary, probes)
    expected = {}
    distance = 0.
    for i, row in enumerate(samples):
        if int(row['frame']) != i+95 or int(row['engine']) != i+int(samples[0]['engine']):
            raise ValueError('Dropped frame')
        if row['shot']:
            expected[row['shot']] = i+95
        if not i:
            continue
        prev = samples[i-1]
        delta = math.hypot(*(float(row[k])-float(prev[k]) for k in ('x', 'y')))
        if not (delta <= (4.1 if options['crouch'] else 7.8)
                and abs(float(row['time'])-float(prev['time'])-1/30.) < .001 and abs(float(row['fov'])-90) < .02):
            raise ValueError(f'Jump {delta} at frame {i+95}')
        distance += delta
    if not math.isclose(distance, summary['cm']) or summary['shots'] != expected:
        raise ValueError('Summary disagrees with trace')
    if options['capture'] != 'none':
        shots = folder/'Saved/Screenshots/WindowsEditor'
        names = set(expected)
        if options['capture'] == 'movie':
            start, end = Path56.film_interval(options['stage'], expected, len(samples))
            names = {f'Frame{i:05d}' for i in range(start, end+1)}
        elif not options['crouch']:
            names.add('First160')
        actual = {f.stem for f in shots.glob('*.png')}
        if actual != names:
            raise ValueError(f'Capture mismatch {len(actual)} vs {len(names)}, e.g. {sorted(actual ^ names)[:5]}')
        for name in names:
            with (shots/(name+'.png')).open('rb') as f:
                header = f.read(24)
                if (header[:8] != b'\x89PNG\r\n\x1a\n' or
                        list(struct.unpack('>II', header[-8:])) != summary['viewport']):
                    raise ValueError('Bad screenshot '+name)
    print(f"PASS {folder.name}, {summary['steps']} steps, {len(probes)} probes, {len(samples)} ticks, "
          f"{distance*.01:.2f} m, {summary['viewport']}, {summary['elapsed']:.2f} s wall time")
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('entry', 'power', 'full'))
    parser.add_argument('--profile', choices=PROFILES, default='high')
    parser.add_argument('--size', choices=SIZES, default='1080')
    parser.add_argument('--capture', choices=('none', 'shots', 'movie'), default='none')
    parser.add_argument('--pie', action='store_true')
    parser.add_argument('--crouch', action='store_true')
    parser.add_argument('--edges', action='store_true')
    parser.add_argument('--reserve', action='store_true')
    parser.add_argument('--vector', action='store_true', help='Exercise the D-17 positions and LCD fixtures')
    parser.add_argument('--duty', action='store_true', help='Exercise the six duty poses on the placed officer')
    parser.add_argument('--staff', action='store_true', help='Add a test of Recast path following with the standing player')
    parser.add_argument('--name', default=datetime.now().strftime('%Y%m%d-%H%M%S'))
    args = parser.parse_args()
    if not re.fullmatch('[a-zA-Z0-9_-]+', args.name):
        parser.error('Invalid name')
    if args.staff and (args.stage != 'full' or args.crouch):
        parser.error('Staff movement requires full without --crouch')
    if args.duty and (args.stage!='full' or args.staff):
        parser.error('Use --duty on full, separately from the controller-only --staff test')
    if args.vector and args.stage!='full':
        parser.error('D-17 requires full')
    target = OUT / ('Walk-'+args.name)
    print('Running', target.name, flush=True)
    try:
        launch(target, dict(stage=args.stage, pie=args.pie, crouch=args.crouch, capture=args.capture,
                            edges=args.edges, staff=args.staff, duty=args.duty, vector=args.vector, reserve=args.reserve, profile=args.profile, cvars=settings(args.profile), size=SIZES[args.size]))
    except Exception as exc:
        sys.exit(f'{exc}\nSee Saved/Descent56/{target.name}/Run.log')

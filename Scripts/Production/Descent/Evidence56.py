"""Write a path-free subset of the recorded walk and UE CSV data for review."""
import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from Playtest56 import verify, OUT
from Path56 import film_interval
import RouteProof56


def stats(series):
    assert series and all(math.isfinite(x) and x >= 0 for x in series)
    data = sorted(series)
    return {f'p{percent}': round(data[math.ceil(len(data)*percent/100)-1], 3) for percent in (50, 95, 99, 100)}


def measure(folder, frames):
    file, = (folder/'Saved/Profiling/CSV').glob('*.csv')
    with file.open(encoding='utf-8-sig', errors='replace') as f:
        samples = [r for r in csv.DictReader(f) if (r.get('FrameTime') or '')[:1].isdigit()]
    if abs(len(samples) - frames) > 1:
        raise ValueError(f'Profile has {len(samples)} samples, expected {frames}')
    data = {}
    for key in ('FrameTime', 'GameThreadTime', 'RenderThreadTime', 'RHIThreadTime', 'GPUTime',
                'GPUMem/LocalBudgetMB', 'GPUMem/LocalUsedMB'):
        data[key] = stats([float(row[key]) for row in samples])
        if not data[key]['p50']:
            raise ValueError('Missing '+key)
    return dict(samples=len(samples), **data)


def collect(folder):
    def read(name):
        return json.loads((folder/(name+'.json')).read_text(encoding='utf8'))
    options = read('Options')
    result = verify(folder, options)
    report = {k: v for k, v in options.items() if k not in ('size', 'cvars')}
    report.update({k: result[k] for k in ('frames', 'steps', 'viewport', 'shots')})
    report['metres'] = round(result['cm']/100, 3)
    report['routeSHA256'] = sha256((folder/'Route.csv').read_bytes()).hexdigest()
    report['probes'] = len(read('Probes'))
    report['sights'] = {s['tag']: dict(frame=s['frame'], eye=[round(v, 3) for v in s['eye']],
                                      cm=round(s['length'], 3), cosine=round(s['cosine'], 5)) for s in read('Sights')}
    if options['stage'] == 'full':
        report['navigation'] = read('Navigation')
        report['hingeTests'] = len(read('DoorSweeps'))
        if options.get('vector'):
            report['receiverBoxSweeps']=result['instrumentTests']
            if (folder/'Axes.json').is_file():
                axes=read('Axes')
                report['axisFrames']=len(axes['frames'])
                report['maxAxisErrorCm']=axes['maxPositionErrorCm']
        if options.get('duty'):
            data=read('Duty')
            report['uniform']={k:v for k,v in data.items() if k!='legs'}
            import DutyPath56
            report['uniform']['contacts']=DutyPath56.worst_contact(data)
            report['uniform']['motionSamples']={k:len(v['samples']) for k,v in data['legs'].items()}
        if options.get('staff'):
            report['pathFollowing'] = result['staff']
        with (folder/'Route.csv').open(encoding='utf8') as f:
            trace = list(csv.DictReader(f))
            report['doorCrossings'] = RouteProof56.crossings(trace)
            report['minimumClearanceCm'] = RouteProof56.open_leaf_clearances(trace)
            report['inspection'] = {row['shot']: {k:round(float(row[k]), 4)
                for k in ('eyeX','eyeY','eyeZ','pitch','yaw','fov')}
                for row in trace if row['shot'] in ('Before','After')}
    if options['capture'] == 'none' and not options['pie']:
        report['profileCSV'] = measure(folder, result['frames'])
    if options['capture'] == 'movie':
        report['videoFrames'] = film_interval(options['stage'], result['shots'], result['frames'])
        report['videoSHA256'] = sha256((folder/'Walk.mp4').read_bytes()).hexdigest()
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='+')
    args = parser.parse_args()
    if any(not re.fullmatch('[a-zA-Z0-9_-]+', name) for name in args.names):
        parser.error('Invalid run name')
    output = [collect(OUT/('Walk-'+name)) for name in args.names]
    (OUT/'Evidence.json').write_text(json.dumps(output, indent=2)+'\n', encoding='utf8')

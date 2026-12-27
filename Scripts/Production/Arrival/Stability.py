"""Measure the same physical patches during a walk. Never compare fixed screen rectangles."""
import math
import re
import shutil
import subprocess
import sys

import cv2
import imageio_ffmpeg as ff
import numpy as np

from Run import LAB, OUT, DOC, sha, write

TRACKS = ('jamb', 'beacon', 'wheel')
DURATIONS = (54, 60, 156)
FRAMES = [f'{track}_{frame:03d}.png' for track, length in enumerate(DURATIONS) for frame in range(length)]
CHECKS = DOC / 'Checks/Stability'


def probes(track, frame):
    """Camera and surface points in cm. The opening and gate stay open throughout."""
    if track == 0:
        eye, target = (110 + 3.2 * frame, 0, 160), (196, 60, 151)
        xyz = [(x, 60, z) for x in np.linspace(177.5, 184.5, 17) for z in np.linspace(134, 176, 85)]
    elif track == 1:
        eye, target = (941 + 6.7 * frame, -85, 160), (1381, -87, 200)
        xyz = [(1390, y, z) for y in np.linspace(-108, -102, 13) for z in np.linspace(184, 211, 55)]
    else:
        d = 650 - 6.9*frame if frame <= 85 else 63.5 + 6*(frame-85) if frame <= 118 else 261.5 - 6.2*(frame-118)
        eye, target = (3573 - d, 0, 160), (3573, 0, 132)
        # Follow sightlines between spokes, excluding the rim, centre and the red paint.
        angles = np.radians([k*60 + a for k in range(6) for a in np.linspace(19, 41, 12)])
        xyz = [(3573, r*math.cos(a), 132+r*math.sin(a)) for r in np.linspace(12.4, 15.8, 12) for a in angles]
    delta = np.array(target) - eye
    forward = delta / np.linalg.norm(delta)
    right = np.cross([0, 0, 1], forward)
    right /= np.linalg.norm(right)
    up = np.cross(forward, right)
    rel = np.asarray(xyz) - eye
    xy = np.array([640, 360]) - .5 + (rel @ np.stack((right, -up)).T) * (640 / (rel @ forward))[:, None]
    assert ((xy > 1) & (xy < [1278, 718])).all()
    return xy.astype(np.float32)


def read_log(root, mode):
    log = (root / (mode + '.log')).read_text(encoding='utf8', errors='replace')
    assert 'ARRIVAL capture PASS errors=0' in log
    poses = re.findall(r'ARRIVAL shot (\S+ Eye=.*?overlap=\d)', log)
    assert [s.split()[0]+'.png' for s in poses] == FRAMES and all(s.endswith('overlap=0') for s in poses)
    return poses


def measure(folder):
    report = {}
    for track, length in enumerate(DURATIONS):
        rows = []
        for i in range(length):
            im = cv2.imread(str(folder / f'{track}_{i:03d}.png'), cv2.IMREAD_GRAYSCALE)
            assert im is not None and im.shape == (720, 1280)
            xy = probes(track, i)
            rows.append(cv2.remap(im, xy[:, None, :], None, cv2.INTER_LINEAR).ravel())
        samples = np.asarray(rows, dtype=float)
        values = samples.mean(axis=1)
        change = np.abs(np.diff(values))
        report[TRACKS[track]] = {
            'frames': length,
            'minMean': round(values.min(), 2),
            'maxMean': round(values.max(), 2),
            'p95Step': round(float(np.percentile(change, 95)), 2),
            'maxStep': round(change.max(), 2),
            'maxStepFrame': int(change.argmax()+1),
            'meanByFrame': np.round(values, 2).tolist()
        }
    return report


def movie(original, current, output):
    cmd = [ff.get_ffmpeg_exe(), '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
           '-s', '2560x720', '-r', '30', '-i', '-', '-an', '-c:v', 'libx264', '-crf', '14', '-threads', '5',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for frame in FRAMES:
            pair = [cv2.imread(str(f / frame)) for f in (original, current)]
            proc.stdin.write(np.hstack(pair).tobytes())
        proc.stdin.close()
        assert proc.wait() == 0
    assert ff.count_frames_and_secs(str(output)) == (len(FRAMES), 9.0)


if __name__ == '__main__':
    cv2.setNumThreads(1)
    poses = read_log(LAB, 'stability')
    assert read_log(LAB, 'ecostability') == poses
    results = {}
    if (LAB / 'Original/stability').is_dir():
        assert read_log(LAB / 'Original', 'stability') == poses
        results['original'] = measure(LAB / 'Original/stability')
    results['current'] = measure(OUT / 'stability')
    results['eco'] = measure(OUT / 'ecostability')
    for name, data in results.items():
        print(name, 'max changes', *(float(data[k]['maxStep']) for k in TRACKS))
        if name != 'original':
            # Reject a black disc, a flashing wall, or the return of alternating inner trim.
            assert data['wheel']['minMean'] > 45 and data['wheel']['p95Step'] < 4, name
            assert data['beacon']['maxStep'] < 4 and data['jamb']['p95Step'] < 20, name
    if '--report' in sys.argv:
        CHECKS.mkdir(exist_ok=True)
        output = CHECKS / 'Compare.mp4'
        if 'original' not in results:
            raise SystemExit('For --report, first record the previous scene under Original/')
        stills = {}
        for prefix, folder in [('Before', LAB / 'Original/detail'), ('After', OUT / 'detail')]:
            for subject in ('JambIn', 'BeaconNear', 'Wheel', 'WheelNear'):
                target = CHECKS / (prefix + subject + '.png')
                shutil.copyfile(folder / (subject + '.png'), target)
                stills[target.name] = sha(target)
        movie(LAB / 'Original/stability', OUT / 'stability', output)
        write(CHECKS/'Motion.json', dict(size=[1280,720],fps=30,video=sha(output),stills=stills,runs=results))

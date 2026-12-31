"""Assemble consecutive engine screenshots into an audio-free review movie."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
from Playtest56 import verify, OUT
from Path56 import film_interval


def encoder():
    path = shutil.which('ffmpeg')
    if not path:
        import imageio_ffmpeg
        path = imageio_ffmpeg.get_ffmpeg_exe()
    return path


def encode(folder):
    options = json.loads((folder/'Options.json').read_text(encoding='utf8'))
    if options['capture'] != 'movie':
        raise ValueError('Run Playtest56.py with --capture movie first')
    data = verify(folder, options)
    start, end = film_interval(options['stage'], data['shots'], data['frames'])
    count = end-start+1
    sequence = folder/'Saved/Screenshots/WindowsEditor/Frame%05d.png'
    result = folder/'Walk.mp4'
    cmd = [encoder(), '-v', 'error', '-nostdin', '-n', '-framerate', '30', '-start_number', str(start),
           '-i', str(sequence), '-frames:v', str(count), '-an', '-c:v', 'libx264', '-preset', 'fast',
           '-crf', '21' if options['stage'] == 'full' else '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(result)]
    subprocess.run(cmd, check=True)
    check = subprocess.run([cmd[0], '-nostdin', '-v', 'error', '-xerror', '-progress', 'pipe:1',
                            '-i', str(result), '-f', 'null', '-'], capture_output=True, check=True, text=True)
    frames = re.findall(r'(?m)^frame=(\d+)$', check.stdout)
    if not frames or int(frames[-1]) != count:
        raise ValueError('Decoded frame count does not match the recorded walk')
    print(f"PASS {count} frames at 30 fps, {count/30:.2f} s, {result.stat().st_size} bytes")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', help='Name used in Playtest56.py --name')
    args = parser.parse_args()
    if not re.fullmatch('[a-zA-Z0-9_-]+', args.name):
        parser.error('Invalid name')
    encode(OUT/('Walk-'+args.name))

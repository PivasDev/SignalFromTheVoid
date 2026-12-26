"""One offline pass, starting in the repository's surface venv. Writes only Saved."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / 'Scripts/Production'


def run(*args):
    print('+', subprocess.list2cmdline(args), flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', default='blender', help='Path to Blender 5.3.1')
    args = parser.parse_args()
    python = (sys.executable, '-B')
    blender = (args.blender, '--background', '--factory-startup', '--python-exit-code', '1',
               '--python')
    run('git', 'lfs', 'fsck', '--pointers')
    run(*python, '-I', 'Scripts/ValidateAssets.py')
    run(*python, SCRIPTS / 'Surfaces/verify.py')
    run(*python, SCRIPTS / 'Descent/Review.py')
    run(*blender, SCRIPTS / 'Kit/Build.py')
    run(*blender, SCRIPTS / 'Kit/Study.py')
    run(*blender, SCRIPTS / 'Kit/Verify.py')
    run(*blender, SCRIPTS / 'Kit/Verify.py', '--', '--masters')
    print('Offline environment checks passed. UE build, PIE and ImportLab are separate.')


if __name__ == '__main__':
    main()

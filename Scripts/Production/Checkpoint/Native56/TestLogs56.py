"""Adversarial readback of real Post56 logs. Mutations are in memory only."""
import argparse
import contextlib
import io
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from Run56 import LOGS, check_automation, require


def test(lab, variant, step):
    require(re.fullmatch(r'Lab[A-Za-z0-9_]{0,20}', lab), lab)
    logs = sorted(LOGS.glob(f'{lab}-{step}-*/Run.log'))
    require(logs, f'Run {lab} {step} first')
    text = logs[-1].read_text(encoding='utf-8-sig', errors='replace')
    check_automation(text, variant, step)
    count = 0

    def reject(example, replacement):
        nonlocal count
        damaged = text.replace(example, replacement, 1)
        require(damaged != text, f'Missing sample {example}')
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                check_automation(damaged, variant, step)
        except RuntimeError:
            count += 1
        else:
            raise AssertionError(f'Accepted substitution: {example} -> {replacement}')

    reject('mesh=SM_Windows at=X=1000', 'mesh=SM_Windows at=X=1200')
    reject('POST56 mesh=SM_Sash ', 'POST56 mesh=SM_Portals ')
    reject('hulls=21 max_delta=', 'hulls=22 max_delta=')
    reject('hulls=2 max_delta=0.', 'hulls=2 max_delta=1.')
    reject('profile=NoCollision', 'profile=BlockAll')
    reject('POST56 g03Ignore=487 ', 'POST56 g03Ignore=488 ')
    reject('owner=SM_Returns actor=', 'owner=SM_Sash actor=')
    reject('repeat=clear', 'repeat=SM_Sash')
    reject('POST56 g03Probe=25 PASS tray', 'POST56 g03Probe=25 PASS axis')
    reject('POST56 g03Probe=13 PASS axis Pawn HH56', 'POST56 g03Probe=13 PASS axis Pawn HH88')
    reject('POST56 g03 ignored=128', 'POST56 g03 ignored=127')
    reject('LogInit: Engine Version: 5.6.1-', 'LogInit: Engine Version: 5.9.0-')
    reject('HH0 X=830.500 Y=0.000 Z=102.500', 'HH0 X=0.000 Y=0.000 Z=102.500')
    reject('centre=X=900.000 Y=-299.500 Z=165.000', 'centre=X=900.000 Y=-255.500 Z=165.000')
    end, = re.findall(r'LogTemp: Display: (POST56 leg=3 target=660 pos=X=[0-9.]+)', text)
    reject(end, 'POST56 leg=3 target=660 pos=X=0.000')
    reject('POST56 point=487 ', 'POST56 point=488 ')
    reject('LogTemp: Display: POST56 point=615 ', 'LogTemp: Display: removed ')
    reject('expected=clear actual=clear', 'expected=clear actual=SM_Portals')
    reject('Log file closed,', 'LogStreaming: Error: Failed loading asset\nLog file closed,')
    reject('Log file closed,', 'Interrupted')
    reject('POST56 leg=3 target=660', 'POST56 leg=3 target=640')
    reject('Automation Test Queue Empty 1 tests', 'Automation Test Queue Empty 0 tests')
    reject('POST56 passage probes=138 errors=0', 'POST56 passage probes=138 errors=1')
    reject('Test Started.', 'Test Interrupted.')
    if variant == 'Sealed':
        reject('TEST COMPLETE. EXIT CODE: 0', 'TEST COMPLETE. EXIT CODE: -1')
        reject('actual=SM_Returns', 'actual=clear')
    else:
        reject('TEST COMPLETE. EXIT CODE: -1', 'TEST COMPLETE. EXIT CODE: 0')
        reject('FAIL UCX_SM_Portals_09', 'FAIL UCX_SM_Fabric_00')
        reject('expected=SM_Portals actual=clear', 'expected=SM_Portals actual=SM_Fabric')
    if step == 'dx11':
        reject('LogInit: Command Line: -dx11 ', 'LogInit: Command Line: -NullRHI ')
        # A CSV profiler metadata line echoes the flags before LogInit.
        command, = re.findall(r'^LogInit: Command Line: .+$', text, re.MULTILINE)
        reject(command, command.replace('-Post56Screens', '-NoScreens'))
        reject(command, command.replace('-RenderOffscreen', '-Fullscreen'))
        reject('LogD3D11RHI: Chosen D3D11 Adapter:', 'No adapter')
    else:
        reject('LogInit: Command Line: -NullRHI ', 'LogInit: Command Line: -dx11 ')
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--original', default='LabOriginal')
    parser.add_argument('--frame', default='LabFrame')
    parser.add_argument('--sealed', default='LabSealed')
    args = parser.parse_args()
    count = test(args.original, 'Original', 'game') + test(args.frame, 'Frame', 'game')
    for step in ('game', 'pie', 'dx11'):
        count += test(args.sealed, 'Sealed', step)
    print('PASS: rejected', count, 'mutations across five real logs.')


if __name__ == '__main__':
    main()

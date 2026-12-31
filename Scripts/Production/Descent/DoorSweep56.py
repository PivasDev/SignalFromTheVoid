"""Check both hinge sweeps against actual fixed collision, including the rest poses."""
import json
import math
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import CheckAnchors
import Mode56


def sweep(world, ignore):
    # SFVDoor.cpp, SFVChapterMode.cpp at 4f57a48. This test never spawns
    # gameplay actors. Arc coverage is conservative for one-degree steps.
    specs = CheckAnchors.read_spec('full')
    tests, failures = [], []
    for identity in ('Ch01.Transit.Gate','Ch01.Housing.Gate'):
        x,y,z,yaw = specs[identity]
        angles = [0.] + [a+.5 for a in range(90)] + [90.]
        for angle in angles + [-1.]:
            control = angle < 0.
            pivot = max(0.,angle)
            extra = 111 * math.radians(.5) if 0 < angle < 90 else 0.
            rotation = u.Rotator(yaw=yaw+pivot)
            angle_rad = math.radians(yaw+pivot)
            center = u.Vector(x-55*math.sin(angle_rad), y+55*math.cos(angle_rad), z+105.)
            start = center+u.Vector(0.,0.,2.)
            if control:
                # Sweep into the fixed jamb as a positive collision control.
                start = center-u.Vector(16, 3, 0)
                center = start+u.Vector(0, 25, 0)
            half = u.Vector(3+extra,55+extra,104.75)
            hit = u.SystemLibrary.box_trace_single_by_profile(
                world, start, center, half, rotation,
                'BlockAllDynamic', False, ignore, u.DrawDebugTrace.NONE)
            ok = bool(hit) == control
            data = dict(id=identity, angle=angle, blocked=bool(hit), control=control, ok=ok)
            tests.append(data)
            if not ok:
                if len(failures)<4:
                    print('SFV56 leaf', data, str(hit.to_tuple())[:490] if hit else '')
                failures.append(data)
    return tests, failures


if __name__ == '__main__':
    Mode56.guard()
    world = u.EditorLoadingAndSavingUtils.load_map(CheckAnchors.MAP)
    tests, failures = sweep(world, [])
    out = HERE.parents[2]/'Saved/Descent56/DoorSweeps.json'
    out.write_text(json.dumps(tests, indent=2)+'\n', encoding='utf8')
    assert not failures, (len(failures), failures[:3])
    print('SFV56 PASS leaf envelopes',len(tests))

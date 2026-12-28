"""PostAudit and G02 Passage geometry on exported UCX, in world cm.
Treat every box as blocking both queries. No UE profiles, physics or movement.
Run after Readback56.py with the same optional -- --output NAME.
"""
from math import sqrt
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from Export56 import NAMES, open_master, arguments
from Readback56 import load_mesh, manifest

RADIUS = 34
HEIGHTS = (88, 90, 0)  # Half heights. Zero is a Visibility segment.
LANES = (-20, 0, 20)


def sweep(boxes, start, end, hh):
    """First centre coordinate and box along a closed axis-aligned segment."""
    axis, = (i for i in range(3) if start[i] != end[i])
    a, b = start[axis], end[axis]
    direction = 1 if b > a else -1
    radius = RADIUS if hh else 0
    shaft = hh - radius
    hits = []
    for name, (low, high) in boxes.items():
        # Expand Z by the capsule's straight shaft. The remaining sphere has
        # only sqrt(r² - transverse distance²) reach along the travel axis.
        remaining = radius**2
        for i in range(3):
            if i != axis:
                pad = shaft if i == 2 else 0
                remaining -= max(low[i]-pad-start[i], start[i]-high[i]-pad, 0)**2
        if remaining < 0:
            continue
        reach = sqrt(remaining) + (shaft if axis == 2 else 0)
        left = max(min(a, b), low[axis]-reach)
        right = min(max(a, b), high[axis]+reach)
        if left <= right:
            hits.append((left if direction > 0 else right, name))
    return min(hits, key=lambda hit: direction*hit[0], default=None)


def floor_strip(boxes):
    """Cover the entire footprint out to both door stops, including every seam."""
    edge = max(LANES) + RADIUS
    slabs = [(lo, hi) for lo, hi in boxes.values() if lo[2] < hi[2] == 0]
    # Coverage is constant between consecutive Y boundaries. Require full
    # coverage of each closed strip, without a sampling step or seam tolerance.
    cuts = sorted({-edge, edge} | {p[1] for slab in slabs for p in slab if abs(p[1]) < edge})
    for y0, y1 in zip(cuts, cuts[1:]):
        x = 607
        for lo, hi in sorted(slabs, key=lambda slab: slab[0][0]):
            if lo[1] <= y0 and hi[1] >= y1 and lo[0] <= x:
                x = max(x, hi[0])
        assert x >= 1849, ('floor gap', x, y0, y1)


def audit(boxes, expect_sealed=False, doors=False):
    """Map UCX names to (min_xyz, max_xyz). Return the number of checked segments."""
    count = 0

    def check(a, b, hh, blocked, coordinate=None):
        nonlocal count
        hit = sweep(boxes, a, b, hh)
        assert (hit is not None) == blocked, (a, b, hh, blocked, hit)
        if coordinate is not None:
            assert abs(hit[0] - coordinate) < .0001, (a, b, hh, coordinate, hit)
        count += 1

    # PostAudit.cpp Probe: 69 sweeps/lines, then 116 floor samples.
    for hh in HEIGHTS:
        for y in LANES:
            for x0, x1 in ((790, 660), (790, 1780), (1780, 660)):
                check((x0, y, 93), (x1, y, 93), hh, False)
        r = RADIUS if hh else 0
        check((660, 0, 93), (550, 0, 93), hh, True, 607+r)
        check((1780, 0, 93), (1910, 0, 93), hh, True, 1849-r)
        check((1300, -160, 93), (1300, -350, 93), hh, True, -304+r)
        check((1100, 140, 93), (1100, 330, 93), hh, True, 297-r)
        for x, y in ((1070, -330), (900, 330), (1630, 180), (690, -330)):
            check((x, 0, 93), (x, y, 93), hh, True)
        check((950, 130, 93), (1500, 130, 93), hh, True)
        for x in (800, 1400):
            check((x, 0, 93), (x, 0, 255), hh, True, 220-hh)
        check((1100, -200, 93), (1100, 205, 93), hh, False)
        check((920, -185, 93), (1240, -185, 93), hh, False)
        check((1170, 155, 93), (970, 155, 93), hh, False)
    for x in range(650, 1801, 10):
        check((x, 0, 50), (x, 0, -10), 0, True, 0)
    assert count == 185
    floor_strip(boxes)

    # G02 SFVPassageTest.cpp, plus both jambs and both travel directions.
    for hh in HEIGHTS:
        r = RADIUS if hh else 0
        for a, b in ((660, 1780), (1780, 660)):
            for y in LANES:
                check((a, y, 93), (b, y, 93), hh, False)
            for sign in (-1, 1):
                for y in (25.99, 26, 30, 59.99, 60):
                    blocked = y + r >= 60
                    check((a, sign*y, 93), (b, sign*y, 93), hh, blocked)
        for x in (800, 1400):
            for sign in (-1, 1):
                y = 130*sign
                check((x-100, y, 93), (x+100, y, 93), hh, True, x-10-r)
                check((x, 0, 93), (x, y, 93), hh, True, sign*(60-r))
            # Check the top edge on either side of exact tangency.
            for gap in (.01, 0):
                z = 220-hh-gap
                check((x-70, 0, z), (x+70, 0, z), hh, gap == 0)
        for x, side, back in ((1300, -1, -310), (1100, 1, 303)):
            # The third legacy stop at Y=-327 was hidden behind a closed leaf
            # from the inside. Approach the back of each leaf as well.
            check((x, side*400, 93), (x, side*200, 93), hh, True, back+side*r)
            for dx in (-59.75, 59.75):
                check((x+dx, 0, 93), (x+dx, side*350, 93), hh, bool(hh) or doors)
            if not hh:
                for z in (.5, 219.5):
                    check((x, 0, z), (x, side*350, z), 0, doors)
    # At each frame the rough wall must meet the entire liner and header.
    for x, left, right, header, base in ((800, 1, 0, 2, 3), (1400, 4, 3, 5, 24)):
        for i, y0, y1, z0, z1 in ((left, -61.6, -60, 0, 220),
                                  (right, 60, 61.6, 0, 220), (header, -70, 70, 220, 226)):
            lo, hi = boxes.get(f'UCX_SM_Portals_{i:02}', ((), ()))
            assert len(lo) == len(hi) == 3 and all(abs(a-b) < .0001 for a, b in zip(
                (*lo, *hi), (x-13, y0, z0, x+13, y1, z1))), ('frame', x, i)
        for i, axis, face, edge in ((base, 2, 0, 221.6), (base+1, 1, 0, 61.6),
                                    (base+2, 1, 1, -61.6)):
            key = f'UCX_SM_Fabric_{i:02}'
            assert key in boxes and abs(boxes[key][face][axis]-edge) < .0001, (key, edge)
    width, bottom, top = (60, 0, 220) if doors else (59.5, 1, 219)
    for i, x, y in ((9, 1300, -307), (13, 1100, 300)):
        lo, hi = boxes[f'UCX_SM_Portals_{i:02}']
        assert tuple(lo) == (x-width, y-3, bottom) and tuple(hi) == (x+width, y+3, top)
    windows(boxes, check, expect_sealed)
    return count


def windows(boxes, check, expect_sealed):
    """Original Returns panes leave gaps. A sealed variant must span both apertures."""
    # Verify the complete rectangle, including edges between the point probes.
    for x, key in ((900, '09'), (1100, '10')):
        assert 'UCX_SM_Returns_' + key in boxes, ('missing glass', x)
        lo, hi = boxes['UCX_SM_Returns_' + key]
        w, bottom, top = (70, 100, 240) if expect_sealed else (62.5, 107, 233)
        assert tuple(lo) == (x-w, -300.5, bottom) and tuple(hi) == (x+w, -299.5, top), (x, lo, hi)
        for hh in HEIGHTS:
            # The lower hemisphere meets the projecting sill before the pane.
            contact = -259 + sqrt(RADIUS**2 - (165-(hh-RADIUS)-102)**2) if hh else -299.5
            check((x, 0, 165), (x, -330, 165), hh, True, contact)
            for side in (-1, 1):
                edge = x + side*62.5
                check((edge, 0, 165), (edge, -330, 165), hh, True)
                gap = x + side*65
                check((gap, 0, 165), (gap, -330, 165), hh, bool(hh) or expect_sealed)
            for z in (104, 236):
                check((x, 0, z), (x, -330, z), hh, bool(hh) or expect_sealed)
        for z, plane in ((93, -290), (101, -259), (107, -299.5),
                         (233, -299.5), (240, -290)):
            check((x, 0, z), (x, -330, z), 0, True, plane)


def regressions(boxes, sealed, doors):
    """Fault injections never touch Blender objects or files."""
    faults = 0
    for target, low, high, stop, plane in (
            (660, (704, -67.5, 0), (710, 67.5, 224), 744, 710),
            (1780, (1423, -62.5, 0), (1427, 62.5, 230), 1389, 1423)):
        broken = boxes | {'legacy': (low, high)}
        for hh in HEIGHTS:
            hit = sweep(broken, (790, 0, 93), (target, 0, 93), hh)
            assert hit == (stop if hh else plane, 'legacy'), hit
        faults += 1

    hidden = boxes | {'legacy': ((1235, -329, 0), (1365, -325, 224))}
    assert sweep(hidden, (1300, -400, 93), (1300, -200, 93), 0) == (-329, 'legacy')
    faults += 1
    for key, axis in (('Portals_00', 1), ('Portals_05', 2), ('Portals_09', 1),
                      ('Portals_13', 1), ('Fabric_06', 0), ('Returns_19', 0),
                      ('Returns_20', 0), ('Returns_09', 1), ('Returns_10', 1),
                      ('Sash_00', 1), ('Fabric_00', 0), ('Returns_00', 0), ('Returns_05', 0)):
        name = 'UCX_SM_' + key
        for shift in (None, -.25 if key == 'Returns_00' else .25):
            broken = boxes.copy()
            original = broken.pop(name)
            if shift:
                broken[name] = [[v + (shift if i == axis else 0) for i, v in enumerate(p)]
                                for p in original]
            try:
                audit(broken, sealed, doors)
            except AssertionError:
                faults += 1
            else:
                raise AssertionError(('undetected', name, shift))
    if sealed:
        for x, key in ((900, '09'), (1100, '10')):
            original = ((x-62.5, -300.5, 107), (x+62.5, -299.5, 233))
            broken = boxes | {'UCX_SM_Returns_' + key: original}
            assert sweep(broken, (x+65, 0, 165), (x+65, -330, 165), 0) is None
            try:
                audit(broken, True, doors)
            except AssertionError:
                faults += 1
            else:
                raise AssertionError(('open window edge', key))
    if doors:
        for i, x, y in ((9, 1300, -307), (13, 1100, 300)):
            old = ((x-59.5, y-3, 1), (x+59.5, y+3, 219))
            broken = boxes | {f'UCX_SM_Portals_{i:02}': old}
            assert sweep(broken, (x+59.75, y-50, 165), (x+59.75, y+50, 165), 0) is None
            try:
                audit(broken, True, True)
            except AssertionError:
                faults += 1
            else:
                raise AssertionError(('open door edge', i))
    return faults


def main():
    out, sealed, doors = arguments()
    master = open_master(sealed, doors)
    assert manifest(out) == master
    expected = {}
    for name in NAMES:
        for hull in bpy.data.objects[name].children:
            corners = [(x, -y, z) for x, y, z in
                       (hull.matrix_world @ v.co for v in hull.data.vertices)]
            expected[hull.name] = (list(map(min, zip(*corners))), list(map(max, zip(*corners))))
    boxes = {}
    for name in NAMES:
        _, hulls = load_mesh(name, out)
        for hull in hulls:
            boxes[hull['name']] = hull['min'], hull['max']
    assert len(boxes) == 65 and boxes.keys() == expected.keys()
    for name, bounds in boxes.items():
        # Blender evaluates world transforms in float32; the FBX placement sum
        # uses Python doubles. At X=1400 cm half a float32 ULP is 0.000061 cm.
        assert all(abs(a-b) < .0001 for p, q in zip(bounds, expected[name])
                   for a, b in zip(p, q)), (name, bounds, expected[name])
    count = audit(boxes, sealed, doors)
    faults = regressions(boxes, sealed, doors)
    print(f'PASS UCX geometry only {out.name}: {len(boxes)} boxes, {count} probes '
          f'(185 PostAudit), {faults} faults detected. R34 HH88/90 + rays, cm. '
          'Floor X607..1849 Y+/-54 Z0. Open 120x220 at X800/1400, side clearance '
          '26/6 at Y0/+/-20, stops X641/1815. No UE collision responses tested.')
    if sealed:
        print('Windows: Visibility blocked across both 140 x 140 cm steel frames.')
    else:
        print('AS-IS point ray gaps (cm): both windows Z107..233, 5/7/7.5 below/above/sides.')
    if doors:
        print('Both static side doors: covered the 120 x 220 cm opening.')
    else:
        print('Closed side leaf gaps (cm): 1/1/0.5 below/above/sides.')


if __name__ == '__main__':
    main()

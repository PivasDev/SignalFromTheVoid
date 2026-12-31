"""Assemble the B05/B06 kit once, keeping the checkpoint portal at the shared seam."""
from copy import deepcopy
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[3] / 'ArtSource/Production/Transit'
# Portals and Fabric in the post own both wall skins, jamb and threshold at x=1400.
SEAM = {'Corner_01', 'Corner_03', 'Join_19', 'Wall180_15', 'Portal_03', 'Jamb_03',
        'Sill_03', 'Skirt100_01', 'Skirt117_01', 'Skirt17_01'}
# Move the two outer wall runs out by one bay, and the rear wall back by one bay.
DELTA = {
    (0, -13): {'Wall180_01', 'Skirt186_68_01'},
    (-200, 0): {'Wall180_20', 'Wall180_21', 'Join_21', 'Skirt186_68_08', 'Skirt186_68_09', 'Diagram_01'},
    (200, 0): {'Wall180_22', 'Wall180_23', 'Join_22', 'Skirt186_68_10', 'Skirt186_68_11',
               'FeedBox_03', 'Conduit_03'},
    (0, 200): {'Wall180_17', 'Wall180_18', 'Wall180_19', 'Join_23', 'Join_24',
               'Skirt100_03', 'Skirt100_04', 'Skirt80_01', 'Skirt80_02', 'Skirt200_10'},
    (-200, 200): {'Corner_05'}, (200, 200): {'Corner_06'}}
# The two cabinet fronts face +X. The four control centres are spaced 36 cm
# apart as in ASFVPowerPanel. The two fuses on the back wall remain serviceable.
MOUNTS = {'Relay_01': ((1990, 522.35, 0), 0), 'Relay_02': ((1990, 617.65, 0), 0),
          'Relay_03': ((1792, 877, 0), -90), 'FuseBank_01': ((1693, 877, 0), -90),
          'FuseBank_02': ((1891, 877, 0), -90),
          'Grille_01': ((1800, -33, 161), 90),
          'Diagram_02': ((3087, -90, 163), 90), 'Grille_05': ((3070, 290, 42), -90),
          'Fluorescent_06': ((2202, 570, 320), 90),
          'Leaf_03': ((1416, 58, 0), 270), 'Lever_03': ((1518.3, 58, 95), 270),
          'Leaf_01': ((2231.3, 312, 0), 0), 'Lever_01': ((2231.3, 422, 99), 0)}


def parts(stage):
    layout = json.loads((SOURCE/'Layout.json').read_text(encoding='utf8'))
    assert len(layout['items']) == 307 and len(layout['decals']) == 30
    assert layout['originUE'] == [1400, 100, 0]
    assert len(set(r['id'] for r in layout['items'])) == 307
    assert SEAM | set(MOUNTS) | set().union(*DELTA.values()) <= set(r['id'] for r in layout['items'])
    for original in layout['items']:
        row = deepcopy(original)
        name = row['id']
        if name in SEAM:
            continue
        row['at'] = [x+y for x, y in zip(row['at'], layout['originUE'])]
        for (dx, dy), group in DELTA.items():
            if name in group:
                row['at'][0] += dx
                row['at'][1] += dy
        # Recess the first bay for the reverse switch, whose action plane is
        # at y=-90. Extend the actual floor and soffit to close that pocket.
        if name in ('Floor_01', 'Ceiling_01'):
            row['at'][1] -= 6.5
            row['scale'] = (1., 1.065, 1.)
        if name in MOUNTS:
            row['at'], row['yaw'] = MOUNTS[name]
        if name in ('Sill_01', 'Sill_02', 'Sill_04', 'Sill_05'):
            # GTX leaves have 2.5 mm clearance at Z=0. Keep the 10 sill
            # 1 mm above the floor, clear of the closed and restoring poses.
            row['at'][2] -= 1.7 if name == 'Sill_04' else 1.5
        if name in ('Leaf_03', 'Lever_03'):
            row['tag'] = 'Gate05'
            if name == 'Leaf_03':
                row['scale'] = (1, .93, .967)
        if row['key'] == 'Pane':
            row['scale'] = (1, 144/134, 144/134)
            row['at'][2] = 168-168*144/134
        if name == 'Grille_01':
            row['tag'] = 'Speaker17'
        if name == 'Leaf_04':
            row['tag'] = 'Gate10'
        if name == 'Wheel_01':
            row['tag'] = 'Wheel10'
        if stage == 'full':
            if name == 'Leaf_02':
                row.update(at=(2769, -112, 0), yaw=180, tag='Door07')
            if name == 'Lever_02':
                row.update(at=(2769, -222, 99), yaw=180, tag='Handle07')
            if name == 'Leaf_04':
                row.update(at=(3216, 58, 0), yaw=270, scale=(1, .93, .967))
            if name == 'Wheel_01':
                row.update(at=(3274.22, 49.82, 129.58), yaw=270)
        yield row

    def add(key, point, yaw=0, tag=''):
        return dict(id=f'PW_{key}_{point[0]}_{point[1]}_{yaw}', key=key, at=point, yaw=yaw, tag=tag, swap={})

    for x in (1700, 1900, 2100, 2300, 2500):
        for y in (400, 600, 800):
            if x in (1700, 2500) or y == 800:
                yield add('Floor', (x, y, 0))
                yield add('Ceiling', (x, y, 320))
    for x, yaw in ((1600, 0), (2600, 180)):
        sign = 1 if x == 1600 else -1
        yield add('Wall180', (x, 800, 0), yaw)
        yield add('Join', (x, 700, 0), yaw)
        yield add('Wall180', (x+sign*100, 900, 0), -90)
        yield add('Join', (x+sign*200, 900, 0), -90)
        yield add('Skirt200', (x+sign*10, 800, 0), yaw)
        yield add('Skirt200', (x+sign*100, 890, 0), -90)
        yield add('Skirt200', (x+sign*100, 310, 0), 90)
    yield add('Fluorescent', (1795, 654, 320), 0, 'Permanent')
    yield add('Fluorescent', (2411, 738, 320), 0, 'Permanent')
    yield add('GuardLamp', (1610, 738, 203), 0, 'ReserveLamp')
    yield add('Inspection', (2590, 401, 143), 180)
    yield add('Grille', (2590, 401, 51), 180)
    for y, section in ((636, 'Relay'), (735, 'FuseBank'), (834, 'Relay')):
        yield add(section, (2575, y, 0), 180)
    for x in (2168, 2379):
        yield add('Inspection', (x, 890, 143), -90)
        yield add('Grille', (x, 890, 49), -90)

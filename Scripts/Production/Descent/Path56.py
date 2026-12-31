"""Walk inputs, collision controls and expected visibility targets."""
from CheckAnchors import read_spec


def entry():
    return [('look', 0, 0, 'Lift'), ('walk', 55, 22), ('aim', 'Lift.Doors', 'Doors'),
            ('aim', 'Lift.Stop', 'Stop'), ('walk', 114, 0), ('walk', 434, 0),
            ('look', -11, -2, 'Reception'), ('look', 0, 0, ''), ('walk', 650, 0),
            ('aim', 'Lift.Intercom', 'Intercom'), ('walk', 650, 57),
            ('aim', 'Reception.Latch', 'Latch'), ('aim', 'Reception.CardReader', 'Reader'),
            ('walk', 650, 0), ('walk', 1050, 0), ('look', -91, -6, 'Post'),
            ('walk', 1050, -117), ('aim', 'Security.Dock', 'Dock'), ('aim', 'Security.ReturnBox', 'Seal'),
            ('walk', 1050, 0), ('walk', 1300, 0), ('walk', 1300, -598),
            ('look', -139, -2, 'Office'), ('walk', 1002, -598), ('walk', 1002, -669),
            ('aim', 'Security.CCTV', 'Monitor'), ('walk', 1110, -669),
            ('aim', 'Security.Lamp', 'Lamp'), ('walk', 1300, -598), ('walk', 1300, 0),
            ('walk', 1525, 0)]


def route(stage, edges=False):
    steps = entry()
    if stage != 'entry':
        steps[20:20] = [('look', 0, 6, 'GateSign')]
        steps = steps[:-1] + [
            ('aim', 'Transit.Gate.Front', 'Gate05'), ('walk', 1525, 0),
            ('aim', 'Transit.Gate.Rear', 'Gate05Rear'), ('walk', 1570, 0), ('walk', 1588, 100),
            ('look', -2, -2, 'Transit'), ('walk', 1692, 54), ('look', 13.33, -1.02, 'MainHall'),
            ('walk', 1800, 138), ('look', -90, 1, 'Source17'),
            ('aim', 'Transit.Speaker', 'Speaker'), ('walk', 2135, 102),
            ('look', 77, 9, 'PowerDoor'), ('walk', 2300, 100),
            ('look', 90, 0, 'PowerEntry'), ('walk', 2300, 446), ('look', 142, -4, 'Power'),
            ('walk', 2240, 570), ('aim', 'Power.Feeder', 'Board'),
            ('aim', 'Power.Feeder.Main', 'Main'), ('aim', 'Power.Feeder.Comms', 'Comms'),
            ('aim', 'Power.Feeder.Light', 'Light'), ('aim', 'Power.Feeder.Reset', 'Reset'),
            ('walk', 2240, 743), ('look', -146, -7, 'Banks'), ('walk', 2300, 570),
            ('walk', 2300, 431), ('look', -90, 0, 'PowerBack'), ('walk', 2300, 100),
            ('walk', 2588, 103), ('walk', 2680, 209), ('look', -84, 11, 'LinkDoor'),
            ('walk', 2700, 100), ('walk', 2950, 100),
            ('look', 180, 0, 'TransitBack'), ('walk', 2694, 136), ('look', -171.44, -1.12, 'BackHall'),
            ('walk', 2600, 100),
            ('walk', 1590, 100), ('walk', 1570, 0)]
    steps += [('walk', 1225, 0), ('look', 180, 0, 'Return'), ('walk', 455, 0),
              ('look', 180, 0, 'Reverse'), ('walk', 0, 0)]
    if edges:
        for y in (-24, 24):
            # Leave clearance for the latch side of the open code-owned leaf.
            inner = 19 if y > 0 and stage != 'entry' else y
            steps.extend([('walk', 100, y), ('walk', 1030, y), ('walk', 1510, inner),
                          ('walk', 1030, y), ('walk', 95, y)])
    steps += [('walk', 0, 0), ('look', 0, 0, 'Home')]
    return steps


def film_interval(stage, shots, frames):
    # The short extension reel begins at the switch and ends on the reverse view.
    if stage == 'power':
        return shots['Gate05'], shots['BackHall']
    return 95, 94+frames


def gates(stage):
    doors = [(195, 0, 0), (800, 0, 0), (1300, -300, 1), (1400, 0, 0)]
    if stage != 'entry':
        doors.extend([(2300, 300, 1), (2800, 100, 0)])
    return doors


def gate_cases(stage):
    for x, y, axis in gates(stage):
        for half in (88., 56.):
            for side in (-1, 1):
                for offset in (-30, -25, -20, 0, 20, 25, 30):
                    yield x, y, axis, half, side, offset


def windows(stage):
    for x in ((700, 900, 1100) if stage == 'entry' else (700, 900, 1100, 1900, 2100)):
        width, centre = (70, 170) if x in (900, 1100) else (72, 168)
        for dx in (-width+.2, -65., 0., 65., width-.2):
            for dz in (-width+.2, -63., 0., 63., width-.2):
                for side in (-1, 1):
                    yield x+dx, -300 if x < 1400 else 300, centre+dz, side


def targets(stage):
    points = {k: v for k, v in read_spec(stage).items() if v[2] != 0}
    if stage != 'entry':
        # The door hinge and panel root are not themselves their controls.
        points['Ch01.Transit.Gate.Front'] = (1382, -90, 121, 180)
        points['Ch01.Transit.Gate.Rear'] = (1421, -90, 121, 0)
        for key, offset in (('Main', -54), ('Comms', -18), ('Light', 18), ('Reset', 54)):
            points['Ch01.Power.Feeder.'+key] = (2078, 570+offset, 132, 0)
    return points

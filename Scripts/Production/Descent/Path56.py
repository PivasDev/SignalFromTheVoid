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
    steps += [('walk', 1225, 0), ('look', 180, 0, 'Return'), ('walk', 455, 0),
              ('look', 180, 0, 'Reverse'), ('walk', 0, 0)]
    if edges:
        for y in (-24, 24):
            steps.extend([('walk', 100, y), ('walk', 1510, y), ('walk', 95, y)])
    steps += [('walk', 0, 0), ('look', 0, 0, 'Home')]
    return steps


def gates(stage):
    return [(195, 0, 0), (800, 0, 0), (1300, -300, 1), (1400, 0, 0)]


def gate_cases(stage):
    for x, y, axis in gates(stage):
        for half in (88., 56.):
            for side in (-1, 1):
                for offset in (-30, -25, -20, 0, 20, 25, 30):
                    yield x, y, axis, half, side, offset


def windows(stage):
    for x in (700, 900, 1100):
        width, centre = (72, 168) if x == 700 else (70, 170)
        for dx in (-width+.2, -65., 0., 65., width-.2):
            for dz in (-width+.2, -63., 0., 63., width-.2):
                for side in (-1, 1):
                    yield x+dx, -300, centre+dz, side


def targets(stage):
    return {k: v for k, v in read_spec(stage).items() if v[2] != 0}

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


def route(stage, edges=False, staff=False, vector=False, duty=False):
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
    if stage == 'full':
        steps = chapter(steps)
        if vector:
            start = steps.index(('aim','Security.Dock','Dock')) + 1
            steps[start:start] = [('walk',995,-181),('look',-90,-25,'Cradle'),
                                  ('look',-84,-6,'CounterView'),('instrument','Scan',48),
                                  ('instrument','Tune',46),('instrument','Record',36),
                                  ('instrument','Trace',42),('instrument','Line',36),
                                  ('instrument','Lowered',23),('walk',1050,-117)]
        if duty:
            # Stay clear of both legs of each Recast path and pass through the
            # 120 cm junction aperture centred on Y=100.
            start = steps.index(('look',89,-5,'Choice')) + 1
            steps[start:start] = [
                ('duty','DutyIdle',44),('duty','StopPalm',60),
                ('walk',2868,-21),('look',85,-7,'StandOff'),
                ('duty','Post->Block',0),('duty','Block',71),
                ('duty','Block->Post',0),('duty','StandDown',34),
                ('walk',2848,101),('walk',2700,100),('walk',2700,216),('look',-26,-8,'Approach'),
                ('duty','Post->Listen',0),('duty','Wait',23),
                ('walk',2510,107),('walk',1970,100),('walk',1906,169),
                ('look',-133,-11,'SpeakerVisit'),('duty','SpeakerHand',87),
                ('duty','Listen->Post',0),('duty','HomePost',25),
                ('walk',2100,104),('walk',2700,100),('walk',2848,101),('walk',2936,73),
                ('look',112,-6,'Returned'),('duty','DutyAfter',37)]
        if staff:
            start = steps.index(('aim','Comms.Socket.Selector','Selector')) + 1
            steps[start:start] = [('walk',2880,180), ('nav','Listen',0), ('nav','Post',0),
                                  ('walk',2936,73)]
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


def chapter(steps):
    first = steps.index(('aim', 'Security.ReturnBox', 'Seal')) + 1
    steps[first:first] = [('walk', 1142, -174), ('match', 'Before', 1), ('match', '', 0)]
    fork = steps.index(('look', -84, 11, 'LinkDoor')) + 1
    # Return through the post after the report. Visit every branch again on
    # the way back from the room and finish in the lift without a cut.
    steps[fork:] = [
        ('walk',2700,100), ('walk',2700,-225), ('look',-128,-4,'Exchange'),
        ('walk',2590,-412), ('look',-41,-6,'Cables'), ('walk',2353,-566),
        ('look',-100,-6,'Desk'), ('walk',2300,-673), ('aim','Comms.Reader','Printer'),
        ('issue',0,0), ('look',-90,-10,'Report'), ('walk',2166,-611),
        ('aim','Comms.Return.Button','Button08'), ('walk',2166,-600),
        ('look',180,5,'LoopDoor'), ('walk',1868,-600), ('look',179,-2,'Shortcut'),
        ('walk',1552,-600), ('look',177,-3,'OfficeDoor'), ('walk',1300,-600),
        ('look',99,0,'WayBack'), ('walk',1300,-110), ('walk',1142,-174),
        ('match','After',1), ('match','',0), ('walk',1198,0), ('walk',1570,0),
        ('walk',1588,100), ('walk',2570,100), ('look',0,-2,'Junction'),
        ('walk',2848,101), ('walk',2936,73), ('look',89,-5,'Choice'),
        ('walk',3000,150), ('aim','Staff.Operator','Staff'), ('aim','Comms.Socket','Socket'),
        ('aim','Comms.Socket.Selector','Selector'),
        ('walk',3060,0), ('look',0,2,'Gate10'), ('aim','Housing.Gate.Front','Drive'),
        ('walk',3368,0), ('aim','Housing.Gate.Rear','Inner10'), ('walk',3368,121),
        ('look',-22,0,'AirLock'), ('walk',3420,0), ('look',0,-3,'Apartment'),
        ('walk',3786,0), ('look',-12,-6,'Home214'), ('walk',3920,0),
        ('look',-53,-15,'Bed'), ('look',95,-13,'Table'), ('look',-6,-4,'Uniform'),
        ('walk',4050,0), ('look',20,-1,'Number'), ('aim','Housing.Exit','Confirm'),
        ('look',171,-7,'RoomBack'), ('walk',3820,0), ('walk',3490,0),
        ('look',180,0,'LockBack'), ('walk',3370,0), ('walk',3030,0),
        ('walk',2932,100), ('look',180,0,'TransitBack'), ('walk',2700,100),
        ('walk',2700,-377), ('walk',2520,-574), ('walk',2170,-600), ('walk',1537,-600),
        ('walk',1294,-600), ('look',0,0,'LoopBack'), ('walk',1750,-600), ('walk',2180,-600),
        ('walk',2582,-521), ('walk',2700,-364), ('look',90,1,'ExchangeBack'),
        ('walk',2700,100), ('walk',2694,136), ('look',-171.44,-1.12,'BackHall'),
        ('walk',2600,100), ('walk',1590,100), ('walk',1570,0)]
    return steps


def film_interval(stage, shots, frames):
    # The short extension reel begins at the switch and ends on the reverse view.
    if stage == 'power':
        return shots['Gate05'], shots['BackHall']
    if stage == 'full':
        if 'DutyIdle' in shots:
            return shots['DutyIdle'], shots['DutyAfter']
        if 'Cradle' in shots:
            return shots['Dock'], shots['Lowered']
        return 95, shots['Confirm']
    return 95, 94+frames


def gates(stage):
    doors = [(195, 0, 0), (800, 0, 0), (1300, -300, 1), (1400, 0, 0)]
    if stage != 'entry':
        doors.extend([(2300, 300, 1), (2800, 100, 0)])
    if stage == 'full':
        doors.extend([(2700,-100,1), (2000,-600,0), (1400,-600,0), (3200,0,0), (3600,0,0)])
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
    if stage == 'full':
        points['Ch01.Comms.Return.Button'] = (2034,-702,128,0)
        points['Ch01.Comms.Socket.Selector'] = (3000,239,94,-90)
        points['Ch01.Housing.Gate.Front'] = (3182,-78,121,180)
        points['Ch01.Housing.Gate.Rear'] = (3221,-78,121,0)
    return points

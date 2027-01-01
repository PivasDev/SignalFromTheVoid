"""Ordinary Python. No editor or GPU required."""
import math
import unittest

import Path56
from RouteProof56 import crossings, line_clearance, open_leaf_clearances


def row(x, y):
    return {'x':x, 'y':y, 'frame':1}


class TestRoute(unittest.TestCase):
    def test_visit_targets(self):
        for stage in ('entry','power','full'):
            plan = Path56.route(stage)
            sights = {'Ch01.'+step[1] for step in plan if step[0]=='aim'}
            self.assertEqual(sights,set(Path56.targets(stage)))
            self.assertEqual(len([s for s in plan if s[0]=='aim']),len(sights))

    def test_selector(self):
        self.assertEqual(Path56.targets('full')['Ch01.Comms.Socket.Selector'], (3000,239,94,-90))
        self.assertEqual([s[1] for s in Path56.route('full', staff=True) if s[0]=='nav'], ['Listen','Post'])

    def test_receiver_fixture(self):
        plan = Path56.route('full', vector=True)
        self.assertEqual([s[1] for s in plan if s[0]=='instrument'],
                         ['Scan','Tune','Record','Trace','Line','Lowered'])
        shots = {'Cradle':238,'Dock':151,'Lowered':529,'Confirm':1200}
        self.assertEqual(Path56.film_interval('full',shots,1500),(151,529))
        self.assertEqual(len(crossings([row(0,0)]+[row(*s[1:3]) for s in plan if s[0]=='walk'])),11)

    def test_staff_sight(self):
        target = Path56.targets('full')['Ch01.Staff.Operator']
        self.assertGreater(line_clearance((3000,150,162),target),10)
        self.assertLess(line_clearance((2936,73,162),target),0)
        self.assertEqual(line_clearance((2920,180),(2920,180)),6)

    def test_open_leaves(self):
        for bad in ((1450,24), (3220,22), (2000,-570), (1999,-631), (math.nan,0)):
            with self.assertRaises(ValueError):
                open_leaf_clearances([row(*bad)])
        distances = open_leaf_clearances([row(1417,19),row(2000,-600),row(3240,0)])
        self.assertEqual(distances,dict(gate05=2,gate10=21,left08=29,right08=29))

    def test_directed_passage(self):
        samples = [row(0,0)] + [row(*s[1:3]) for s in Path56.route('full') if s[0]=='walk']
        self.assertEqual(len(crossings(samples)),11)
        with self.assertRaisesRegex(ValueError,'Incomplete round trip'):
            crossings(samples[:samples.index(row(4050,0))+1])
        with self.assertRaisesRegex(ValueError,'Jamb hit'):
            crossings(samples+[row(150,28),row(207,28)])

    def test_film_ranges(self):
        shots = {'Gate05':500,'BackHall':899,'Confirm':1200}
        self.assertEqual(Path56.film_interval('entry',shots,1500),(95,1594))
        self.assertEqual(Path56.film_interval('power',shots,1500),(500,899))
        self.assertEqual(Path56.film_interval('full',shots,1500),(95,1200))


if __name__ == '__main__':
    unittest.main()

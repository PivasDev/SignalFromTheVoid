"""CPU-only checks. Replay the geometry of the Recast polylines, including pivots."""
import math
import unittest

from Footwork56 import Motion, TRACKS, STAND, world, local, V
from Path56 import route, film_interval, targets
from DutyPath56 import LEGS
from RouteProof56 import crossings

POINTS = {'Post->Listen':[(2880,180),(2850,114),(1824,57),(1800,40)],
          'Post->Block':[(2880,180),(3120,0)]}


def row(leg):
    a,b=leg.split('->')
    line=POINTS[leg] if leg in POINTS else POINTS[b+'->'+a][::-1]
    return dict(points=[[*p,10] for p in line],length_cm=sum(math.dist(x,y) for x,y in zip(line,line[1:])))


class Footwork(unittest.TestCase):
    def test_support(self):
        for leg in LEGS:
            m=Motion(leg,row(leg))
            last=m.pose(0)
            for i in range(4*m.frames+1):
                f=i/4.
                xy,yaw=m.pose(f)
                self.assertLessEqual(math.dist(xy,last[0]),V/4.+.001)
                self.assertLess(abs(math.remainder(yaw-last[1],360)),3.6)
                last=xy,yaw
                self.assertTrue(m.support(1,f) or m.support(-1,f))
                for s in (-1,1):
                    for y in m.support(s,f):
                        pos=m.sole(s,f,y)
                        if i and y in m.support(s,f-.25):
                            self.assertEqual(pos,m.sole(s,f-.25,y))
                        self.assertLess(math.dist(world(xy,yaw,local(xy,yaw,pos)),pos),.00001)
            self.assertEqual(m.pose(0),(tuple(row(leg)['points'][0][:2]),STAND[m.origin][1]))
            self.assertAlmostEqual(math.remainder(m.pose(m.frames)[1]-STAND[m.dest][1],360.),0.)

    def test_first_turn_before_step(self):
        # The first nine ticks on the old return translated the heels ~46 cm.
        m=Motion('Listen->Post',row('Listen->Post'))
        self.assertTrue(all(m.pose(i)[0]==(1800,40) for i in range(m.start+1)))
        self.assertLess(abs(math.remainder(m.pose(m.start)[1]-m.dir0,360.)),.001)
        self.assertAlmostEqual(math.dist(m.pose(m.start+1)[0],m.pose(m.start)[0]),V)

    def test_reject_bad_routes(self):
        for line in ([],[[0,0,10]],[[0,0,10],[0,0,10]],[[0,0,10],[10,100,10]]):
            with self.assertRaises(ValueError):
                Motion('Post->Block',dict(points=line,length_cm=25.))

    def test_coverage(self):
        plan = route('full',duty=True)
        self.assertEqual([s[1] for s in plan if s[0]=='duty' and '->' in s[1]],list(TRACKS))
        self.assertEqual({'Ch01.'+s[1] for s in plan if s[0]=='aim'},set(targets('full')))
        trace=[{'x':0,'y':0}]+[{'x':s[1],'y':s[2]} for s in plan if s[0]=='walk']
        self.assertEqual(len(crossings(trace)),11)
        self.assertEqual(film_interval('full',dict(DutyIdle=151,DutyAfter=911,Confirm=1234),1250),(151,911))


if __name__=='__main__':
    unittest.main()

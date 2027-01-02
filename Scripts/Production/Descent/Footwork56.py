"""Plant intervals on the four checked review paths. Distances in cm, times in 30 Hz frames."""
from math import ceil, cos, degrees, radians, remainder, sin

from DutyPath56 import Rail, SPEED, turn

TRACKS = {'Post->Block':'ToGate','Block->Post':'GateReturn',
          'Post->Listen':'ToSpeaker','Listen->Post':'SpeakerReturn'}
STAND = {'Post':('Idle',-90.,10.1,2.57),'Block':('Intercept',180.,15.6,6.9),
         'Listen':('Search',-90.,11.6,-6.4)}
V = SPEED/30.


def world(center,yaw,local):
    c,s = cos(radians(yaw)),sin(radians(yaw))
    x,y = local[:2]
    return center[0]+s*x-c*y,center[1]-c*x-s*y


def local(center,yaw,point):
    c,s = cos(radians(yaw)),sin(radians(yaw))
    a,b = (x-y for x,y in zip(point[:2],center))
    return s*a-c*b,-c*a-s*b


def rotation_steps(first,last):
    return max(2,ceil(abs(remainder(last-first,360.))/32.))


class Motion:
    """Two steps of support always overlap. Turn in place before walking away."""
    def __init__(self,leg,row):
        self.leg = leg
        self.origin,self.dest = leg.split('->')
        self.rail = Rail(row)
        self.initial,first,_,_ = STAND[self.origin]
        self.final,last,_,_ = STAND[self.dest]
        self.pace = 'Return' if self.dest=='Post' else 'Investigate'
        self.y0,self.y1 = first,last
        self.dir0 = self.rail.sample(0.)[1]
        self.dir1 = self.rail.sample(self.rail.length)[1]
        self.turn0 = rotation_steps(first,self.dir0)
        self.turn1 = rotation_steps(self.dir1,last)
        self.start = (self.turn0+1)*11
        self.end = self.start+self.rail.length/V
        self.frames = ceil(self.end)+(self.turn1+1)*11+3
        self.steps = ceil(self.rail.length/69.)
        self.step = (self.end-self.start)/self.steps
        self.spots = {-1:[],1:[]}
        # First foot to move turns away from, rather than across, the standing leg.
        side = -1 if remainder(self.dir0-first,360.)>0. else 1
        for sign in (-1,1):
            self.station(sign,self.origin,-20.)
        for k in range(1,self.turn0+1):
            yaw = turn(first,self.dir0,k/self.turn0)
            self.plant(side,11*k,self.rail.xy[0],yaw,10.2,0.,0.,False)
            side *= -1
        for k in range(self.steps):
            f = self.start+self.step*k
            xy,yaw,_ = self.rail.sample((k+.5)*self.step*V)
            self.plant(side,f,xy,yaw,8.08,0.,0.,True)
            side *= -1
        for k in range(self.turn1):
            yaw = turn(self.dir1,last,k/self.turn1)
            self.plant(side,self.end+11*k,self.rail.xy[-1],yaw,10.2,0.,0.,False)
            side *= -1
        self.station(side,self.dest,self.end+self.turn1*11)
        self.station(-side,self.dest,self.end+(self.turn1+1)*11)
        events = sorted((p['down'],s,i) for s,foot in self.spots.items() for i,p in enumerate(foot) if i)
        for t,s,i in events:
            opposite = [p for p in self.spots[-s] if p['down']<t][-1]
            opposite['up'] = t+2.
        for foot in self.spots.values():
            foot[0]['up'] = foot[1]['down']-8.
            foot[-1]['up'] = self.frames+1

    def station(self,side,where,f):
        _,yaw,width,offset = STAND[where]
        pos = self.rail.xy[0 if where==self.origin else -1]
        self.plant(side,f,pos,yaw,width,offset,.112*side,False)

    def plant(self,side,f,xyz,yaw,width,offset,toe,walking):
        xy = world(xyz,yaw,(width*side,offset*side))
        self.spots[side].append(dict(down=round(f),up=self.frames+1,xy=xy,
                                     yaw=yaw-degrees(toe),walking=walking))

    def pose(self,f):
        # Presentation receives 30 Hz transforms. Interpolate the actual two
        # samples at corners and the final short stride for subframe tests.
        t = f-int(f)
        if t:
            a,r = self.pose(int(f))
            b,s = self.pose(int(f)+1)
            return tuple(x+t*(y-x) for x,y in zip(a,b)),r+t*remainder(s-r,360.)
        if f<=self.start:
            return self.rail.xy[0],turn(self.y0,self.dir0,(f-3)/(self.start-11))
        if f>=self.end:
            return self.rail.xy[-1],turn(self.dir1,self.y1,(f-self.end)/(self.turn1*11))
        xy,yaw,_ = self.rail.sample((f-self.start)*V)
        return xy,yaw

    def phase(self,f):
        return (f-self.start)/self.step

    def stance(self,side,f):
        current = self.spots[side]
        i = max(i for i,p in enumerate(current) if p['down']<=f)
        a = current[i]
        if f<=a['up']:
            return a,None,0.
        b = current[i+1]
        return a,b,(f-a['up'])/(b['down']-a['up'])

    def support(self,side,f):
        p,q,_ = self.stance(side,f)
        if q:
            return ()
        if not p['walking']:
            return (-20.,7.)
        result = []
        if f-p['down']>=3.:
            result.append(-20.)
        if p['up']-f>=5.:
            result.append(7.)
        return result

    def sole(self,side,f,end):
        p,_,_ = self.stance(side,f)
        return world(p['xy'],p['yaw'],(side*(.37 if end>0 else -.37),end))

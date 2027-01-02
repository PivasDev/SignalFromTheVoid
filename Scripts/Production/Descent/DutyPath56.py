"""Distance-driven display samples along the editor or game Recast polylines.

No decisions or game state. Test fixtures feed transforms and animation times.
"""
import math

SPEED = 140.
STATES = ('Idle', 'Investigate', 'Challenge', 'Intercept', 'Search', 'Return')
LEGS = ('Post->Block','Block->Post','Post->Listen','Listen->Post')
CUES = ('DutyIdle','StopPalm','Block','StandDown','Crossing','SpeakerHand','Passing','DutyAfter')


def heading(a,b):
    return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))


def turn(a,b,fraction):
    t = max(0.,min(1.,fraction))
    return a + math.remainder(b-a,360.)*t*t*(3.-2.*t)


class Rail:
    def __init__(self,row):
        self.xy = [tuple(p[:2]) for p in row['points']]
        self.segments = [(a,b,math.dist(a,b)) for a,b in zip(self.xy,self.xy[1:])]
        self.length = sum(s[2] for s in self.segments)
        if (len(self.xy)<2 or not all(s[2]>.01 for s in self.segments)
                or abs(self.length-row['length_cm'])>.5):
            raise ValueError('Broken or non-level staff path')

    def at(self,distance):
        d = max(0.,distance)
        for a,b,n in self.segments:
            if d <= n:
                return tuple(start+(end-start)*d/n for start,end in zip(a,b))
            d -= n
        return self.xy[-1]

    def sample(self,distance):
        s = min(self.length,max(0.,distance))
        # Smooth the facing through a corner, keep the centre on the checked path.
        yaw = heading(self.at(s-28.), self.at(s+28.))
        return self.at(s),yaw,s/SPEED


def verify(report, samples, navigation):
    if set(report['restored'])!=set(STATES) or len(report['restored'])!=len(STATES):
        raise ValueError('Incomplete restoration test')
    if set(report['poses'])!=set(STATES) or list(report['legs'])!=list(LEGS):
        raise ValueError('Incomplete staff motion review')
    if (report['minPlayerCm']<68. or report['rootDriftCm']>.1 or report['minHandGapCm']<=0.
            or (report['minDeviceGapCm'] is not None and report['minDeviceGapCm']<=0.)):
        raise ValueError('Staff and player overlap or moving animation root')
    positions = {int(row['frame']):(float(row['x']),float(row['y'])) for row in samples}
    goals = navigation.get('projected', navigation.get('goals'))
    for leg in LEGS:
        data = report['legs'][leg]
        a,b = leg.split('->')
        rail = Rail(data['polyline'])
        if (math.dist(rail.xy[0],goals[a][:2])>.01 or math.dist(rail.xy[-1],goals[b][:2])>.01
                or ('routes' in navigation and navigation['routes'][leg]!=data['polyline'])):
            raise ValueError('Motion does not follow the recorded path '+leg)
        track = data['samples']

        from Footwork56 import Motion
        m = Motion(leg,data['polyline'])
        if len(track)!=m.frames+1 or len(data['contacts'])!=len(track):
            raise ValueError('Incomplete motion coverage '+leg)
        for i,(frame,x,y,seconds,yaw) in enumerate(track):
            point,facing = m.pose(i)
            if (frame!=track[0][0]+i or math.dist(point,(x,y))>.02
                    or math.dist(positions[frame],(x,y))<68.
                    or abs(math.remainder(facing-yaw,360.))>.01 or abs(seconds-i/30.)>.0001):
                raise ValueError('Unexpected stride or position '+leg)
            support = [(s,end) for s in (-1,1) for end in m.support(s,i)]
            probes = data['contacts'][i]
            if not support or support!=[(row[0],row[1]) for row in probes]:
                raise ValueError('Missing supporting foot')
            for s,end,px,py,pz in probes:
                delta = math.dist((*m.sole(s,i,end),0.),(px,py,pz))
                if not math.isfinite(delta) or delta>.45:
                    raise ValueError(f'Sliding sole {leg} frame {i}, {delta:.4f} cm')


def worst_contact(report):
    from Footwork56 import Motion
    worst = {}
    for leg,data in report['legs'].items():
        m = Motion(leg,data['polyline'])
        errors = [math.dist((*m.sole(s,i,end),0.),(x,y,z))
                  for i,probes in enumerate(data['contacts']) for s,end,x,y,z in probes]
        worst[leg] = dict(samples=len(errors),driftCm=round(max(errors),5))
    return worst

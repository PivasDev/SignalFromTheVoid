"""Pose the placed BP_Duty for visual review. Only the GTX controller decides when and where to go."""
import json
import math
import unreal as u

import CheckAnchors
from DutyPath56 import STATES, SPEED, turn
from Footwork56 import TRACKS, Motion
from Mode56 import ROOT

# Wrist coordinates in the rig's local axes at restore, in cm.
REFERENCE = {'Idle':(-23.62,5.23,86.29),'Challenge':(-32.98,30.57,144.1),
             'Intercept':(-13.93,21.5,114.67),'Search':(-7.23,45.92,118.24),
             'Investigate':(-25.82,-10.44,83.3),'Return':(-23.37,26.91,87.09)}
R = u.Rotator
V = u.Vector


class Uniform:
    def __init__(self,world):
        self.actor, = u.GameplayStatics.get_all_actors_with_tag(world,'Duty01')
        self.mesh, = self.actor.get_components_by_class(u.SkeletalMeshComponent)
        assert self.mesh.get_skinned_asset().get_name()=='SK_Officer' and self.mesh.get_num_bones()==26
        assert self.mesh.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        self.clips = {k:self.actor.get_editor_property('Pose'+k) for k in STATES}
        assert all(v.get_name()=='DA_Officer_'+k for k,v in self.clips.items())
        self.action = None

    def OnDuty(self,State,bRestoring):
        if self.action!=State or bRestoring:
            clip = self.clips[State]
            self.mesh.play_animation(clip,False)
            self.mesh.stop()
            self.action = State
            # A restored challenge is already holding the stop sign.
            self.sample(25./30. if bRestoring and State=='Challenge' else 0.)

    def sample(self,seconds):
        self.mesh.set_position(seconds,False)
        assert abs(self.mesh.get_position()-seconds) < .001


class Review:
    """Feed animation, pose and transform fixtures independently of game facts."""
    def __init__(self,walk):
        self.uniform = Uniform(walk.world)
        self.actor = self.uniform.actor
        self.mesh = self.uniform.mesh
        spec = CheckAnchors.read_spec()
        self.goal = {k:spec['Ch01.Staff.'+k] for k in ('Post','Listen','Block')}
        assert math.dist(self.actor.get_actor_location().to_tuple(),self.goal['Post'][:3])<.01
        self.nav = walk.navigation
        if 'routes' not in self.nav:
            # Editor navigation query has no world in PIE. Read the independent
            # audit, check its endpoints against this play world, then sweep here.
            self.nav = json.loads((ROOT/'Saved/Descent56/Navigation.json').read_text(encoding='utf8'))
            for k,xyz in walk.navigation['goals'].items():
                assert math.dist(xyz[:2],self.nav['projected'][k][:2])<.01
        self.report = dict(minPlayerCm=1.e6,minHandGapCm=1.e6,minDeviceGapCm=None,rootDriftCm=0.,poses=[],restored={},legs={})
        self.last = self.actor.get_actor_location()
        self.rest = 0
        self.pending = None
        self.motion = {name:self.actor.get_editor_property('Pose'+name) for name in TRACKS.values()}
        self.mesh.set_editor_property('visibility_based_anim_tick_option',
            u.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        self.uniform.clips.update(self.motion)

    def restore_checks(self,frame):
        # Before the player leaves the lift. Apply twice and read the skeleton
        # on the following ticks, in the intended anchor frame. No gameplay events.
        states = ('Challenge','Intercept','Investigate','Search','Return','Idle')
        if frame<0 or frame>=4*len(states):
            return
        state = states[frame//4]
        where = {'Search':'Listen','Return':'Listen','Intercept':'Block'}.get(state,'Post')
        x,y,z,yaw = self.goal[where]
        if frame%2==0:
            self.actor.set_actor_location_and_rotation(V(x,y,z),R(yaw=yaw),False,True)
            self.uniform.OnDuty(state,True)
        else:
            assert not self.mesh.is_playing()
            pos = self.actor.get_actor_location().to_tuple()
            assert math.dist(pos,(x,y,z))<.01 and abs(math.remainder(self.actor.get_actor_rotation().yaw-yaw,360.))<.01
            hand = self.mesh.get_socket_transform('hand_r',u.RelativeTransformSpace.RTS_COMPONENT)
            point = hand.translation.to_tuple()
            assert math.dist(point,REFERENCE[state])<.16,(state,point)
            saved = dict(where=where,hand=list(point),time=self.mesh.get_position(),position=list(pos),yaw=yaw)
            other = self.report['restored'].setdefault(state,saved)
            assert math.dist(point,other['hand'])<.002 and abs(saved['time']-other['time'])<.001
        self.last = self.actor.get_actor_location()

    def contacts(self,walk):
        # Enclose the hand in a conservative 22 cm sphere about the wrist.
        # Check the player cylinder and, when carried, the circumscribed D-17.
        if self.uniform.action:
            player=walk.body.get_actor_location()
            for hand in ('hand_l','hand_r'):
                wrist=self.mesh.get_socket_location(hand)
                margin=math.hypot(wrist.x-player.x,wrist.y-player.y)-34.-22.
                assert margin>0.,(walk.frame,hand,margin)
                self.report['minHandGapCm']=min(self.report['minHandGapCm'],margin)
                if walk.instrument and walk.instrument.carried:
                    delta=(wrist-walk.instrument.actor.get_actor_location()).length()
                    margin=delta-math.hypot(5.,2.5,9.)-22.
                    assert margin>0.,(walk.frame,hand,margin)
                    self.report['minDeviceGapCm']=min(self.report['minDeviceGapCm'] or 1.e6,margin)
        # Slate post-tick applies the requested pose after the animation update.
        # Read the completed transforms BEFORE the next actor movement.
        if self.pending is None:
            return
        m,t,leg = self.pending
        data = self.report['legs'][leg]
        frame = []
        for s,bone in ((-1,'foot_r'),(1,'foot_l')):
            tr = self.mesh.get_socket_transform(bone)
            for end in m.support(s,t):
                k = math.hypot(14.,4.)
                off = V(s*(-.37 if end>0. else .37),(14.*end-36.)/k,(-4.*end-126.)/k)
                point = tr.transform_location(off)
                err = math.dist(point.to_tuple(),(*m.sole(s,t,end),0.))
                frame.append([s,end,*point.to_tuple()])
                assert err<.45,(leg,t,s,end,err,point,m.sole(s,t,end))
        assert frame,(leg,t)
        data['contacts'].append(frame)
        self.pending = None

    def check(self,walk):
        p = self.actor.get_actor_location()
        root = self.mesh.get_socket_location('root')
        gap = math.dist(p.to_tuple()[:2],walk.position[:2])
        drift = (p-root).length()
        assert drift<.1 and gap>=68.,(walk.frame,gap,drift)
        self.report['minPlayerCm'] = min(self.report['minPlayerCm'],gap)
        self.report['rootDriftCm'] = max(self.report['rootDriftCm'],drift)
        state = self.uniform.action
        if state in self.motion:
            state = self.travel.pace
        if state not in self.report['poses']:
            self.report['poses'].append(state)
        if not self.rest:
            clip = self.uniform.clips[self.uniform.action]
            self.uniform.sample((self.mesh.get_position()+1./30.)%clip.get_play_length())
        self.rest = 0

    def move(self,walk,xy,yaw):
        point = V(*xy,0.)
        assert (point-self.last).length()<SPEED/30.+.02
        lift = V(0.,0.,91.)
        hit = u.SystemLibrary.capsule_trace_single_by_profile(walk.world,self.last+lift,point+lift,34.,88.,
              'Pawn',False,[self.actor,walk.body],u.DrawDebugTrace.NONE)
        assert not hit,('Staff motion intersects scenery',point,str(hit.to_tuple())[:260])
        self.actor.set_actor_location_and_rotation(point,R(yaw=yaw),False,True)
        self.last = self.actor.get_actor_location()
        assert (self.last-point).length()<.01

    def show(self,walk,scene,duration):
        walk.forward(False)
        start = not walk.held
        t = walk.held
        walk.held += 1
        self.rest = 1
        if start:
            self.yaw = self.actor.get_actor_rotation().yaw
        name = ''
        if '->' in scene:
            if start:
                row = self.nav['routes'][scene]
                self.travel = Motion(scene,row)
                self.report['legs'][scene] = dict(polyline=row,samples=[],contacts=[])
            m = self.travel
            self.uniform.OnDuty(TRACKS[scene],False)
            xy,yaw = m.pose(t)
            self.move(walk,xy,yaw)
            self.uniform.sample(t/30.)
            self.pending = m,t,scene
            self.report['legs'][scene]['samples'].append(
                [walk.frame,self.last.x,self.last.y,self.mesh.get_position(),self.actor.get_actor_rotation().yaw])
            if scene=='Post->Listen' and t==m.start+35:
                name = 'Crossing'
            if scene=='Listen->Post' and t==m.start+22:
                name = 'Passing'
            done = t>=m.frames
        else:
            state,where,target = {
                'DutyIdle':('Idle','Post',16),
                'StopPalm':('Challenge','Post',25),
                'Block':('Intercept','Block',42),
                'StandDown':('Idle','Post',22),
                'Wait':('Search','Listen',0),
                'SpeakerHand':('Search','Listen',43),
                'HomePost':('Idle','Post',0),
                'DutyAfter':('Idle','Post',24)
            }[scene]
            xy = self.goal[where][:2]
            facing = self.goal[where][3]
            self.move(walk,xy,turn(self.yaw,facing,t/13.))
            if start:
                self.uniform.OnDuty(state,scene=='DutyAfter')
                self.phase = self.mesh.get_position()
            length = self.uniform.clips[state].get_play_length()
            # Lower the palm through the authored rise before releasing the cue.
            seconds = (60-t)/30. if scene=='StopPalm' and t>=40 else self.phase+t/30.
            self.uniform.sample(seconds%length)
            if scene=='StopPalm' and t==60:
                self.uniform.OnDuty('Idle',False)
            if t==target and target:
                name = scene
            done = t>=duration
        aim = (self.last+V(0.,0.,130. if scene!='SpeakerHand' else 124.)-walk.cm.get_camera_location()).rotator()
        walk.face(aim.yaw,aim.pitch)
        if done:
            walk.advance()
        return name

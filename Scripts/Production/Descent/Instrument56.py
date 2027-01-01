"""Editor review of the real D-17 actor. No interaction, save or scoring code.
The sample values below are fixtures for the three display layouts only.
"""
import math
import unreal as u

V=u.Vector
R=u.Rotator
CS=u.BoneSpaces.COMPONENT_SPACE


def clamp(t):
    return min(1.,max(0.,t))


def ease(t):
    t=clamp(t)
    return t*t*(3.-2.*t)


class Review:
    def __init__(self,walk):
        actors=u.GameplayStatics.get_all_actors_with_tag(walk.world,'Vector17')
        self.actor,=actors
        self.mesh,=self.actor.get_components_by_class(u.PoseableMeshComponent)
        assert self.mesh.get_skinned_asset().get_name()=='SK_Vector'
        assert self.mesh.get_num_bones()==5
        self.ref={name:self.mesh.get_bone_transform_by_name(name,CS)
                  for name in ('Wheel','Range','Bearing','Record')}
        self.panels=[self.mesh.create_dynamic_material_instance(i) for i in (2,3)]
        assert all(self.panels)
        self.carried=False
        self.tests=0
        self.world=walk.world
        self.pawn=walk.body
        self.camera=walk.camera
        self.showing={}

    def pose(self, raised, wheel, bearing, switch, key):
        a,b=1.-raised,raised
        self.actor.set_actor_relative_location(V(21*a+24.8*b,8*a+2.6*b,-18.5*a-2.16*b),False,True)
        self.actor.set_actor_relative_rotation(R(roll=-16.*a-4*b,pitch=-14*a-3*b,yaw=78*a+94*b),False,True)
        for name,offset in [('Wheel',R(pitch=wheel)),('Bearing',R(pitch=bearing)),('Range',R(roll=switch*.36))]:
            self.mesh.set_bone_rotation_by_name(name,(offset.quaternion()*self.ref[name].rotation).rotator(),CS)
        self.mesh.set_bone_location_by_name('Range',self.ref['Range'].translation+V(0,0,-switch*1.04/21.),CS)
        self.mesh.set_bone_location_by_name('Record',self.ref['Record'].translation+V(0,-.22*key,0),CS)

    def panel(self,mode,live,memo,lit):
        fixture=(mode,live,memo,lit)
        if self.showing==fixture:
            return
        self.showing=fixture
        for i,mi in enumerate(self.panels):
            channel=memo if i else live
            settings={'Lit':lit,'Mode':mode,'Channel':channel,'PowerLevel':.55 if i else .82,
                      'Seconds':74 if i else (76,146,265)[mode]}
            for key,val in settings.items():
                mi.set_scalar_parameter_value(key,float(val))
                assert abs(mi.get_scalar_parameter_value(key)-val)<.001,key
            offsets=(.07,.23,.32,.55,.72,.90) if channel else ()
            values=list(offsets)+[-1.]*(8-len(offsets))
            mi.set_vector_parameter_value('PulsesA',u.LinearColor(*values[:4]))
            mi.set_vector_parameter_value('PulsesB',u.LinearColor(*values[4:]))

    def show(self,walk,scene,duration):
        walk.forward(False)
        if not self.carried:
            rule=u.AttachmentRule.SNAP_TO_TARGET
            assert self.actor.attach_to_component(self.camera,'',rule,rule,rule,False)
            self.carried=True
        walk.held+=1
        t=walk.held
        state={'Scan':(0,17,0,-18.,-38.), 'Tune':(0,18,0,20.,22.),
               'Record':(0,18,18,20.,22.), 'Trace':(1,17,18,20.,-13.),
               'Line':(2,17,18,20.,0.), 'Lowered':(2,17,18,20.,0.)}
        mode,live,memo,wheel,bearing=state[scene]
        raised=1.
        switch=(mode-1)*21.
        key=0.
        lit=1.
        if scene=='Scan':
            raised=ease(t/14)
            lit=ease((t-11)/6)
        elif scene=='Tune':
            u0=ease(t/15)
            wheel=-18.+38.*u0
            bearing=-38.+60.*u0
            if t<9:
                live=17
        elif scene=='Record':
            key=ease(t/6)*(1.-ease((t-12)/7))
            if t<6:
                memo=0
        elif scene in ('Trace','Line'):
            switch-=21.*(1.-ease(t/8))
        elif scene=='Lowered':
            raised=1.-ease(t/14)
            lit=raised
        self.pose(raised,wheel,bearing,switch,key)
        self.panel(mode,live,memo,lit)
        if t>=duration:
            print('SFV56 display',scene,'wheel',wheel,'needle',bearing,'range',switch,'channel',live,memo)
            walk.advance()
            return scene
        return ''

    def clearance(self):
        if not self.carried:
            return
        # The instrument is unscaled. Sweep the entire case, not just its origin.
        centre=self.actor.get_actor_location()
        hit=u.SystemLibrary.box_trace_single_by_profile(self.world,centre,centre+V(0,0,.01),
            V(5.,2.5,9.),self.actor.get_actor_rotation(),'BlockAll',False,
            [self.pawn,self.actor],u.DrawDebugTrace.NONE)
        assert not hit,('D-17 intersects scenery',centre,str(hit.to_tuple())[:340])
        self.tests+=1

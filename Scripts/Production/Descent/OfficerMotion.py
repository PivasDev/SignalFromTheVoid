"""Baked local transforms for the six Duty states. Centimetres, 30 Hz, no root motion."""
from math import cos, pi, sin, sqrt, tau

import bpy
from mathutils import Matrix, Vector

from OfficerBody import turn

FPS = 30
SPEED = 140
CLIPS = dict(Idle=120, Investigate=30, Challenge=60, Intercept=90, Search=108, Return=30)
SIDES = ((-1,'_r'),(1,'_l'))
X = Vector((1,0,0))
ID = Matrix.Identity(3)


def rotation(pitch=0.,roll=0.,yaw=0.):
    return turn('Z',yaw) @ turn('Y',roll) @ turn('X',pitch)


def skeleton():
    data = bpy.data.armatures.new('Officer')
    obj = bpy.data.objects.new('Armature',data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')

    def bone(name,parent,start,end):
        b = data.edit_bones.new(name)
        b.head,b.tail = start,end
        if parent:
            b.parent = data.edit_bones[parent]
        b.use_deform = True
        b.align_roll(Vector((0,0,1)) if abs((b.tail-b.head).normalized().z)<.83 else Vector((0,1,0)))

    bone('root',None,(0,0,0),(0,0,10))
    bone('pelvis','root',(0,.4,91),(0,0,104))
    bone('spine','pelvis',(0,0,104),(0,0,122))
    bone('chest','spine',(0,0,122),(0,0,145))
    bone('neck','chest',(0,0,145),(0,-.8,154))
    bone('head','neck',(0,-.8,154),(0,-.2,173))
    for s,k in SIDES:
        bone('lid'+k,'head',(3.13*s,-9.6,162.46),(3.13*s,-9.8,163.36))
        bone('thigh'+k,'pelvis',(s*8.46,.44,91),(s*9.5,-2.9,49.75))
        bone('calf'+k,'thigh'+k,(s*9.5,-2.9,49.75),(s*9.6,0,9))
        bone('foot'+k,'calf'+k,(s*9.6,0,9),(s*9.6,-14,5))
        bone('clavicle'+k,'chest',(s*4,.16,140),(s*17.9,0,139))
        bone('upperarm'+k,'clavicle'+k,(s*17.9,0,139),(s*23,1,111))
        bone('forearm'+k,'upperarm'+k,(s*23,1,111),(s*24,-4.39,86))
        bone('hand'+k,'forearm'+k,(s*24,-4.39,86),(s*23.62,-5.7,76.4))
        bone('fingers'+k,'hand'+k,(s*23.62,-5.7,76.4),(s*23.2,-7.42,68.17))
        bone('thumb'+k,'hand'+k,(s*23.35,-7.58,80.95),(s*21.18,-11.22,75.44))
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'STICK'
    return obj


def ease(t):
    t = min(1.,max(0.,t))
    return t*t*(3-2*t)


def spline(t,points):
    """Piecewise Hermite interpolation with time and tangent in frame units."""
    for (a,va,ma),(b,vb,mb) in zip(points,points[1:]):
        if t <= b:
            u = (t-a)/(b-a)
            return va+(vb-va)*ease(u)+(b-a)*u*(1-u)*((1-u)*ma-u*mb)
    return points[-1][1]


def phase(name,frame,s):
    return (frame+(15 if (s==1) != (name=='Return') else 0))%30


def ankle(s,t):
    # The boot rolls about the REAR outsole edge on impact, then the
    # FRONT edge on push-off. Each pivot recedes exactly 140/30 cm per frame.
    pitch = spline(t,[(0,-.239,0),(3,0,0),(11,0,0),(17,.586,.133),
                      (20,.797,0),(23,.47,-.202),(27,-.15,-.06),(30,-.239,0)])
    rot = rotation(pitch)
    pivot = 7 if t<4 else -20
    def lock(t,a,p):
        return Vector((s*8.08,-34+t*SPEED/FPS+p,0))+rotation(a) @ Vector((0,-p,9))
    if t<=17:
        return lock(t,pitch,pivot),rot
    toe = lock(17,.586,-20)
    heel = lock(0,-.239,7)
    foot = toe.y-(-34+17*SPEED/FPS-20)
    y = spline(t,[(17,toe.y,SPEED/FPS-.133*toe.z),(20,30.,-6.02),(24,-1.,-9.83),
                  (27,-26.91,-6.),(29,-33.16,.41),(30,heel.y,SPEED/FPS)])
    z = spline(t,[(17,toe.z,.133*foot),(20,24.41,.4),(23,19.81,-3.22),
                  (26,12.76,-.77),(28,11.31,-.54),(30,heel.z,0)])
    return Vector((s*(8.08+1.6*sin(pi*(t-17)/13)**2),y,z)),rot


class Pose:
    """World-space deformations turned into ordinary local quaternion keys."""
    def __init__(self,obj):
        self.obj = obj
        self.bones = {b.name:b for b in obj.data.bones}
        self.previous = {}

    def length(self,name):
        return self.bones[name].length

    def pivot(self,name):
        b = self.bones[name]
        return self.deform[b.parent.name] @ b.head_local if b.parent else b.head_local

    def bone(self,name,rot,delta=None):
        b = self.bones[name]
        start = self.pivot(name)
        mat = rot.to_4x4()
        mat.translation = start-rot@b.head_local+(delta if delta is not None else Vector())
        self.deform[name] = mat

    def solve(self,first,second,goal,pole):
        # The pole vector sets the bend plane without stretch or helper bones.
        start = self.pivot(first)
        a,b = self.length(first),self.length(second)
        d = (goal-start).length
        assert abs(a-b)<d<a+b, (first,d,a+b,self.name,self.frame)
        direction = (goal-start).normalized()
        along = (a*a+d*d-b*b)/(2*d)
        cross = (pole-direction*direction.dot(pole)).normalized()
        elbow = start+along*direction+sqrt(a*a-along*along)*cross
        for key,vector in [(first,elbow-start),(second,goal-elbow)]:
            rest = self.bones[key]
            self.bone(key,(rest.tail_local-rest.head_local).rotation_difference(vector).to_matrix())

    def key(self,frame):
        for name,b in self.bones.items():
            parent = self.deform[b.parent.name] if b.parent else Matrix.Identity(4)
            local = b.matrix_local.inverted() @ parent.inverted() @ self.deform[name] @ b.matrix_local
            pose = self.obj.pose.bones[name]
            quat = local.to_quaternion()
            if name in self.previous:
                quat.make_compatible(self.previous[name])
            self.previous[name] = quat.copy()
            pose.rotation_quaternion = quat
            pose.keyframe_insert('rotation_quaternion',frame=frame,group=name)
            if name=='pelvis' or name.startswith('lid'):
                pose.location = local.translation
                pose.keyframe_insert('location',frame=frame,group=name)
            else:
                assert local.translation.length < .00015, (name,local.translation)

    def perform(self,name,f,plants=None):
        self.deform = {}
        self.name,self.frame = name,f
        self.bone('root',ID)
        walking = name in ('Investigate','Return')
        investigating = name=='Investigate'
        stop,block,listen = name=='Challenge',name=='Intercept',name=='Search'
        freq = phase(name,f,-1)/30. if walking else f/CLIPS[name]
        u = tau*freq
        # The sustained part of the stop signal loops independently of the lift.
        if stop:
            u = tau*(max(20,f)-20)/40
        breath = sin(u)
        lift = ease((f-2)/18) if stop else 0
        feet = {}
        if walking:
            for s,k in SIDES:
                feet[k] = ankle(s,phase(name,f,s))
            shift = -2.05*sin(u-.12)
            hip = Vector((shift,.36,90.34-4.47*(.5+.5*cos(2*u+.26))))
            pelvis = rotation(.011,.041*sin(u),.116*cos(u))
            look = .075*sin(u-.67) if investigating else -.19+.093*sin(u-.67)
            lean = .092 if investigating else .028
            tilt = .052 if investigating else -.019
            twist = -.113*cos(u-.16)
        else:
            for s,k in SIDES:
                width = 15.6 if block else 11.6 if listen else 10.1
                offset = 6.9 if block else -6.4 if listen else 2.57
                feet[k] = Vector((s*width,s*offset,9)),rotation(0,0,.112*s)
            hip = Vector((1.3+.46*breath if not block else .9*breath,
                          2.24 if listen else -.63 if block else .5,
                          87.6 if block else 89.2 if listen else 90.36+.08*breath))
            pelvis = rotation(.009,.005*breath,.064 if block else -.023)
            lean = .225+.023*breath if listen else .089 if block else .021+.01*breath
            tilt = .512+.056*sin(2*u) if listen else .046+.04*breath if block else .029+.023*breath
            twist = -.129 if block else .115 if listen else .093*lift-.055
            look = (.19*sin(u+.4) if listen else .055*breath if block else
                    -.26*(1-lift)+.034*breath if stop else .33*sin(u)+.093*sin(2*u+.3))
        # At the post the operator looks left towards the marked viewing lane.
        # Turn above the planted boots rather than rotating the whole actor.
        if stop:
            pelvis = rotation(0,0,-.11*lift) @ pelvis
            look -= .47*lift
            twist -= .33*lift
        if plants is not None:
            feet = plants
        # Smoothly lower the pelvis just enough to avoid locking either knee.
        for s,k in SIDES:
            offset = pelvis @ (self.bones['thigh'+k].head_local-self.bones['pelvis'].head_local)
            delta = feet[k][0]-hip-offset
            limit = self.length('thigh'+k)+self.length('calf'+k)-.135
            peak = feet[k][0].z+sqrt(limit**2-delta.x**2-delta.y**2)-offset.z
            hip.z = .5*(hip.z+peak-sqrt((hip.z-peak)**2+.085))
        self.bone('pelvis',pelvis,hip-self.bones['pelvis'].head_local)
        for s,k in SIDES:
            target,rot = feet[k]
            self.solve('thigh'+k,'calf'+k,target,Vector((s*.139,-1,0)))
            self.bone('foot'+k,rot)

        roll = -.031*breath if walking else .025 if listen else .018*breath
        self.bone('spine',rotation(lean*.53,roll*.5,twist*.39))
        chest = rotation(lean,roll,twist)
        self.bone('chest',chest)
        self.bone('neck',rotation(.5*(lean+tilt),roll*.44,.5*(look+twist)))
        head = rotation(tilt,-.036*breath if listen else .012*breath,look)
        self.bone('head',head)
        blink = 0.
        if not walking:
            mark = 35 if stop else round(CLIPS[name]*.69)
            blink = spline(f,[(0,0,0),(mark-2,0,0),(mark,1,0),(mark+3,0,0),(CLIPS[name],0,0)])
        for s,k in SIDES:
            self.bone('lid'+k,head,head@Vector((0,-.29*blink,-.963*blink)))
            self.arm(s,k,u,chest,lift,walking,block,listen)

    def arm(self,s,k,u,chest,lift,walking,block,listen):
        right = s==-1
        signal = lift if right else 0
        sweep = sin(u-.33)
        swing = -s*cos(u-.27) if walking else 0.
        alert = self.name=='Investigate'
        collar = chest @ rotation(0,-s*.081*signal,-.071*cos(u) if walking else -.098*s*signal)
        self.bone('clavicle'+k,collar)
        upper,fore,hand = 'upperarm'+k,'forearm'+k,'hand'+k
        bend = (.39 if alert else .325)*swing
        hang = rotation(.046+bend+.026*sweep,-s*(.035+.026*sweep),-.08*s)
        wrist = rotation(bend-.146-.055*sweep-.09*int(alert),-.028*s,-.11*s)
        relaxed = hang if walking else chest @ hang
        relaxed_fore = wrist if walking else chest @ wrist
        palm = relaxed_fore @ rotation(.068,.056*s,.17*s)
        curl = .44+.068*sweep
        if self.name=='Challenge' and right:
            # Forearm supination leads the spread of the fingers.
            target = self.pivot(upper)+relaxed@(self.bones[upper].tail_local-self.bones[upper].head_local)
            target += relaxed_fore@(self.bones[fore].tail_local-self.bones[fore].head_local)
            a = ease((self.frame-1)/18)
            target = target.lerp(Vector((-21.74,-39.4,143.82+.61*sweep)),a)
            target += Vector((-4.1,-13.7,0))*sin(pi*a)
            target = rotation(0,0,-.32*lift) @ target
            self.solve(upper,fore,target,Vector((-.38,.35,-1)))
            # Keep the glove along the moving forearm. Rotate the palm out
            # only as the wrist rises above the elbow.
            up = Vector((.078,-.027+.026*sweep,1)).normalized()
            direction = (target-self.pivot(fore)).normalized().lerp(up,lift**2).normalized()
            normal = rotation(0,0,-.11-1.69*ease((lift-.29)/.68)) @ X
            cross = (-direction).cross(normal).normalized()
            palm = Matrix((cross.cross(-direction),cross,-direction)).transposed()
            curl = .43*(1-lift)
        elif block and not right:
            target = Vector((67.4,-15.86+.84*sweep,128.3+1.24*sweep))
            self.solve(upper,fore,target,Vector((.12,.38,-1)))
            palm = rotation(-.21,-1.59,.01)
            curl = .071
        elif listen and right:
            target = Vector((-6.88+1.2*sweep,-46.05-.41*sweep,118.24+2.1*sin(2*u)))
            self.solve(upper,fore,target,Vector((-.56,.06,-1)))
            palm = rotation(-1.51,-.08,.24+.12*sweep)
            curl = .18+.091*abs(sweep)
        elif (block and right) or (listen and not right):
            target = Vector((s*13.97,-21.65-.49*sweep,105.97 if listen else 114.91+.73*sweep))
            self.solve(upper,fore,target,Vector((s*.94,.4,-1)))
            palm = rotation(-1.43,.57*s,-1.22*s)
            curl = .56
        else:
            self.bone(upper,relaxed)
            self.bone(fore,relaxed_fore)
        self.bone(hand,palm)
        self.bone('fingers'+k,palm @ rotation(0,s*curl))
        self.bone('thumb'+k,palm @ rotation(.095*curl,0,s*(.45*lift-.19*curl)))


def animate(rig,name):
    rig.animation_data_create()
    action = bpy.data.actions.new('A_Officer_'+name)
    action.use_fake_user = True
    rig.animation_data.action = action
    pose = Pose(rig)
    for f in range(CLIPS[name]+1):
        pose.perform(name,f)
        pose.key(f)
    # Export an exact sample on every authored frame. Linear interpolation also
    # prevents Bezier overshoot during offline contact checks at half frames.
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:
                        key.interpolation = 'LINEAR'
    return action

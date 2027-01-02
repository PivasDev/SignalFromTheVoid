"""Bake four travel clips on the same Officer rig. Run after the full Recast audit.

A clip has no root translation. Its clock and position come from Footwork56.
World foot targets stay fixed through a change in heading, including the end turns.
"""
from pathlib import Path
import json
from math import cos, sin, radians, pi, remainder
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import Officer56
from OfficerMotion import Pose, SIDES, FPS, rotation, skeleton, ease
from OfficerSurface import OUT
from Footwork56 import TRACKS, Motion, local, turn, world


def pose_foot(p,f):
    """Boot rocker. Both the heel and toe can be tested against a fixed point."""
    a,b = f-p['down'],p['up']-f
    pitch = -.18*(1.-ease(a/3.))+.485*(1.-ease(b/5.)) if p['walking'] else 0.
    pivot = 7. if pitch<0. else -20.
    off = Vector((0.,pivot,0.)) + rotation(pitch) @ Vector((0.,-pivot,9.))
    return Vector((*world(p['xy'],p['yaw'],off),off.z)),p['yaw'],pitch


def plants(motion,f):
    xy,yaw = motion.pose(f)
    result = {}
    for sign,key in SIDES:
        p,q,t = motion.stance(sign,f)
        if q:
            begin,y0,r0 = pose_foot(p,p['up'])
            end,y1,r1 = pose_foot(q,q['down'])
            pos = begin.lerp(end,ease(t))
            heading = turn(y0,y1,t)
            pitch = r0+(r1-r0)*ease(t)
            stride = (end-begin).length
            arc = sin(pi*t)**2
            # Clear the floor during the passing phase even on a pivot step.
            pos.z += arc*(6.1+min(4.5,stride*.045))
            ox,oy = world((0.,0.),heading,(sign*arc*2.,0.))
            pos.x += ox
            pos.y += oy
        else:
            pos,heading,pitch = pose_foot(p,f)
        angle = radians(remainder(yaw-heading,360.))
        result[key] = (Vector((*local(xy,yaw,pos),pos.z)),rotation(pitch,0.,angle))
    return result


def perform(pose,m,f):
    """Blend torso/arms independently of the planted footwear. Re-solve both knees."""
    feet = plants(m,f)
    if f<=m.start:
        state,blend = m.initial,ease(f/min(16,m.start))
    elif f>=m.end:
        state,blend = m.final,ease((m.frames-f)/min(16,m.frames-m.end))
    else:
        state,blend = None,1.
    phase = m.phase(f)
    gait = (phase*15.+(15. if (m.spots[-1][1]['down']==11.)!=(m.pace=='Return') else 0.))%30.
    pose.perform(m.pace,gait,feet)
    moving = pose.deform
    # In-place pivot steps keep an upright torso. The forward lean grows
    # towards departure and relaxes after arrival.
    power = ease((f-m.start+12.)/15.)*ease((m.end+12.-f)/15.)
    weight = (.31+.69*power)*blend
    if weight>=1.:
        return
    pose.perform(state or 'Idle',0.,feet)
    stable = pose.deform
    pose.deform = {}
    for name,b in pose.bones.items():
        if name.startswith(('thigh','calf','foot')):
            continue
        a,c = stable[name],moving[name]
        rot = a.to_quaternion().slerp(c.to_quaternion(),weight).to_matrix()
        delta = None
        if name=='pelvis':
            delta = (a @ b.head_local).lerp(c @ b.head_local,weight)-b.head_local
        if name.startswith('lid'):
            delta = (a @ b.head_local).lerp(c @ b.head_local,weight)-pose.pivot(name)
        pose.bone(name,rot,delta)
    for s,k in SIDES:
        target,rot = feet[k]
        pose.solve('thigh'+k,'calf'+k,target,Vector((s*.139,-1.,0.)))
        pose.bone('foot'+k,rot)


def animate(rig,name,motion):
    rig.animation_data_create()
    action = bpy.data.actions.new('A_Officer_'+name)
    action.use_fake_user = True
    rig.animation_data.action = action
    pose = Pose(rig)
    for frame in range(motion.frames+1):
        perform(pose,motion,frame)
        pose.key(frame)
    return action


def main():
    scene = Officer56.scene_setup()
    nav = json.loads((OUT.parent/'Navigation.json').read_text(encoding='utf8'))
    rig = skeleton()
    tracks = {}
    for leg,name in TRACKS.items():
        route = nav['routes'][leg]
        m = Motion(leg,route)
        action = animate(rig,name,m)
        Officer56.export_clip(scene,rig,action,m.frames)
        tracks[name] = dict(file=action.name+'.fbx',samples=m.frames+1,duration_s=m.frames/FPS,
                            frame_range=[0,m.frames],speed_cm_s=140.,route=route,leg=leg)
        print('SFV56 track',name,m.frames,'frames',m.steps,'strides',flush=True)
    (OUT/'Tracks.json').write_text(json.dumps(tracks,indent=2)+'\n',encoding='utf8')
    print('SFV56 PASS Officer travel')


if __name__=='__main__':
    main()

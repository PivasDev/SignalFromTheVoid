"""Use engine path following to test the staff corridor with a live R34/H176 character."""
import math
import unreal as u


def follow(walk, key):
    walk.forward(False)
    pawn = walk.body
    movement = pawn.get_component_by_class(u.CharacterMovementComponent)
    goal = u.Vector(*walk.staff_points[key])
    pos = pawn.get_actor_location()
    delta = goal-pos
    walk.face(delta.rotator().yaw, 0)
    if not walk.held:
        walk.pre_nav_speed = movement.get_editor_property('max_walk_speed')
        movement.set_editor_property('max_walk_speed', 140.)
        u.AIHelperLibrary.simple_move_to_location(walk.pc, goal)
        walk.staff_runs.append(dict(target=key, start=pos.to_tuple(), first=walk.frame))
    walk.held += 1
    distance = math.hypot(delta.x,delta.y)
    # SimpleMove accepts an overlap with the radius of the controlled pawn.
    if pawn.get_velocity().length() < 1 and walk.held > 10:
        walk.stopped += 1
    else:
        walk.stopped = 0
    if walk.held > 480 or walk.stopped >= 12:
        raise RuntimeError(f'Navigation stalled at {pos} towards {key} {goal}, gap {distance}')
    if walk.stopped >= 3 and distance < 43.:
        movement.set_editor_property('max_walk_speed', walk.pre_nav_speed)
        walk.staff_runs[-1].update(end=pos.to_tuple(), last=walk.frame, gap_cm=distance)
        print('SFV56 path following', walk.staff_runs[-1])
        walk.advance()

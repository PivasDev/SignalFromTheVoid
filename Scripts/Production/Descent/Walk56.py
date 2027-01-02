"""Drive the stock C++ pawn with Enhanced Input in PIE or a DX11 game viewport."""
import csv
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import CheckAnchors
import Mode56
import Path56

OUT = Path(os.environ['SFV_WALK_DIR'])
OPTIONS = json.loads((OUT/'Options.json').read_text(encoding='utf8'))
STAGE = OPTIONS['stage']
PIE, CROUCH = OPTIONS['pie'], OPTIONS['crouch']
CAPTURE = OPTIONS['capture']
GAME = u.GameplayStatics
SYS = u.SystemLibrary
V = u.Vector
MAP = CheckAnchors.MAP


def probes(world, pawn):
    result, errors = [], []
    for x, y, axis, hh, side, offset in Path56.gate_cases(STAGE):
        a, b = [x, y, hh+3.0], [x, y, hh+3.0]
        a[axis] -= side*58
        b[axis] += side*58
        a[1-axis] += offset
        b[1-axis] += offset
        hit = SYS.capsule_trace_single_by_profile(world, V(*a), V(*b), 34., hh, 'Pawn', False,
                                                   [pawn], u.DrawDebugTrace.NONE)
        ok = bool(hit) == (abs(offset) == 30)
        record = dict(door=[x, y], half=hh, direction=side, offset=offset, blocked=bool(hit), ok=ok)
        if not ok:
            errors.append(record)
            if hit:
                print('SFV56 gate hit', str(hit.to_tuple())[:700])
        result.append(record)
    for x, y, z, side in Path56.windows(STAGE):
        hit = SYS.line_trace_single(world, V(x, y-side*19, z), V(x, y+side*19, z),
                                    u.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [pawn], u.DrawDebugTrace.NONE)
        record = dict(pane=[x, y, z], direction=side, ok=bool(hit))
        if not hit:
            errors.append(record)
        result.append(record)
    targets = Path56.targets(STAGE)
    for name, (x, y, z, yaw) in targets.items():
        if z == 0:
            continue
        angle = math.radians(yaw)
        for eye in (162.15, 102.15):
            stand = [x+110*math.cos(angle), y+110*math.sin(angle), eye]
            hit = SYS.line_trace_single(world, V(*stand), V(x, y, z), u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                        False, [pawn], u.DrawDebugTrace.NONE)
            record = dict(tag=name, eye=stand, point=[x, y, z], ok=not hit)
            if hit:
                errors.append(record)
                print('SFV56 ray hit', name, str(hit.to_tuple())[:700])
            result.append(record)
    (OUT/'Probes.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print('SFV56 probes', len(result), 'errors', len(errors), errors[:4])
    return errors


class Walk:
    def __init__(self):
        Mode56.guard()
        self.session = u.get_editor_subsystem(u.LevelEditorSubsystem) if PIE else None
        self.editor = u.get_editor_subsystem(u.UnrealEditorSubsystem) if PIE else None
        self.age = 0
        self.frame = -1
        self.index = 0
        self.stopped = 0
        self.steps = Path56.route(STAGE, OPTIONS['edges'], OPTIONS.get('staff'), OPTIONS.get('vector'), OPTIONS.get('duty'))
        self.instrument = self.duty = None
        self.staff_runs = []
        self.targets = Path56.targets(STAGE)
        self.sights = []
        self.position = None
        self.pressed = False
        self.reached = False
        self.held = 0
        self.errors = []
        self.rows = []
        self.shots = {}
        self.matching = False
        self.issued = False
        self.distance = 0.
        self.began = 0.
        self.intervals = []
        self.pending = 0
        self.sample = not PIE and CAPTURE == 'none'
        self.world = None
        self.body = None
        if PIE:
            u.EditorPythonScripting.set_keep_python_script_alive(True)
            SYS.execute_console_command(self.editor.get_editor_world(), 'Slate.bAllowThrottling 0')
        self.handle = u.register_slate_post_tick_callback(self.tick)

    def cmd(self, text):
        SYS.execute_console_command(self.world, text, self.pc)

    def ready(self):
        if self.session:
            if self.age == 25:
                self.session.editor_request_begin_play()
            if not self.session.is_in_play_in_editor():
                return False
            world = self.editor.get_game_world()
        else:
            world = next((w for w in u.ObjectIterator(u.World) if w.get_path_name() == MAP+'.L_Descent'), None)
        if not world:
            return False
        pawn = GAME.get_player_character(world, 0)
        if not pawn:
            return False
        assert pawn.get_class().get_name() == 'SFVExplorer'
        self.world, self.body = world, pawn
        self.pc = GAME.get_player_controller(world, 0)
        self.cm = GAME.get_player_camera_manager(world, 0)
        assert self.pc.get_class().get_name() == 'SFVOperator'
        self.size = tuple(self.pc.get_viewport_size())
        self.camera = pawn.get_component_by_class(u.CameraComponent)
        self.capsule = pawn.get_component_by_class(u.CapsuleComponent)
        assert abs(self.capsule.get_scaled_capsule_radius()-34.) < .01
        if not PIE:
            assert list(self.size) == OPTIONS['size'], self.size
        print('SFV56 pawn', world.get_path_name(), pawn.get_class().get_name(), self.size)
        for name, value in OPTIONS['cvars'].items():
            self.cmd(f'{name} {value}')
        if CROUCH:
            self.cmd('Input.+key LeftAlt 1')
        return True

    def forward(self, pressed):
        if pressed != self.pressed:
            # -key flushes every held key in UE 5.6, including LeftAlt. Use zero
            # while turning and release the forced key at the end of the walk.
            self.cmd('Input.+key W 1' if pressed else 'Input.+key W 0')
            self.pressed = pressed

    def face(self, yaw, pitch):
        rotation = self.pc.get_control_rotation()
        dyaw = math.remainder(yaw-rotation.yaw, 360.)
        dpitch = math.remainder(pitch-rotation.pitch, 360.)
        distance = math.hypot(dyaw, dpitch)
        scale = min(1., (min(4.6, max(.6, distance*.23)) / max(.001, distance)))
        self.pc.set_control_rotation(u.Rotator(yaw=rotation.yaw+dyaw*scale, pitch=rotation.pitch+dpitch*scale))
        return distance < .12

    def drive(self, pos):
        if self.index == len(self.steps):
            return ''
        step = self.steps[self.index]
        cmd, x, y = step[:3]
        if cmd == 'duty':
            return self.duty.show(self,x,y)
        if cmd == 'instrument':
            if self.instrument is None:
                import Instrument56
                self.instrument = Instrument56.Review(self)
            return self.instrument.show(self,x,y)
        if cmd == 'nav':
            import StaffWalk56
            StaffWalk56.follow(self, x)
        elif cmd == 'issue':
            import Preview56
            assert not self.issued and 'Printer' in self.shots
            Preview56.receipt(self.world, True)
            self.issued = True
            self.advance()
        elif cmd == 'match':
            self.forward(False)
            if y:
                assert self.issued == (x == 'After')
                self.matching = True
                pitch = 11.6 if CROUCH else -40.5
                ready = self.face(-90, pitch)
                # Reproduce the inspection camera within the last step. The
                # capsule stays put and the lens returns to the player before W.
                target = V(1142, -174, 102.15 if CROUCH else 162.15)
                eye = self.cm.get_camera_location()
                assert math.dist(target.to_tuple()[:2],pos[:2]) <= 10
                if ready:
                    self.held += 1
                    step = target-eye
                    self.camera.set_world_location(eye+step*(1./max(1.,step.length())), False, False)
                    if self.held >= 31:
                        assert (target-eye).length() < .05, (target, eye)
                        self.advance()
                        return x
            else:
                self.held += 1
                rel = self.camera.get_relative_location() if hasattr(self.camera, 'get_relative_location') else self.camera.get_editor_property('relative_location')
                off = V(0.,0.,44. if CROUCH else 72.)-rel
                self.camera.set_relative_location(rel+off*(1./max(1.,off.length())), False, False)
                if self.held >= 15:
                    self.matching = False
                    self.advance()
        elif cmd == 'aim':
            self.forward(False)
            tag = 'Ch01.'+x
            point = self.targets[tag]
            eye = self.cm.get_camera_location()
            target = V(*point[:3])
            line = target-eye
            rot = line.rotator()
            if self.face(rot.yaw, rot.pitch):
                self.held += 1
                if self.held >= 17:
                    view = self.cm.get_camera_rotation().get_forward_vector()
                    cosine = line.dot(view)/line.length()
                    normal = u.Rotator(yaw=point[3]).get_forward_vector()
                    front = -line.dot(normal)/line.length()
                    hit = SYS.line_trace_single(self.world, eye, target, u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                False, [self.body], u.DrawDebugTrace.NONE)
                    ok = 0 < line.length() <= 200 and cosine >= .97 and front > 0 and not hit
                    record = dict(tag=tag, frame=self.frame, eye=list(eye.to_tuple()), target=point[:3],
                                  length=line.length(), cosine=cosine, front=front, blocked=bool(hit), ok=ok)
                    self.sights.append(record)
                    if not ok:
                        self.errors.append(record)
                        print('SFV56 sight error', record, str(hit.to_tuple())[:400] if hit else '')
                    self.advance()
                    return y
        elif cmd == 'look':
            self.forward(False)
            if self.face(x, y):
                self.held += 1
                if self.held >= (17 if step[3] else 3):
                    self.advance()
                    return step[3]
        else:
            distance = math.dist(pos[:2], (x, y))
            if self.reached or distance < (5.5 if CROUCH else 7.):
                self.forward(False)
                self.reached = True
                self.held += 1
                if self.held > 5:
                    assert distance < 10, (self.index, distance)
                    self.advance()
            else:
                theta = math.degrees(math.atan2(y-pos[1], x-pos[0]))
                aligned = self.face(theta, 0.)
                if aligned or self.pressed:
                    self.forward(True)
                    self.stopped = self.stopped+1 if self.body.get_velocity().length() < 1. else 0
                    if self.stopped > 15:
                        raise RuntimeError(f'Blocked on {step} at {pos}')
        return ''

    def advance(self):
        print('SFV56 step', self.index, self.steps[self.index], self.frame)
        self.index += 1
        self.held = self.stopped = 0
        self.reached = False

    def shot(self, name):
        if CAPTURE == 'movie':
            if STAGE == 'power' and ('Gate05' not in self.shots or self.shots.get('BackHall', self.frame) < self.frame):
                return
            if OPTIONS.get('duty') and ('DutyIdle' not in self.shots or self.shots.get('DutyAfter',self.frame)<self.frame):
                return
            if OPTIONS.get('vector') and not OPTIONS.get('duty') and ('Dock' not in self.shots or self.shots.get('Lowered',self.frame)<self.frame):
                return
            if STAGE == 'full' and self.shots.get('Confirm', self.frame) < self.frame:
                return
            name = f'Frame{self.frame:05d}'
        if CAPTURE != 'none' and name:
            self.cmd('Shot filename='+name+'.png -nosuffix')

    def visit(self):
        self.frame += 1
        pos = self.body.get_actor_location().to_tuple()
        eye = self.cm.get_camera_location().to_tuple()
        rot = self.cm.get_camera_rotation()
        raw = SYS.get_frame_count()
        game_time = GAME.get_time_seconds(self.world)
        if self.frame == 7 and OPTIONS.get('reserve'):
            import Preview56
            Preview56.power(self.world, True)
        if self.frame == 32:
            self.errors = probes(self.world, self.body)
            if STAGE == 'full':
                import Preview56
                import Navigation56
                import DoorSweep56
                leaves, failures = DoorSweep56.sweep(self.world, [self.body])
                (OUT/'DoorSweeps.json').write_text(json.dumps(leaves, indent=2)+'\n', encoding='utf8')
                self.errors.extend(failures)
                print('SFV56 leaf poses',len(leaves),'errors',len(failures))
                Preview56.receipt(self.world, False)
                if PIE:
                    navigation = Navigation56.pie_bounds(self.world)
                    self.staff_points = navigation['goals']
                    print('SFV56 PIE staff bounds', navigation)
                else:
                    navigation = Navigation56.verify(self.world, editor=False)
                    self.staff_points = navigation['projected']
                    print('SFV56 navigation routes',len(navigation['routes']))
                self.navigation = navigation
                if OPTIONS.get('duty'):
                    import Duty56
                    self.duty = Duty56.Review(self)
                (OUT/'Navigation.json').write_text(json.dumps(navigation, indent=2)+'\n', encoding='utf8')
            settings = {k:SYS.get_console_variable_float_value(k) for k in OPTIONS['cvars']}
            print('SFV56 cvars', settings)
            for key, value in OPTIONS['cvars'].items():
                assert abs(settings[key]-value) < .001, (key, settings[key], value)
        if self.duty:
            self.duty.restore_checks(self.frame-38)
            self.duty.contacts(self)
        if self.frame == 48 and not CROUCH:
            # One reference at the source's exact Z, accounting for UE floor clearance.
            self.camera.set_relative_location(V(0, 0, 160.-pos[2]), False, False)
        if self.frame == 70 and not CROUCH:
            assert abs(eye[2]-160.) < .05, eye
            if CAPTURE == 'shots':
                self.shot('First160')
        if self.frame == 73 and not CROUCH:
            self.camera.set_relative_location(V(0, 0, 72.), False, False)
        if self.frame < 95:
            return
        if self.index == len(self.steps):
            if self.sample and self.pending < 45:
                if not self.pending:
                    self.cmd('csvprofile stop')
                self.pending += 1
                return
            self.finish(True)
            return
        now = time.perf_counter()
        if not self.rows:
            if self.sample:
                self.cmd('csvprofile start')
            self.began = now
            assert math.hypot(*pos[:2]) < .02, pos
        else:
            self.intervals.append((now-self.last_tick)*1000.)
            delta = math.dist(pos, self.position)
            assert raw == self.rows[-1][1]+1 and delta <= (4.1 if CROUCH else 7.8), (raw, delta, pos)
            self.distance += math.dist(pos[:2], self.position[:2])
            assert abs(game_time-self.rows[-1][2]-1/30.) < .001, game_time
        assert abs(pos[2]-(58.15 if CROUCH else 90.15)) < 1.55, pos
        assert abs(self.capsule.get_scaled_capsule_half_height()-(56 if CROUCH else 88)) < .01
        assert math.dist(eye, (pos[0], pos[1], pos[2]+(44 if CROUCH else 72))) < (10.01 if self.matching else .2), (pos, eye)
        assert abs(self.cm.get_fov_angle()-90) < .02
        self.last_tick = now
        self.position = pos
        name = self.drive(pos)
        if self.instrument:
            self.instrument.clearance()
        if self.duty:
            self.duty.check(self)
        self.rows.append([self.frame, raw, game_time, *pos, *eye, rot.pitch, rot.yaw, self.cm.get_fov_angle(), name])
        if name:
            self.shots[name] = self.frame
        self.shot(name)

    def tick(self, dt):
        try:
            self.age += 1
            if self.age > 24500 or (self.frame < 0 and self.age > 600):
                raise TimeoutError('No play session or stalled route')
            if self.body or self.ready():
                self.visit()
        except Exception:
            u.log_error(traceback.format_exc())
            self.finish(False)

    def finish(self, success):
        u.unregister_slate_post_tick_callback(self.handle)
        if self.body:
            self.cmd('Input.-key W')
            if CROUCH:
                self.cmd('Input.-key LeftAlt')
        try:
            with (OUT/'Route.csv').open('w', encoding='utf8', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow('frame engine time x y z eyeX eyeY eyeZ pitch yaw fov shot'.split())
                writer.writerows(self.rows)
            (OUT/'Sights.json').write_text(json.dumps(self.sights, indent=2)+'\n', encoding='utf8')
            if self.sample:
                (OUT/'Intervals.json').write_text(json.dumps(self.intervals)+'\n', encoding='utf8')
            if self.instrument and self.instrument.frames:
                rig=self.instrument
                axes=dict(reference=rig.zero,maxPositionErrorCm=rig.bone_error,frames=rig.frames)
                (OUT/'Axes.json').write_text(json.dumps(axes,separators=(',',':'))+'\n',encoding='utf8')
            if self.duty:
                (OUT/'Duty.json').write_text(json.dumps(self.duty.report,indent=2)+'\n',encoding='utf8')
            data = dict(instrumentTests=self.instrument.tests if self.instrument else 0,
                        ok=success and not self.errors, steps=self.index, frames=len(self.rows), staff=self.staff_runs,
                        cm=self.distance, shots=self.shots, viewport=self.size if self.body else None,
                        elapsed=sum(self.intervals)*.001)
            (OUT/'Summary.json').write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')
            print('SFV56', 'PASS' if data['ok'] else 'FAIL', 'walk', data)
        finally:
            if PIE:
                if self.session.is_in_play_in_editor():
                    self.session.editor_request_end_play()
                u.EditorPythonScripting.set_keep_python_script_alive(False)
            elif self.world:
                self.cmd('quit')


walker = Walk()

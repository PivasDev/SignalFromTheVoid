"""Assemble and photograph the proposed layout. No changes to the game project."""
from pathlib import Path
from math import pi, radians
import json
import sys

import bpy
from mathutils import Vector, Matrix

sys.dont_write_bytecode = True
HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'Descent')]
from Geometry import ROOT, OUT, MATERIALS, Part, surface
from Cabinet import OFF_ANGLE, PIVOT
from Checks import walk, ray, validate

PLAN = ROOT / 'docs/Production/Environment/Descent/Descent.json'
PLAN_DATA = json.loads(PLAN.read_text(encoding="utf-8"))
LIGHTS = []
LIBRARY = {}
SOLIDS = []
PIERS = set()


def blender(v):
    return Vector((v[0], -v[1], v[2]))


def place(name, at, rotation=0):
    origin = LIBRARY['SM_' + name]
    obj = bpy.data.objects.new(name, origin.data)
    bpy.context.collection.objects.link(obj)
    obj.location = blender(at)
    obj.rotation_euler.z = rotation
    matrix = Matrix.Translation(obj.location) @ Matrix.Rotation(rotation, 4, 'Z')
    for child in origin.children:
        pts = [blender(matrix @ Vector(v)) for v in child.bound_box]
        bounds = tuple(fn(p[i] for p in pts) for fn in (min, max) for i in range(3))
        SOLIDS.append((obj.name, bounds))
    return obj


def lamp(group, at, power, size, color, aim=None, spot=False):
    data = bpy.data.lights.new(group, 'SPOT' if spot else 'AREA')
    obj = bpy.data.objects.new(group, data)
    obj.location = blender(at)
    data.color = color
    if spot:
        data.spot_size = radians(58)
        data.spot_blend = .82
        data.shadow_soft_size = 5
    else:
        data.shape = 'RECTANGLE'
        data.size, data.size_y = size
    if aim:
        obj.rotation_euler = (blender(aim)-obj.location).to_track_quat('-Z', 'Y').to_euler()
    LIGHTS.append((data, group, power*10000))
    bpy.context.collection.objects.link(obj)
    return obj


def number_plate(label, pos, angle):
    # Original linear stencils. Only used in this DCC study, no font dependencies.
    part = Part('Study_Sign_' + label)
    part.box((-1, 0, 0), (2, 48, 29), 'Gasket', .72)
    part.box((-2, 0, 0), (.33, 46, 27), 'Marker', .15)
    part.box((-2.2, 0, 0), (.26, 45, 26), 'Enamel', .12)
    for y in (-20, 20):
        for z in (-11, 11):
            part.screw(-2.4, y, z, .7)
    digits = {'0': 'abcedf', '1': 'bc', '2': 'abdeg', '3': 'abcdg', '4': 'bcfg'}
    for offset, character in zip((8, -8), label):
        for i, (y, z) in enumerate([(0, 9), (-5, 4.5), (-5, -4.5), (0, -9),
                                    (5, -4.5), (5, 4.5), (0, 0)]):
            if 'abcdefg'[i] in digits[character]:
                dim = (.16, 10, 1.8) if not y else (.16, 1.8, 8.5)
                part.box((-2.4, y+offset, z), dim, 'Marker')
    obj = part.finish()
    obj.location = blender(pos)
    obj.rotation_euler.z = angle


def assemble(plan):
    for w in plan['walls']:
        x, y = w['center']
        along_x = w['axis'] == 'X'
        angle = -pi/2 if along_x else 0
        for t in (-100, 100):
            PIERS.add((x+t, y) if along_x else (x, y+t))
        kind = dict(solid='Wall', window='Window', door='Doorway', sealed='Doorway')[w['kind']]
        place(kind, (x, y, 0), angle)
        if w['kind'] == 'sealed':
            assert not along_x
            place('Bulkhead' if y == 0 else 'ServiceDoor', (x, y+59.5, 0))
    for x, y in sorted(PIERS):
        place('Pier', (x, y, 0))
    for room in plan['rooms']:
        a, b, c, d = room['bounds']
        for x in range(a+100, c, 200):
            for y in range(b+100, d, 200):
                place('Floor', (x, y, 0))
                place('Ceiling', (x, y, 320))
    for x, y, r in [(190, 138, 0), (790, 115, 0), (1390, 86, 0),
                    (1900, -90, pi/2), (2870, -90, pi/2), (1205, -290, pi/2),
                    (3590, 216, 0), (2450, -890, pi/2)]:
        place('Feed', (x, y, 158), r)
    for label, pos, yaw in [('01', (190, 99, 164), 0), ('01', (1205, -290, 133), pi/2),
                            ('02', (2190, 290, 165), -pi/2), ('03', (2600, -90, 165), pi/2),
                            ('04', (3190, 110, 155), 0)]:
        number_plate(label, pos, yaw)
    # Carry communications and power across the transverse walls over the lintel.
    for x in (300, 500, 700, 900, 1100, 1300, *range(1500, 3200, 200)):
        place('CableTray', (x, -54, 290))
        place('FlangedPipe', (x, 245, 270))
    for x, y in [(0, 80), (505, 35), (1080, 90), (915, -632), (1200, 560),
                 (1640, 80), (2120, 80), (2570, 80), (3010, 80), (3400, 80),
                 (1960, 478), (2350, -470), (2800, 600)]:
        place('TwinTube', (x, y, 320))
        lamp('work', (x, y, 301), 57 if y == 80 else 80, (121, 23), (.72, .92, 1.))
    for x, y, rz in [(185, -115, 0), (785, -114, 0), (1385, 113, 0),
                     (2140, 285, -pi/2), (2540, -85, pi/2),
                     (3185, 153, 0), (2200, 885, -pi/2), (1385, -534, 0)]:
        place('GuardLight', (x, y, 205), rz)
        front = Matrix.Rotation(rz, 3, 'Z') @ Vector((-1, 0, 0))
        point = blender((x, y, 205))
        lamp('reserve', blender(point+front*15), 44, (19, 28), (1., .235, .064),
             blender(point+front*115+Vector((0, 0, -47))))
    place('GuardLight', (1820, 315, 226), pi/2)
    lamp('reserve', (1820, 331, 226), 92, (22, 29), (1., .295, .088), (2000, 700, 143))
    lamp('work', (1090, -435, 220), 34, (65, 32), (1., .59, .29))
    lamp('work', (2310, -633, 232), 23, (34, 32), (1., .72, .39), (2300, -740, 120))
    lamp('work', (2050, 608, 249), 20, (71, 21), (1., .75, .46), (2000, 700, 143))

    station = next(q['target'] for q in plan['points'] if q['id'] == 'P2')
    place('InspectionIndex', (station[0], station[1]+8, station[2]-35.5), -pi/2)
    for offset in (-208, -104, 0, 104):
        x, y, z = station
        a = (x+offset, y, z)
        case = place('Switchboard', a, -pi/2)
        if offset:
            # Blank the pilot on neighbouring, idle sections.
            for slot in case.material_slots:
                if slot.material == MATERIALS['Amber']:
                    slot.link = 'OBJECT'
                    slot.material = MATERIALS['Oxide']
        else:
            for slot in case.material_slots:
                if slot.material == MATERIALS['Amber']:
                    slot.link = 'OBJECT'
                    slot.material = MATERIALS['Pilot']
        pivot = blender(a) + Matrix.Rotation(-pi/2, 3, 'Z') @ Vector(PIVOT)
        grip = place('BreakerHandle', blender(pivot), -pi/2)
        if not offset:
            handle = grip
    intact = place('SealIntact', station, -pi/2)
    torn = place('SealTorn', station, -pi/2)
    from Furniture import furnish
    furnish(plan)
    return handle, intact, torn


def check_sweeps(plan):
    # Sweep instantiated Blender UCX boxes, plus the layout reservations for furniture.
    boxes = [(n, b) for n, b in SOLIDS if b[5] > .01]
    boxes += [(p['id'], p['bounds']) for p in plan['props']]
    for route in plan['routes']:
        path = route['points']
        reserve = min(walk(a, b, boxes) for a, b in zip(path, path[1:]))
        assert reserve > 25.99, (route['id'], reserve, min(
            (walk(a, b, [box]), a, b, box) for a,b in zip(path, path[1:]) for box in boxes))
        print("UCX", route['id'], round(reserve, 2), 'cm')
    for point in plan['points']:
        obstacles = [(n, b) for n, b in boxes if point['id'] != 'P2' or not
                     n.startswith(('Switchboard', 'BreakerHandle', 'Seal'))]
        ray((*point['stand'], 165), point['target'], obstacles, point['owner'])
    for view in plan['views']:
        boxes_in_view = [(n, b) for n, b in boxes if view['id'] != 'seal' or not
                         n.startswith(('Switchboard', 'BreakerHandle', 'Seal'))]
        ray(view['eye'], view['look'], boxes_in_view)
    view = next(v for v in plan['views'] if v['id'] == 'post')
    crt = next(p['bounds'] for p in plan['props'] if p['id'] == 'crt')
    for x in (crt[0], crt[3]):
        for z in (110, 150):
            ray(view['eye'], (x, crt[4], z), boxes, 'crt')
    print("UCX lines of sight OK")


def camera(name, eye, look):
    c = bpy.data.cameras.new(name)
    c.clip_start, c.clip_end = 2, 8200
    c.sensor_fit = 'HORIZONTAL'
    c.angle = radians(90)
    o = bpy.data.objects.new(name, c)
    o.location = blender(eye)
    o.rotation_euler = (blender(look)-o.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.collection.objects.link(o)
    return o


def stage(scene, plan, moving):
    handle, intact, torn = moving
    views = {v['id']: camera(v['id'], v['eye'], v['look']) for v in plan['views']}
    for p in plan['points']:
        views[p['id']] = camera(p['id'], (*p['stand'], 165), p['target'])
    views['landing'] = camera('landing', (812, 0, 165), (1150, -306, 146))
    lamp('torch', (2010, 588, 147), 19, (), (.88, .93, 1.), (2000, 700, 145), True)
    shots = [('Arrival', 'axis', 'work', False), ('Landing', 'landing', 'work', False),
             ('Post', 'post', 'work', False), ('Log', 'P1', 'work', False),
             ('Switchgear', 'seal', 'work', False), ('Before', 'P2', 'work', False),
             ('Reply', 'proof', 'work', False), ('After', 'P2', 'work', True),
             ('Reserve', 'P2', 'reserve', True), ('Torch', 'P2', 'torch', True),
             ('Gate', 'P4', 'work', True)]
    views['corridor'] = camera('corridor', (1455, 8, 165), (3260, 110, 147))
    shots.append(('Run', 'corridor', 'work', True))
    scene.frame_end = len(shots)
    scene.camera = views['axis']
    for frame, (key, view, state, changed) in enumerate(shots, 1):
        marker = scene.timeline_markers.new(key, frame=frame)
        marker.camera = views[view]
        handle.rotation_euler.x = OFF_ANGLE if changed else 0.
        handle.keyframe_insert(data_path='rotation_euler', frame=frame)
        for item, hidden in [(intact, changed), (torn, not changed)]:
            item.hide_render = item.hide_viewport = hidden
            for prop in ('hide_render', 'hide_viewport'):
                item.keyframe_insert(data_path=prop, frame=frame)
        for light, group, power in LIGHTS:
            light.energy = power if group == state else 0.
            light.keyframe_insert(data_path='energy', frame=frame)
        for name, value in [('Tube', 5.), ('Amber', 4.), ('Pilot', 3.), ('Screen', 2.4)]:
            bs = MATERIALS[name].node_tree.nodes.get('Principled BSDF')
            strength = bs.inputs['Emission Strength']
            strength.default_value = value if (state == 'work' and name != 'Amber' or
                                               state == 'reserve' and name == 'Amber') else 0.
            strength.keyframe_insert(data_path='default_value', frame=frame)
    scene.frame_set(5)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.clip_end = 12000
            space.overlay.show_overlays = False
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            space.region_3d.view_perspective = 'CAMERA'
    return shots


def main():
    validate(PLAN_DATA)
    bpy.ops.wm.open_mainfile(filepath=str(OUT / 'TransferKit.blend'))
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    for obj in list(scene.objects):
        if obj.name.startswith('SM_'):
            LIBRARY[obj.name] = obj
        scene.collection.objects.unlink(obj)
    for m in bpy.data.materials:
        MATERIALS[m.name.removeprefix('MI_')] = m
    for name, col in [('Screen', (.076, .58, .28)), ('Copper', (.64, .30, .17))]:
        if name not in MATERIALS:
            surface(name, col, .30, glow=2 if name == 'Screen' else 0)
    surface('Pilot', (1., .32, .03), .22, glow=3.)
    moving = assemble(PLAN_DATA)
    check_sweeps(PLAN_DATA)
    shots = stage(scene, PLAN_DATA, moving)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.filepath = '//Views/'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.08
    print("Study", len(scene.objects), "objects,", len(PIERS), "pier nodes")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'DescentStudy.blend'), compress=True)
    if '--' in sys.argv:
        targets = sys.argv[sys.argv.index('--')+1:]
        pref = bpy.context.preferences.addons['cycles'].preferences
        if 'OPTIX' in {d[0] for d in pref.get_device_types(bpy.context)}:
            pref.compute_device_type = 'OPTIX'
            pref.refresh_devices()
            if any(d.type == 'OPTIX' for d in pref.devices):
                for device in pref.devices:
                    device.use = device.type == 'OPTIX'
                scene.cycles.device = 'GPU'
        print('Render device', scene.cycles.device, [(d.name, d.type) for d in pref.devices if d.use])
        if 'draft' in targets:
            scene.render.resolution_percentage = 60
            scene.cycles.samples = 6
        for frame, (key, *_rest) in enumerate(shots, 1):
            if key not in targets and 'all' not in targets:
                continue
            scene.frame_set(frame)
            print(key, scene.camera.name)
            scene.render.filepath = str(OUT / ('Draft' if 'draft' in targets else 'Views') / (key+'.png'))
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()

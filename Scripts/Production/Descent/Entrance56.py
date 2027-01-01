"""Arrival layout, walkable Post 04 and checkpoint dressing for L_Descent."""
import unreal as u

# At rest the two leaves sit inside the pockets. The landing crossbar is
# retracted behind its guide. Only GTX owns collision on the moving parts.
OPEN_Y = {'LiftLeft': -63., 'LiftRight': 63., 'LandingBar': 130., 'LatchRod': -11., 'LatchKnob': -11.}
OFFICE = {'Desk': (1015, -815, 0), 'Terminal': (967, -886, 2.78),
          'Watch': (1028, -852.5, 0), 'Lamp': (1110, -798, 71.2),
          'Stool': (781, -567, .01)}
SHADOWLESS = {'Pane', 'Fluorescent', 'Windows', 'Fluorescence', 'Emergency', 'GuardLamp', 'Bundle'}


def office(b, stage):
    # Complete the missing 2 m bay and all four corners of the extended office.
    for x in (700, 900, 1100, 1300):
        b.tr(f'OP floor {x}', 'Floor', (x, -800, 0))
        b.tr(f'OP ceiling {x}', 'Ceiling', (x, -800, 320))
        b.tr(f'OP skirting {x}', 'Skirt200', (x, -890, 0), 90, False)
    for x, yaw in ((600, 0), (1400, 180)):
        b.tr(f'OP wall {x}', 'Wall180', (x, -800, 0), yaw)
        for y in (-700, -900):
            b.tr(f'OP join {x} {y}', 'Join', (x, y, 0), yaw)
        for y in (-400, -600, -800):
            if stage == 'full' and x == 1400 and y == -600:
                continue
            b.tr(f'OP skirting {x} {y}', 'Skirt200', (x + (10 if x == 600 else -10), y, 0), yaw, False)
    # The sealed R03 backdrop had two file units with no pawn collision.
    # Fit one inset blocker to each cabinet, keeping the chair and entrance clear.
    for x in (703, 1321):
        a = b.box(f'OP files {x}', (x, -850, 86), (77, 60, 171.9),
                  b.POST+'/Materials/MI_Iron', folder='B04 Office', shadow=False)
        a.set_actor_hidden_in_game(True)
        a.static_mesh_component.set_visibility(False)
    b.tr('OP Shade', 'Fluorescent', (963, -574, 320), 90, False, tag='Day')
    b.light('Duty threshold', (1302, -387, 221), 22, (.97, .68, .385), 273,
            (1294, -301, 44), (38, 6), True, group='Permanent', spec=.13)
    b.light('Left window return', (821, -448, 182), 13, (.87, .722, .544), 293, size=47, spec=.14)
    b.light('Duty window header', (936, -190, 245), 9, (1., .834, .63), 201, size=12, spec=.13)
    b.light('Post reserve runner', (1064, -188, 117), 11, (.768, .813, .839), 256,
            (1018, -49, 18), (86, 8), group='Night', spec=.16)
    b.light('Post suspended strip', (963, -574, 268), 62, (.79, .78, .65), 428,
            (981, -643, 14), (112, 22), True, spec=.32)
    b.light('Post return wall', (1032, -757, 193), 18, (1., .582, .32), 335, size=34, spec=.18)
    b.light('Post rack reserve', (730, -633, 191), 28, (.55, .74, .82), 457, group='Night', size=41, spec=.1)
    b.light('Post counter light', (1109, -246, 232), 37, (1., .68, .354), 302,
            (1104, -253, 97), (77, 8), True, group='Permanent', spec=.22)
    b.light('Post seal return', (1107, -182, 149), 4, (1., .64, .35), 139,
            group='Permanent', size=19, spec=.18)


def counter(b, stage):
    def fitting(label, point, size, material='Iron', solid=False):
        return b.box(label, point, size, b.POST+'/Materials/MI_'+material, solid, folder='B03 Checkpoint/Fittings')

    def place(label, mesh, point, solid=False):
        return b.static(label, b.POST+'/Meshes/SM_'+mesh, point, solid=solid, folder='B03 Checkpoint/Fittings')
    # Both use points lie in air just in front of their respective housings.
    # One continuous shelf extension carries the decoder and the push-through tray.
    fitting('Wicket apron', (1067, -242.6, 96.2), (224, 31.7, 7.5), 'Olive', True)
    fitting('Wicket lip', (1067, -242.6, 100.97), (224.4, 31.9, 2.06), 'Steel', True)
    fitting('Rubber bumper', (1067, -226.45, 98.2), (224, .66, 4.1), 'Rubber')
    for x in (966, 1035, 1100, 1167):
        fitting(f'Bracket {x}', (x, -253, 90), (3.4, 63, 6), 'Iron')
        fitting(f'Backplate {x}', (x, -284, 78), (7.2, 5, 31), 'Olive')
        for z in (67, 87):
            fitting(f'Anchor bolt {x} {z}', (x, -281, z), (1.84, 1.52, 1.84), 'Nickel')
    if stage == 'full':
        import Fittings56
        Fittings56.dock(b)
    else:
        place('Cell 214', 'ReturnBox', (1120, -252, 102.015), False)
    place('Wicket trim', 'WicketTrim', (1100, -278, 102))
    # Temporary reader with a recessed slit and two guide rails, ready for P1.
    fitting('Reader plinth', (782, 169, 125), (13, 30, 42), 'Olive', True)
    fitting('Reader face', (769, 169, 125), (13, 24, 32), 'Iron', True)
    fitting('Reader slit', (762.2, 169, 125), (.82, 16, 1.55), 'Rubber')
    for dz in (-2, 2):
        fitting(f'Reader guide {dz}', (761.3, 169, 125+dz), (3.2, 18, 1.2), 'Nickel')
    fitting('Reader lamp', (762.15, 169, 133), (1.14, 7, 1.1), 'Pilot')
    b.light('Reader status', (744, 169, 137), 4.5, (.47, .83, .67), 123, size=11, spec=.34)


def place(b, stage):
    plan = b.read(b.ART/'Arrival/Layout.json')
    lights = b.read(b.ART/'Arrival/Lights.json')
    assert (len(plan['items']), len(plan['decals']), len(lights)) == (339, 33, 57)
    bases = {'Post': b.POST, 'Transit': b.TRANSIT, 'Arrival': b.ARRIVAL}
    count = 0
    for row in plan['items']:
        key = row['key']
        at = list(row['at'])
        # X=1400, Y<-300 is the EAST office wall, not Transit scenery.
        if stage != 'entry' and at[0] >= 1400 and at[1] >= -300:
            continue
        if at[1] == -620:
            at[1] = -900
        if key in OFFICE:
            at = list(OFFICE[key])
        if key in OPEN_Y:
            at[1] += OPEN_Y[key]
        if stage == 'full' and row['id'] == 'Wall180_13':
            continue
        name = 'AP_' + row['id']
        moving = row['tag'] == 'Move'
        shadow = key not in SHADOWLESS
        folder = ('B01 Lift' if at[0] <= 200 else 'B04 Office' if at[1] < -300 else
                  'B02 Reception' if at[0] < 800 else 'B03 Checkpoint' if at[0] < 1400 else 'Background')
        tags = [key, row['lib']] + ([row['tag']] if row['tag'] else [])
        actor = b.static(name, bases[row['lib']]+'/Meshes/SM_'+key, at, row['yaw'], row['solid'] and not moving,
                         tags, folder, shadow, moving)
        c = actor.static_mesh_component
        if key == 'Pane':
            # Cover the full aperture, including the sight-line at the frame's inner edge.
            span, centre = (144., 168.) if at[0] == 700 else (140., 170.)
            scale = span/134.
            actor.set_actor_scale3d(u.Vector(1., scale, scale))
            actor.set_actor_location(u.Vector(at[0], at[1], centre-168*scale), False, True)
        if key in ('Leaf', 'Wheel'):
            c.set_forced_lod_model(1)
        if key == 'LatchKnob':
            actor.set_actor_rotation(u.Rotator(roll=25., yaw=row['yaw']), False)
        c.set_receives_decals(key in ('LiftLining','LiftConsole','LiftFloor','LandingLintel',
                                      'Wall180','Join','Observation','Floor','Fabric'))
        if row['tag'] == 'Night':
            actor.set_actor_hidden_in_game(True)
            c.set_visibility(False)
        count += 1
    for i, row in enumerate(plan['decals']):
        parent = b.ARRIVAL if row['key'] in ('Hand', 'RailWear', 'Arc', 'Footprint') else b.TRANSIT
        a = b.spawn(u.DecalActor, row['at'], f"AP Trace {i:02} {row['key']}", folder='B02 Reception/Surface',
                    rot=u.Rotator(yaw=row['yaw'], pitch=row['pitch']))
        a.get_component_by_class(u.DecalComponent).set_editor_properties(dict(
            decal_material=b.asset(parent+'/Materials/MI_'+row['key']), decal_size=u.Vector(*row['size']),
            fade_screen_size=.0005, sort_order=row['priority']))
    for item in lights:
        label = item.pop('label')
        if stage != 'entry' and item['p'][0] >= 1400:
            continue
        if label in ('Lamp shade', 'Paper', 'Lamp bounce', 'Scope', 'Office', 'Battery Office'):
            for key in ('p', 'aim'):
                if item[key]:
                    item[key][1] -= 370
                    if label == 'Scope':
                        item[key][0] += 67
        if label in ('Lamp shade', 'Paper', 'Lamp bounce'):
            item['group'] = 'Lamp04'
        b.light('AP '+label, item.pop('p'), item.pop('cd'), item.pop('color'), **item)
    office(b, stage)
    counter(b, stage)
    print('SFV56 Arrival', count, 'of 339 instances, 33 decals')

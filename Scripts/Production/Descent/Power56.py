"""Fittings at the B05 hinge, speaker 17 and the four control points of the B06 board."""


def furnish(b, stage):
    def fit(label, xyz, whd, material, solid=False, folder='B06 Power/Board', yaw=0, shadow=True):
        return b.box(label, xyz, whd, b.POST+'/Materials/MI_'+material, solid, folder=folder,
                     yaw=yaw, shadow=shadow)

    for name, x, y, yaw, scale in (('05 front', 1390, -90, 180, .31), ('05 rear', 1410, -90, 0, .43)):
        a = b.tr('Call '+name, 'FeedBox', (x, y, 132.5), yaw, False, 'B05 Transit/Controls', 'DoorCall05')
        a.set_actor_scale3d(b.vec(scale, .51, .5))

    if stage == 'power':
        # Phase boundary only. The parked door stays non-colliding.
        fit('Unbuilt east bay', (3235, 0, 155), (12, 193, 310), 'Iron', True, 'Background')
    fit('Door relay return', (1596, -113.2, 160), (11.8, 8, 320), 'Iron', True, 'B05 Transit/Controls')
    for s in (-1, 1):
        fit('07 suspension '+str(s), (2700+45*s, 42, 285), (2.8, 2.8, 70), 'Iron', False, 'B05 Transit/Signs')
        fit('07 upper cleat '+str(s), (2700+45*s, 42, 317), (9, 8, 4), 'Steel', False, 'B05 Transit/Signs')
    b.light('07 locator', (2703, 125, 232), 9, (.71, .91, .896), 154, (2700, 43, 251),
            (54, 6), False, group='Permanent', spec=.13)
    # A thin front skin keeps the active face visible from either direction.
    def speaker(label, xyz, size, material, solid=False):
        return fit('Speaker '+label, xyz, size, material, solid, 'B05 Transit/Speaker 17')

    speaker('back', (1800, -65, 160), (109, 48, 119), 'Olive', True)
    speaker('liner', (1800, -37, 160), (107, 8, 117), 'Steel', True)
    speaker('index', (1800, -32.61, 205), (89, .93, 30), 'Iron')
    speaker('rating', (1800, -32.61, 126), (89, .93, 17), 'Iron')
    speaker('return', (1800, -34, 102), (109, 7, 4), 'Rubber')
    speaker('contact', (1800, -32.77, 111), (39, 1, 4), 'Rubber')
    speaker('diode', (1800, -31.92, 111), (17, .87, 2.45), 'Pilot')
    for s in (-1, 1):
        speaker('rail '+str(s), (1800+49*s, -32.38, 161), (3.4, 4.65, 106), 'Nickel')
        for z in (112, 208):
            speaker(f'screw {s} {z}', (1800+49*s, -29.8, z), (1.87, 1.43, 1.87), 'Iron')
    b.light('Speaker feed', (1800, 40, 214), 13, (.78, .93, .97), 198, (1800, -33, 141), (66, 5),
            group='Permanent', spec=.13)

    # Silent closed leaves in front of full-height walls. The air lock and
    # reception door that move at runtime rely entirely on GTX's collision.
    for name, x, y, yaw in (('PW', 1610, 537.4, 0), ('EV', 2837.4, 290, -90)):
        folder = 'B06 Power' if name == 'PW' else 'B09 Junction'
        b.tr(name+' maintenance leaf', 'Leaf', (x, y, 0), yaw, False, folder, 'ServiceClosed')
        b.tr(name+' maintenance lever', 'Lever', (x, y+110, 99) if not yaw else (x+110, y, 99),
             yaw, False, folder, 'ServiceClosed')
        for sign in (-1, 1):
            xyz = (1615, 600+sign*65, 111) if not yaw else (2900+sign*65, 285, 111)
            fit(f'{name} maintenance jamb {sign}', xyz, (12, 6, 222), 'Iron', True, folder, yaw)
        xyz = (1615, 600, 224.3) if not yaw else (2900, 285, 224.3)
        fit(name+' maintenance lintel', xyz, (12, 136, 6), 'Olive', True, folder, yaw)

    # Relay_01 and Relay_02 share a saddle. Keep the two analogue instruments
    # above each handle pair clear of the brass legend and the overload warning.
    fit('Board cradle', (2054.6, 570, 126), (7.4, 154, 43), 'Iron', True)
    fit('Board bezel', (2058.3, 570, 126), (2.1, 151, 41), 'Steel')
    fit('Board shadow', (2059.54, 570, 126), (.73, 147, 38), 'Rubber')
    for i, (name, y) in enumerate(zip(('Main', 'Comms', 'Light', 'Reset'), (516, 552, 588, 624))):
        for part, x, z, move in (('Case', 2059, 133.6, False), ('Grip', 2067.68, 132, True)):
            a = b.static(name+' '+part, b.POST+'/Meshes/SM_Feeder'+part, (x, y, z), 90, False,
                         ['Feeder'+part, name], 'B06 Power/Board', move=move)
            a.set_actor_scale3d(b.vec(.9, .62, 1.))
            if move and i != 3:
                c = a.static_mesh_component
                slot = c.get_material_index('MI_Seal')
                assert slot >= 0
                c.set_material(slot, b.asset(b.TRANSIT+'/Materials/MI_Ochre'))
        # A visible edge next to each control, clear of the 200 cm action cone.
        fit(name+' inset', (2053.1, y, 99), (1.7, 30, 7.79), 'Iron')
        if i < 3:
            fit(name+' indicator', (2054.1, y, 99), (.7, 9, 2.15), 'Oxblood', shadow=False)
    b.light('Power banks', (1782, 678, 268), 63, (.87, .78, .63), 440, (1786, 852, 87),
            (112, 23), True, group='Permanent', spec=.24)
    b.light('Power threshold', (2399, 716, 268), 52, (.867, .758, .578), 473, (2388, 654, 77),
            (112, 23), True, group='Permanent', spec=.24)
    b.light('Relay east side', (2408, 663, 210), 45, (.94, .668, .351), 418, (2524, 702, 140),
            (152, 15), True, group='Permanent', spec=.14)
    b.light('Comms sight line', (2531, 50, 180), 12, (.704, .839, .84), 227,
            (2690, -89, 104), (58, 12), group='Day', spec=.15)
    b.light('Rear circuit', (2471, 416, 212), 13, (.728, .811, .94), 335, group='Permanent',
            size=32, spec=.16)
    b.light('Gate index', (1307, -65, 198), 13, (.75, .88, .91), 222, group='Permanent',
            size=17, spec=.32)
    b.light('05 return switch', (1547, -21, 174), 5.2, (.697, .824, .861), 208,
            (1410, -89, 128), (74, 15), group='Permanent', spec=.13)
    # Bounce through the two openings. Keep the route information legible
    # when only the switchboard room and the guard lamps have power.
    b.light('PW emergency index', (2215, 194, 215), 12, (.614, .80, .91), 244,
            (2229, 290, 251), (106, 8), group='Night', spec=.13)
    b.light('PW spill', (2298, 278, 177), 21, (.98, .655, .36), 355,
            (2286, 109, 0), (93, 18), group='Night', spec=.17)
    b.light('PW window return', (1982, 272, 148), 13, (.981, .739, .47), 271,
            (1994, 109, 17), (119, 43), group='Night', spec=.14)

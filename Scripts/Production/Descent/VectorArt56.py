"""Shared scale, pigments and FText cells for the D-17 service receiver.
Blender coordinates are centimetres. The technician sees the -Y face.
"""
PIVOTS = {
    'root': (0., 0., 0.), 'Wheel': (1.84, -1.62, -2.07),
    'Bearing': (0., -1.77, .98), 'Range': (-2.77, -1.69, -1.94),
    'Record': (-2.31, -1.68, -5.62)}
# Each 512px tile describes one coating. Colour is sRGB, roughness and metal linear.
COATS = {
    'Hammertone': ('496560', .49, .08), 'Edge': ('283432', .54, .02),
    'Steel': ('c2bcb0', .32, .91), 'Rubber': ('202121', .71, 0.),
    'Bakelite': ('343131', .32, .02), 'Brass': ('c59858', .38, .79),
    'Cream': ('e6d9ac', .39, .00), 'Safety': ('ff862b', .36, .00),
    'Lacquer': ('b62d1e', .33, .00), 'Scale': ('dbd2b5', .48, .00),
    'Ink': ('14191a', .65, .00), 'Pewter': ('756e65', .44, .75),
    'Knurl': ('47403a', .49, .13), 'Panel': ('2e423e', .43, .04),
    'Strap': ('77502c', .66, .00), 'Terminal': ('a1af7b', .25, .02)}
# Key, text, position on face and dimensions (width, height of the whole cell).
# Keep names unique across BP_DescentLettering. Indices 16..27 are for both LCDs.
PLATES = [
    ('Model', 'Д–17', (-2.40,-1.565,7.77), (2.68,1.06)),
    ('Name', 'В Е К Т О Р', (1.65,-1.565,7.77), (4.38,.79)),
    ('Live', 'ЭФИР', (-2.12,-1.696,3.34), (2.6,.65)),
    ('Ref', 'ЗАПИСЬ', (2.12,-1.696,3.34), (3.17,.65)),
    ('Local', 'SCAN', (-1.20,-1.53,-.90), (1.56,.52)),
    ('Pair', 'TRACE', (-1.20,-1.53,-1.94), (1.56,.52)),
    ('Cable', 'LINE', (-1.20,-1.53,-2.98), (1.56,.52)),
    ('Trim', 'КАНАЛ', (1.84,-1.55,-4.47), (3.2,.73)),
    ('Save', 'ЗАПИСЬ', (-2.31,-1.55,-7.07), (3.36,.74)),
    ('Serial', 'ЗАВ.   2481', (2.29,-1.61,-7.54), (3.30,.64)),
    ('Minus', '−', (-3.27,-1.57,1.60), (.88,.63)),
    ('Plus', '+', (3.27,-1.57,1.60), (.88,.63)),
    ('Zero', '0', (0.,-1.732,2.50), (1.36,.27)),
    ('Site', 'РЭУ  •  04', (-1.93,-1.55,-7.95), (3.95,.49))]
TEXT = [(key, value) for key,value,*_ in PLATES] + [('Dock','ЗАРЯД'), ('Blank','—')]
TEXT.extend(('Digit'+str(d),str(d)) for d in range(10))
TEXT.extend([('Colon',':'), ('Dash','–'), ('Feed','ЭФИР'), ('Sample','ОБРАЗЕЦ'),
             ('Ready','ГОТОВ'), ('Empty','ПУСТО'), ('Scan','SCAN'), ('Trace','TRACE'),
             ('Line','LINE'), ('Socket','ЛИНИЯ'), ('Standby','СТОП'), ('NoLink','НЕТ СВЯЗИ')])
ATLAS = [('DV'+k, 256+512*(i%4), 64+128*(i//4), 86 if i<16 else 90, caption)
         for i,(k,caption) in enumerate(TEXT)]
assert len(ATLAS) <= 64 and len({row[0] for row in ATLAS}) == len(ATLAS)

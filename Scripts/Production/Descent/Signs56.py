"""Face centres in UE cm and the corresponding FText cells, shared by Blender and UE."""
import math

# Each cell has the same 512 x 128 px bounds. The table order is the UV index.
TEXT = [
    ('OfficeNo', 101, '04'), ('OfficeTitle', 70, 'ПОСТ'), ('ShiftRole', 47, 'ДЕЖУРНЫЙ'),
    ('Tray', 45, 'ВОЗВРАТ   214'), ('TrayNo', 88, '214'), ('Wire', 62, '214'),
    ('Decoder', 78, 'Д–17'), ('ReadCard', 50, 'ПРОПУСК'),
    ('Reception', 45, '02  ПРИЁМНАЯ'), ('ServiceLK', 45, 'СЛУЖЕБНАЯ'),
    ('Door04', 62, '04   ПОСТ'), ('Video', 64, 'КАМЕРА   17')]
COLUMNS, ROWS = 4, 16
assert len(TEXT) <= COLUMNS * ROWS and len(set(k for k, *_ in TEXT)) == len(TEXT)
INDEX = {key: i for i, (key, *_) in enumerate(TEXT)}
ATLAS = [(key, (i % COLUMNS)*512+256, (i//COLUMNS)*128+64, height, caption)
         for i, (key, height, caption) in enumerate(TEXT)]

# name: (stage, pivot, (key, x, y, z, normal yaw, width, height)...)
GROUPS = {
    'SM_OfficeInk': ('entry', (1000, -278, 102), [
        ('OfficeNo', 954, -283.69, 261, 90, 107, 22.7),
        ('OfficeTitle', 1013.5, -283.69, 266.1, 90, 91, 16.3),
        ('ShiftRole', 1013.5, -283.69, 254.7, 90, 90, 13),
        ('Decoder', 995, -225.84, 97.97, 90, 24.9, 6.05),
        ('ReadCard', 762.34, 169, 116.9, 180, 19.8, 6.7),
        ('Reception', 812.69, 0, 252, 0, 119, 26),
        ('ServiceLK', 1100, 295.25, 202, -90, 48, 14),
        ('Door04', 1300, -287.31, 251.5, 90, 117, 24),
        ('Video', 964, -795.28, 88.8, 90, 27.1, 6.4)]),
    'SM_TrayInk': ('entry', (1120, -252, 102.015), [
        ('Tray', 1120, -266.02, 114.43, 90, 44, 9.17),
        ('TrayNo', 1100.6, -234.94, 106.24, 90, 18, 5.05),
        ('Wire', 1141, -230.17, 104.1, 90, 10.1, 4.5)])}


def place(b, stage):
    for name, (step, origin, faces) in GROUPS.items():
        if step == 'entry' or step == stage or stage == 'full':
            b.static(name[3:], b.POST+'/Meshes/'+name, origin, solid=False, tag=name[3:],
                     folder='Signage', shadow=False)

    def mount(label, point, size, material='Iron', yaw=0):
        return b.box(label, point, size, b.POST+'/Materials/MI_'+material, False,
                     folder='Signage', yaw=yaw, shadow=False)

    def board(label, face, yaw, width, height, depth=2.4):
        angle = math.radians(yaw)
        normal = math.cos(angle), math.sin(angle)
        def slab(kind, offset, w, h, d, material):
            x, y, z = face
            point = (x-normal[0]*offset, y-normal[1]*offset, z)
            mount(label+' '+kind, point, (d, w, h), material, yaw)
        slab('outer', .33+depth/2, width, height, depth, 'Steel')
        slab('border', .285, width-.81, height-.81, .21, 'Nickel')
        slab('enamel', .155, width-1.42, height-1.42, .12, 'Olive')

    board('Reception', (812.69, 0, 252), 0, 116, 22)
    board('Duty', (1300, -287.31, 251.5), 90, 104, 22)
    board('Closed service door', (1100, 295.25, 202), -90, 49, 14.5, 1.65)
    mount('Duty window', (1000, -284.13, 261), (137.7, .52, 33.25), 'Olive')
    mount('Divider', (975, -283.79, 261), (.45, .2, 24), 'Nickel')
    for s in (-1, 1):
        mount(f'Rule {s}', (1000, -283.79, 261+s*15.25), (135, .2, .37), 'Nickel')
        mount(f'Rail {s}', (1000+s*67.32, -283.79, 261), (.37, .2, 30.5), 'Nickel')
    mount('Camera 17', (964, -797.48, 88.8), (31, 4.1, 6.57))

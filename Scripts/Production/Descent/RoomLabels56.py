"""FText cells used by Telegraph56, Inserts56, Tailor56 and Housing."""
import json
import unreal as u
import Comms56
import Stencils56
import Thread56

EXCHANGE = {
    0: ('Exchange', 64, '07   СВЯЗЬ'), 1: ('Short', 48, '04   ПОСТ   →'),
    2: ('Desk', 51, 'ТЕРМИНАЛ   214'), 3: ('Model', 67, 'ТА–214'),
    4: ('Receipt', 42, 'КОНТРОЛЬНАЯ ЛЕНТА'), 5: ('Print', 55, 'ПЧ'),
    6: ('Report', 72, 'РАПОРТ'), 7: ('Archive', 52, 'ЯЧЕЙКА   214'),
    8: ('ReportCard', 53, 'ПРОПУСК   471'), 9: ('Owner', 51, 'СМЕНА   /   03'),
    10: ('Returned', 84, 'СДАН'), 11: ('Received', 47, 'ПРИЁМ   /   КПП'),
    12: ('Pass', 51, 'ПРОПУСК'), 13: ('Serial', 97, '471'), 14: ('CardOffice', 57, 'ПОСТ   04'),
    15: ('Header', 49, 'СВЕРКА   ПРОПУСКОВ'), 16: ('Patch', 56, 'ЛИНИЯ   17'),
    17: ('Shortcut', 58, '08   ВОЗВРАТ'), 18: ('ReturnDoor', 58, '04   ПОСТ'),
    19: ('Voltage', 59, '220 В'), 20: ('Reserve', 61, 'РЕЗЕРВ'),
    21: ('FileOne', 59, '01'), 22: ('FileTwo', 59, '02'), 23: ('FileThree', 59, '03'),
    24: ('Slot', 51, 'ВОЗВРАТ   214'), 25: ('Seal', 83, '214'), 28: ('Cross', 62, 'КРОСС')}
HOUSING = {
    0: ('Operator', 51, 'ДЕЖУРНЫЙ'), 1: ('Proof', 60, 'РАПОРТ'),
    2: ('First', 74, 'А'), 3: ('Button', 72, '●'), 4: ('Route', 60, 'ЛИНИЯ   17'),
    5: ('Line', 76, 'LINE'), 6: ('Second', 74, 'Б'), 16: ('Drive', 46, 'РУЧНОЙ   ПРИВОД'),
    17: ('Behind', 62, '10   ШЛЮЗ'), 18: ('Confirm', 47, 'ПОДТВЕРДИТЬ'),
    24: ('Block', 57, 'СЕКТОР   Б'), 25: ('Inside', 58, 'ПОДЪЕЗД   02'), 26: ('Tenant', 77, '214'),
    27: ('Home', 48, '214   ЖИЛОЙ ОТСЕК'), 28: ('Order', 54, 'ЗАЯВКА'),
    29: ('Number', 103, '214'), 30: ('Occupation', 50, 'ТЕХНИК   /   03'),
    31: ('Employee', 47, 'ТЕХНИК'), 32: ('Badge', 96, '471'), 33: ('Housing', 52, 'ЖИЛОЙ   СЕКТОР'),
    34: ('Door', 88, '214'), 44: ('End', 61, 'ЗАЯВКА   214')}


def grid(prefix, table):
    rows = [(prefix+key, i%4*512+256, i//4*128+64, px, caption)
            for i, (key, px, caption) in sorted(table.items())]
    if prefix == 'TX':
        # The last four rows are square cells for the keyboard, two of them in use.
        keys = 'ЙЦУКЕНГШЩЗХЪ/'+'ФЫВАПРОЛДЖЭ+–'+'ЯЧСМИТЬБЮ.,№?'+'123789'
        assert len(keys) == 45
        rows.extend((f'TXKey{i}', i%32*64+32, 1536+i//32*128+64, 34, cap)
                    for i, cap in enumerate(keys))
    return rows


def bake(world, font, lettering, atlas, *, refresh=False):
    materials = {} if refresh else Thread56.thread()
    for prefix, rows, kit, src, filename, mats in (
            ('TX', grid('TX', EXCHANGE), Comms56.DEST, Comms56.ART, 'Exchange', {}),
            ('HS', grid('HS', HOUSING), Thread56.DEST, Thread56.ART, 'Housing', materials)):
        texts = lettering((rows,))
        tex = atlas(world, kit+'/Textures/T_'+prefix+'Letters_M', rows, texts, font)
        if refresh:
            print('SFV56 refreshed', prefix, len(rows), tex.get_name())
            continue
        for word, rgb in (('Ink', (.008,.009,.007)), ('Red', (.274,.014,.006)), ('Letter', (.84,.753,.54))):
            key = prefix+word
            mats['MI_'+key] = Stencils56.material(tex, 'M_'+key, kit+'/Materials', rgb)
        spec = json.loads((src/(filename+'.json')).read_text(encoding='utf8'))
        Comms56.import_meshes(src, kit, spec, mats)
        print('SFV56 fitted', prefix, len(spec), 'meshes', len(rows), 'FText',
              sum(r['hulls'] for r in spec.values()), 'UCX')
    print('SFV56 PASS communications and housing')

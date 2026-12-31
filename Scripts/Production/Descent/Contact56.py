"""Bake near-floor contact from the layout's actual stationary collision footprints."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from PowerLayout56 import SOURCE, parts


def make():
    assets = json.loads((SOURCE/'Modules.json').read_text(encoding='utf-8'))['assets']
    # World-space texels, one centimetre. Centre (2300,400), extent 2048 x 1024.
    field = np.zeros((1024, 2048), dtype=np.float32)
    count = 0
    for part in parts('full'):
        if part['key'] in ('Floor', 'Leaf', 'Sill'):
            continue
        angle = np.radians(part['yaw'])
        c, s = np.cos(angle), np.sin(angle)
        for (dx, dy, dz), (w, h, z) in assets[part['key']]['hulls']:
            x, y, base = part['at']
            bottom = base+dz-z/2
            if bottom > 48:
                continue
            assert part['yaw'] % 90 == 0
            x += dx*c-dy*s-1276
            y += dx*s+dy*c+112
            if abs(s) > .5:
                w, h = h, w
            x0, x1 = max(0, int(x-w/2-75)), min(2048, int(x+w/2+75))
            y0, y1 = max(0, int(y-h/2-75)), min(1024, int(y+h/2+75))
            yy, xx = np.ogrid[y0:y1, x0:x1]
            distance = np.hypot(np.maximum(0, abs(xx+.5-x)-w/2), np.maximum(0, abs(yy+.5-y)-h/2))
            density = (.39*np.exp(-distance/4.5)+.37*np.exp(-distance/19.))*np.exp(-max(0, bottom)/18.)
            field[y0:y1, x0:x1] += density
            count += 1
    data = np.uint8(np.rint(255*(1.-np.exp(-field))))
    assert count > 40 and data.max() > 154
    output = Path(__file__).resolve().parents[3]/'Saved/Descent56/Source/Textures/T_TransitFeet_M.png'
    output.parent.mkdir(exist_ok=True, parents=True)
    Image.fromarray(data).convert('RGB').save(output)
    print('SFV56 PASS floor contacts', count, 'footprints')


if __name__ == '__main__':
    make()

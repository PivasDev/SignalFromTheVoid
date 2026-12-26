r"""Build the seamless environment swatches. All heights and sample spacings are mm.

From the project root in PowerShell, using Python 3.13:
    py -3.13 -m venv Saved\SurfaceVenv
    $python = '.\Saved\SurfaceVenv\Scripts\python.exe'
    & $python -m pip install numpy==2.3.5 Pillow==12.0.0
    & $python -B Scripts\Production\Surfaces\generate.py
    & $python -B Scripts\Production\Surfaces\verify.py

The generator rewrites the twelve source PNGs. To check existing files without
replacing them, run verify.py alone. BC is sRGB, N is linear tangent DirectX
(invert G in Blender only), ORM stores linear occlusion, roughness, metallic.
"""

from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
DEST = ROOT / "ArtSource" / "Production" / "Textures"
SIZE = 1024
SPANS = {"Limewash": 2000, "Sage": 2000, "Paving": 2000, "Zinc": 1000}
Y, X = np.indices((SIZE, SIZE), dtype=np.float32) + 0.5


def saturate(value):
    return np.clip(value, 0, 1)


def smooth(t):
    t = saturate(t)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def ramp(a, b, t):
    return smooth((t - a) / (b - a))


def bytes8(x):
    return np.rint(saturate(x) * 255).astype(np.uint8)


def normals(height, spacing):
    # Samples increase to the right and down the PNG, hence DirectX tangent +Y down.
    dx, dy = [(np.roll(height, 1, axis) - np.roll(height, -1, axis)) /
              (2 * spacing) for axis in (1, 0)]
    length = np.sqrt(dx * dx + dy * dy + 1)
    return bytes8(0.5 + 0.5 * np.stack((dx / length, dy / length, 1 / length), -1))


class Field:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)

    def noise(self, cols=SIZE, rows=None):
        """Interpolate a periodic lattice. Different axis frequencies simulate tooling."""
        rows = rows or cols
        grid = self.rng.standard_normal((rows, cols), dtype=np.float32)
        if cols == rows == SIZE:
            return grid
        for axis, count in enumerate((rows, cols)):
            coord = (np.arange(SIZE, dtype=np.float32) + 0.5) * (count / SIZE)
            start = coord.astype(np.int32)
            weight = smooth(coord - start.astype(np.float32))
            grid = mix(np.take(grid, start, axis),
                       np.take(grid, (start + 1) % count, axis),
                       weight if axis else weight[:, None])
        return (grid - grid.mean()) / grid.std()

    def scratches(self, count):
        """Thin abrasions with intermittent contact, wrapped in both directions."""
        mask = np.zeros((SIZE, SIZE), np.float32)
        for _ in range(count):
            x, y = self.rng.uniform(0, SIZE, 2)
            r = self.rng.integers(4, 65)
            angle = self.rng.normal(0, 0.28)
            cs, sn = np.cos(angle), np.sin(angle)
            j, i = np.mgrid[-r:r + 1, -r:r + 1]
            u, v = (i * cs + j * sn) / r, j * cs - i * sn
            v += self.rng.normal() * u ** 2
            profile = saturate(1 - np.abs(v)) * saturate(1 - u ** 2)
            profile *= self.rng.uniform(0.25, 1) * self.rng.uniform(0.45, 1, i.shape)
            idx = ((int(y) + j) % SIZE, (int(x) + i) % SIZE)
            mask[idx] = np.maximum(mask[idx], profile)
        return mask


def swatch(name, color, height, roughness, occlusion, metallic=0):
    orm = np.stack(np.broadcast_arrays(occlusion, roughness, metallic), axis=-1)
    return {"BC": bytes8(color / 255),
            "N": normals(height, SPANS[name] / SIZE),
            "ORM": bytes8(orm)}


def plaster(sage):
    # Matching aggregate below the two paint layers makes alignment at a stripe possible.
    n = Field(714).noise
    cast = n(6) * 0.60 + n(17) * 0.48 + n(45) * 0.28 + n(124) * 0.15
    sand = n(240) * 0.60 + n(512) * 0.60 + n() * 0.48
    pinholes = ramp(1.93, 2.95, n(408) + 0.45 * sand + 0.25 * n(53))
    pits = ramp(2.12, 3.05, n(141) + 0.30 * sand + 0.19 * n(23))
    n = Field(397 if sage else 168).noise
    roller = n(12, 2) * 0.40 + n(65, 12) * 0.42 + n(362, 29) * 0.19
    stain = ramp(0.65, 2.7, n(7, 4) + 0.54 * n(58, 8) + 0.21 * n(221, 18))
    tooth = n() * 0.50 + n(373) * 0.45
    enamel = 0.65 if sage else 1
    cavity = enamel * (pinholes * 0.72 + pits)
    h = cast * 0.47 + sand * 0.23 * enamel + tooth * 0.10 - 0.95 * cavity
    tint = [82, 107, 96] if sage else [190, 185, 169]
    tone = cast * 3.7 + roller * 3.7 + sand * 2.6 + tooth * 2.3 - cavity * 34
    color = tint + tone[..., None] - stain[..., None] * [5.0, 8.1, 11.0]
    rough = (0.405 if sage else 0.795) + 0.032 * sand + 0.10 * cavity
    rough += 0.030 * roller + 0.025 * cast + 0.095 * stain
    return swatch("Sage" if sage else "Limewash", color, h, rough,
                  1 - 0.26 * cavity - 0.038 * np.maximum(-sand, 0))


def paving():
    field = Field(1931)
    n = field.noise
    # Ten 200 mm units per repeat. Slight meandering and chips disturb the joint.
    pitch = SIZE / 10
    grit = n()
    grains = n(512)
    warp = lambda: 0.47 * n(14) + 0.16 * n(98) + 0.12 * n(286)
    u, v = (X + warp()) / pitch, (Y + warp()) / pitch
    tiles = (np.floor(v).astype(int) % 10, np.floor(u).astype(int) % 10)

    def kiln():
        return field.rng.standard_normal((10, 10), dtype=np.float32)[tiles]

    d = np.minimum(0.5 - abs(u % 1 - 0.5), 0.5 - abs(v % 1 - 0.5)) * pitch
    chip = ramp(1.90, 3.0, n(218) + 0.40 * grains + 0.2 * grit)
    d -= 2.6 * chip
    tile = ramp(0.58, 1.88, d)
    bevel = ramp(0.48, 3.65, d)
    wash = n(6) * 0.61 + n(42) * 0.27 + n(149) * 0.11
    specks = ramp(1.25, 2.5, grains * 0.72 + grit * 0.71)
    dark = ramp(-1.2, -2.5, grains * 0.72 + grit * 0.71)
    polish = ramp(-0.65, 1.42, n(8) + 0.38 * n(37) + 0.22 * grit)
    drag = field.scratches(129)
    glaze = kiln() * 4.3 + 4.75 * wash + 2.6 * grit + 3.1 * grains
    glaze += 36 * specks - 27 * dark + 21 * drag + 6 * bevel * (1 - bevel)
    ceramic = [96, 93, 85] + glaze[..., None] + kiln()[..., None] * [1.9, 0.5, -1.75]
    mortar = [48, 45, 40] + (6 * wash + 8 * grit + 5 * grains)[..., None]
    color = mix(mortar, ceramic, tile[..., None])
    h = mix(-2.25 + 0.19 * grit, 0.21 * kiln() + 0.055 * grains + 0.095 * wash, bevel)
    h += tile * (0.04 * grit - 0.12 * dark - 0.18 * drag)
    rough = mix(0.84, 0.53 - 0.20 * polish + 0.035 * kiln() + 0.32 * drag, tile)
    return swatch("Paving", color, h, rough + 0.032 * grit, 0.625 + 0.375 * bevel)


def spangles(field):
    # Galvanisation grains with independently oriented internal striations.
    count = 89
    cx, cy, tilt, tone = field.rng.random((4, count, count), dtype=np.float32)
    u, v = [(xy + 0.71 * field.noise(241) + 0.32 * field.noise(529)) *
            (count / SIZE) for xy in (X, Y)]
    col, row = [np.floor(p).astype(np.int32) for p in (u, v)]
    best = np.full_like(X, np.inf)
    result = np.zeros_like(X)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            a, b = col + i, row + j
            idx = (b % count, a % count)
            x, y = u - a - cx[idx], v - b - cy[idx]
            distance = x * x + y * y
            angle = 2 * np.pi * tilt[idx]
            streak = np.sin((x * np.cos(angle) + y * np.sin(angle)) * 21)
            value = 2 * tone[idx] - 1 + 0.32 * streak
            result = np.where(distance < best, value, result)
            best = np.minimum(distance, best)
    return result.astype(np.float32)


def zinc():
    field = Field(540)
    n = field.noise
    grain = spangles(field)
    fine = n()
    brush = 0.65 * n(6, 479) + 0.39 * n(24, 918)
    cloud = n(9) * 0.49 + n(34) * 0.44 + n(97) * 0.25
    chalk = ramp(1.21, 2.94, cloud + 0.47 * n(123) + 0.44 * n(317) + 0.34 * fine)
    scratch = field.scratches(398)
    level = 10.5 * grain + 3.2 * brush + 5.6 * cloud + 3.6 * fine + 43 * scratch
    color = mix([170, 174, 173] + level[..., None],
                [203, 200, 188] + (fine * 8)[..., None], chalk[..., None])
    h = 0.020 * grain + 0.023 * brush + 0.019 * fine - 0.12 * scratch + 0.085 * chalk
    rough = 0.431 + 0.073 * grain + 0.038 * brush + 0.062 * cloud
    rough += 0.024 * fine + 0.25 * chalk - 0.30 * scratch
    return swatch("Zinc", color, h, rough, 1 - 0.046 * scratch, 1 - chalk)


def generate():
    for name, make in (("Limewash", lambda: plaster(False)), ("Sage", lambda: plaster(True)),
                       ("Paving", paving), ("Zinc", zinc)):
        for suffix, pixels in make().items():
            yield f"T_{name}_{suffix}.png", pixels


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    for filename, data in generate():
        Image.fromarray(data).save(DEST / filename)
        print(filename)

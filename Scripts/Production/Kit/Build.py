"""Generate DCC masters under Saved. Promote the reviewed .blend separately."""
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from Geometry import OUT, PARAMETERS, setup, export
from Modules import modules


def build():
    setup()
    catalog = {}
    from Cabinet import cabinet
    parts = [*modules(), *cabinet()]
    for index, part in enumerate(parts):
        obj, hulls = part.build()
        export(obj, hulls)
        catalog[part.name] = dict(size=[round(v, 3) for v in obj.dimensions],
                                  triangles=len(obj.data.loop_triangles), hulls=len(hulls),
                                  materials=[m.name for m in obj.data.materials])
        # Look along +X from the passage. Keep small details in the front row.
        obj.location = (-(index//5)*310, (2-index%5)*320, 0)
        obj.show_name = True
    (OUT / 'Kit.json').write_text(json.dumps(catalog, indent=2) + '\n', encoding='utf-8')
    (OUT / 'Materials.json').write_text(json.dumps(PARAMETERS, indent=2) + '\n', encoding='utf-8')
    # The source file must survive relocation to another workstation.
    bpy.ops.file.pack_all()
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.clip_end = 16000
            space.overlay.show_floor = False
            space.shading.color_type = 'MATERIAL'
            space.shading.show_cavity = True
            region = space.region_3d
            from mathutils import Vector
            region.view_perspective = 'ORTHO'
            region.view_location = (-410, 0, 115)
            region.view_distance = 1320
            region.view_rotation = Vector((1., -.4, -.81)).to_track_quat('-Z', 'Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'TransferKit.blend'), compress=True)
    print("Kit:", len(catalog), "assets,", sum(x["triangles"] for x in catalog.values()),
          "triangles,", sum(x["hulls"] for x in catalog.values()), "convexes")


if __name__ == '__main__':
    build()

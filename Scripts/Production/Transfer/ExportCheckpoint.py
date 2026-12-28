"""Blender background step. Export a bounds receipt, never rewrite the RTX Sealed FBX."""
from itertools import product
import json
import math
import os
from pathlib import Path

import bpy


SEALED = {
    "UCX_SM_Returns_09": ((830, -300.5, 100), (970, -299.5, 240)),
    "UCX_SM_Returns_10": ((1030, -300.5, 100), (1170, -299.5, 240)),
    "UCX_SM_Portals_09": ((1240, -310, 0), (1360, -304, 220)),
    "UCX_SM_Portals_13": ((1040, 297, 0), (1160, 303, 220)),
}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def check_seals(folder, report):
    # Flags in Source.json do not prove that the FBX is the corrected variant.
    for name in ("SM_Returns", "SM_Portals"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.scale_length = .01
        path = folder / "FBX" / (name + ".fbx")
        status = bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
        require(status == {"FINISHED"}, str(path))
        ox, oy, oz = report[name]["at"]
        for key, (low, high) in SEALED.items():
            if not key.startswith("UCX_" + name + "_"):
                continue
            hull = bpy.data.objects[key]
            require(hull.parent and hull.parent.name == name and len(hull.data.vertices) == 8, key)
            points = sorted((ox + x, oy - y, oz + z)
                            for x, y, z in (hull.matrix_world @ v.co for v in hull.data.vertices))
            require(all(math.dist(a, b) < .001 for a, b in zip(points, product(*zip(low, high)))),
                    f"Wrong Sealed bounds: {key}")
            print("SFV_SEALED", key, low, high, flush=True)


def main():
    require(bpy.app.background and not bpy.data.filepath, "Use a fresh Blender background process")
    source = Path(os.environ["SFV_TRANSFER_ENV"]) / "ArtSource/Production/Checkpoint"
    output = Path(os.environ["SFV_TRANSFER_RUN"])
    sealed = Path(os.environ["SFV_TRANSFER_SEALED"])
    names = ("SM_Fabric", "SM_Returns", "SM_Portals", "SM_Sash", "SM_Windows")
    records = json.loads((source / "Post01.json").read_text(encoding="utf-8"))["meshes"]
    with bpy.data.libraries.load(str(source / "Post01.blend"), link=False) as (available, copies):
        require(set(names) <= set(available.objects), "Missing Post01 assembly")
        copies.objects = list(names)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = "CENTIMETERS"
    for obj in copies.objects:
        require(obj and obj.type == "MESH", "Unexpected Blender library object")
        scene.collection.objects.link(obj)
        obj.hide_viewport = False
        obj.hide_set(False)
    bpy.context.view_layer.update()

    report = {}
    for name in names:
        mesh = bpy.data.objects[name]
        spec = records[name]
        pivot = [mesh.location.x, -mesh.location.y, mesh.location.z]
        require(math.dist(pivot, spec["at"]) < .01, f"{name} pivot")
        require(not mesh.parent and math.dist(mesh.scale, (1, 1, 1)) < .0001, f"{name} scale")
        require(len(mesh.data.uv_layers) == 2, f"{name} needs UV0 and UV1")
        require([slot.name for slot in mesh.material_slots] == spec["slots"], f"{name} slot order")
        require(sum(len(face.vertices) - 2 for face in mesh.data.polygons) == spec["tri"], f"{name} triangles")
        corners = [(x, -y, z) for x, y, z in mesh.bound_box]
        bounds = [[fn(col) for col in zip(*corners)] for fn in (min, max)]
        report[name] = {**spec, "bounds": bounds}
    check_seals(sealed, report)
    with (output / "Checkpoint.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)


if __name__ == "__main__":
    main()

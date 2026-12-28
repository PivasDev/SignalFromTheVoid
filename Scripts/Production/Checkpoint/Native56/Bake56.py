"""Recompute UV1 contact visibility for just the five imported assemblies, in Blender."""
import hashlib
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import Contact
from Export56 import BASE, NAMES, checked, open_master


def main():
    if not bpy.app.background or not __debug__:
        raise RuntimeError('Run in a separate headless Blender process')
    output = checked(BASE / 'Contact56' / 'T_PostContact.png')
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(exist_ok=True, parents=True)
    data = open_master()
    # Ray-cast the same planes and world-space UV1 layout as Contact.assign.
    # Avoid shadows from the intercom, shelving, cable runs and other omitted props.
    scene = bpy.data.scenes.new('Post56 Occluders')
    for name in NAMES:
        scene.collection.objects.link(bpy.data.objects[name])
    with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
        assert {o.name for o in bpy.context.scene.objects} == set(NAMES)
        print('POST56 bake', bpy.app.version_string, data['blendSHA256'], NAMES, flush=True)
        Contact.bake(output, samples=22)
    img = bpy.data.images.load(str(output), check_existing=False)
    assert tuple(img.size) == (2048, 2048) and img.has_data
    print('POST56 baked', hashlib.sha256(output.read_bytes()).hexdigest(), output.name)


if __name__ == '__main__':
    main()

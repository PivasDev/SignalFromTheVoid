"""Import original Arrival, Transit and Post01 sources into the UE 5.6.1 chapter."""
import json
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import Mode56
import Transit56

ROOT = HERE.parents[2]
ART = ROOT / 'ArtSource/Production'
ARRIVAL = Mode56.CHAPTER + '/Arrival'
OUT = ROOT / 'Saved/Descent56'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def arrival():
    source = ART / 'Arrival'
    kit, _ = Transit56._helpers()
    kit.LAB = source
    kit.u = Transit56._MeshAPI()
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.PNG 0')
    spec = read(source / 'Modules.json')
    spec['fields']['Footprint'] = dict(span=1024, maps={'M': read(source / 'Textures/Bake.json')})
    textures = {}
    mel = Transit56._Readback()
    for key, field in spec['fields'].items():
        for suffix in field['maps']:
            path = source / 'Textures' / f'T_{key}_{suffix}.png'
            texture = kit.take(path, ARRIVAL + '/Textures', u.Texture2D)
            texture.set_editor_properties(dict(compression_settings=kit.compression[suffix], srgb=suffix == 'BC',
                flip_green_channel=False, never_stream=False, mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
            assert kit.save(texture, False)
            textures[key, suffix] = texture

    def instance(key, parent, values, maps):
        mi = kit.Shaders.asset(ARRIVAL + '/Materials', 'MI_' + key, u.MaterialInstanceConstant,
                               u.MaterialInstanceConstantFactoryNew)
        mel.set_material_instance_parent(mi, kit.load(Transit56.BASE + '/Materials/MI_' + parent))
        for name, value in values.items():
            if isinstance(value, (list, tuple)):
                assert mel.set_material_instance_vector_parameter_value(mi, name, u.LinearColor(*value, 1.)), (key, name)
            else:
                assert mel.set_material_instance_scalar_parameter_value(mi, name, value), (key, name)
        for name, texture in maps.items():
            assert mel.set_material_instance_texture_parameter_value(mi, name, texture)
        mel.update_material_instance(mi)
        assert kit.save(mi, False)

    for key, row in spec['materials'].items():
        parent = {'Tread': 'Steel', 'Buff': 'Nickel', 'Blade': 'Coat', 'Panel': 'Coat'}.get(key, key)
        values, maps = {}, {}
        if parent != key:
            values = dict(Tint=row['tint'], RoughnessBias=row['roughness'], Wear=row['wear'], DetailStrength=row['detail'])
        if key in ('Tread', 'Index'):
            maps = {pin: textures[row['source'], suffix] for pin, suffix in [('Base', 'BC'), ('Normal', 'N'), ('ORM', 'ORM')]}
        instance(key, parent, values, maps)
    instance('Footprint', 'Ground', dict(Center=(300, 0, 0), Extent=(1024, 1024, 0), Density=.88),
             dict(Contact=textures['Footprint', 'M']))
    for name, channel, tint, gloss, density in [('Hand', (1, 0, 0), (.49, .47, .41), .125, .96),
              ('RailWear', (0, 1, 0), (.26, .22, .173), .18, .69), ('Arc', (0, 0, 1), (.012, .01, .008), .33, .47)]:
        instance(name, 'Wheelmark', dict(Channel=channel, Tint=tint, Roughness=gloss, Density=density),
                 dict(Pattern=textures['Contact', 'M']))
    kit.meshes(ARRIVAL, spec)


def main():
    Mode56.guard()
    step = os.environ.get('SFV_DESCENT_STEP')
    if step == 'transit':
        Transit56.import_assets()
    elif step == 'arrival':
        arrival()
    elif step == 'post':
        import Materials56
        Materials56.import_assets()
    elif step == 'ground':
        Transit56.ground()
    elif step == 'dock':
        import Materials56
        Materials56.STEP = 'audit'
        mats = Materials56.materials()
        Materials56.STEP = 'import'
        Materials56.meshes(mats, {'SM_Dock'})
    elif step == 'audit':
        import Audit56
        Audit56.verify()
    else:
        raise ValueError(step)
    print('SFV56 PASS import', step)


if __name__ == '__main__':
    main()

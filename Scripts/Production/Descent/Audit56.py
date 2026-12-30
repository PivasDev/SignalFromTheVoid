"""Cold editor readback. A successful import process alone cannot verify assets."""
import json
from pathlib import Path
import unreal as u
import Materials56
import Transit56

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'Saved/Descent56'


def verify_kit(kit, name):
    source = ROOT / 'ArtSource/Production' / name
    base = '/Game/SFV/Production/Chapter01/' + name
    spec = json.loads((source / 'Modules.json').read_text(encoding='utf-8'))
    report = dict(meshes={}, textures={}, sockets=0, lod1=0, hulls=0)
    reader = kit.reader
    spec['assets'].pop('Metre', None)
    contact = 'Transit' if name == 'Transit' else 'Footprint'
    meta = source / ('Contact/Bake.json' if name == 'Transit' else 'Textures/Bake.json')
    spec['fields'][contact] = dict(maps={'M': json.loads(meta.read_text(encoding='utf8'))})
    for key, field in spec['fields'].items():
        for suffix, data in field['maps'].items():
            tex = kit.load(base + '/Textures/T_' + key + '_' + suffix)
            size = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
            assert size == data['px'], (tex, size, data)
            assert tex.srgb == (suffix == 'BC') and tex.compression_settings == kit.compression[suffix], tex
            assert not tex.get_editor_property('flip_green_channel') and not tex.get_editor_property('never_stream'), tex
            assert tex.get_editor_property('mip_gen_settings') != u.TextureMipGenSettings.TMGS_NO_MIPMAPS
            report['textures'][tex.get_name()] = size
    if name == 'Transit':
        for key, row in json.loads((source / 'Instances.json').read_text()).items():
            mi = kit.load(base + '/Materials/MI_' + key)
            assert mi.get_editor_property('parent').get_name() == row['parent']
            for param, texture in row['maps'].items():
                assert kit.mel.get_material_instance_texture_parameter_value(mi, param).get_name() == texture, (mi, param)
            for param, value in row['values'].items():
                if isinstance(value, list):
                    color = kit.mel.get_material_instance_vector_parameter_value(mi, param)
                    assert max(abs(p-q) for p,q in zip((color.r,color.g,color.b),value)) < .0003, (mi, param)
                else:
                    assert abs(kit.mel.get_material_instance_scalar_parameter_value(mi, param)-value) < .0003, (mi, param)
    for key, row in spec['assets'].items():
        mesh = kit.load(base + '/Meshes/SM_' + key)
        assert not mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
        assert mesh.get_editor_property('light_map_coordinate_index') == 1
        hulls = (reader.get_simple_collision_count if key in ('Floor', 'Ceiling')
                 else reader.get_convex_collision_count)(mesh)
        assert hulls == len(row['hulls']), (name, key, hulls)
        report['hulls'] += hulls
        for tag, transform in row['sockets'].items():
            socket = mesh.find_socket(tag)
            assert socket and (socket.get_editor_property('relative_location')-u.Vector(*transform[:3])).length() < .002
            rotation = socket.get_editor_property('relative_rotation')
            assert abs((rotation.yaw-transform[3]+180)%360-180) < .001
            report['sockets'] += 1
        slots = [str(x.material_slot_name) for x in mesh.get_editor_property('static_materials')]
        assert all(mesh.get_material(i).get_name() == s for i, s in enumerate(slots))
        assert reader.get_lod_count(mesh) == len(row['lods'])
        report['lod1'] += len(row['lods']) - 1
        lods = []
        for i, lod in enumerate(row['lods']):
            settings = reader.get_lod_build_settings(mesh, i)
            assert not settings.recompute_normals and settings.get_editor_property('use_full_precision_u_vs')
            assert reader.get_num_uv_channels(mesh, i) == 2, key
            tris = mesh.get_num_triangles(i)
            assert abs(tris-lod['tri']) <= max(1, lod['tri']*.002), (key, i, tris, lod['tri'])
            sections = {slots[reader.get_lod_material_slot(mesh, i, j)] for j in range(mesh.get_num_sections(i))}
            assert sections == {'MI_'+s for s in lod['slots']}, (name, key, i, sections)
            lods.append(tris)
        report['meshes'][key] = lods
    return report


def verify():
    kit, _ = Transit56._helpers()
    report = {name: verify_kit(kit, name) for name in ('Transit', 'Arrival')}
    Materials56.STEP = 'audit'
    Materials56.meshes(Materials56.materials())
    report['Checkpoint'] = Materials56.report
    (OUT / 'Kits.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    for key, group in report.items():
        print('SFV56 readback', key, len(group['meshes']), 'meshes', len(group['textures']), 'textures')

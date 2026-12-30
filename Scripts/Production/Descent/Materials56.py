"""R03 sealed geometry, Arrival and R04 surfacing, imported from sources with Unreal 5.6.1."""
import hashlib
import json
from pathlib import Path
import sys
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / 'Saved/Descent56/Source'
DEST = '/Game/SFV/Production/Chapter01/Checkpoint'
sys.path.insert(0, str(HERE.parent/'QA'))
import ImportLab as lib
lib.u = u
seed = json.loads((ROOT/'ArtSource/Production/Checkpoint/Unreal56/Readback.json').read_text(encoding='utf8'))
data = json.loads((SOURCE/'Source.json').read_text(encoding='utf8'))
data['paint']['MI_Seal'] = dict(color=[.796,.047,.015], glow=.024, metallic=.08, roughness=.47)
assert len(data['sha256']) == 89
assert data['meshes']['SM_Portals']['hulls'] == 13
STEP = 'import'
mel = u.MaterialEditingLibrary
assets = u.EditorAssetLibrary
reader = u.get_default_object(u.StaticMeshEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
compression = u.TextureCompressionSettings
channels = {'BC': compression.TC_DEFAULT, 'N': compression.TC_NORMALMAP, 'ORM': compression.TC_MASKS}
report = dict(engine=u.SystemLibrary.get_engine_version(), source='Post01+Arrival01',
              texturesSHA256=data['sha256'],
              materials={}, instances={}, meshes={}, textures={})


def local_input(rel):
    path = SOURCE / rel
    assert path.is_file() and path.resolve() == path, path
    return path


def check_filename(asset, path):
    meta = asset.get_editor_property('asset_import_data')
    original = u.Paths.convert_relative_path_to_full(meta.get_first_filename())
    assert Path(original).resolve() == path, (asset.get_name(), original)


def texture(rel, key, subject=''):
    path = local_input(rel)
    directory = DEST + '/Textures'
    invert = key == 'N' and subject in data['opengl']
    # Preserve small lettering on the two LCDs while leaving the surface maps streamed.
    fixed = rel == data['contact'] or (subject == 'Vector' and key == 'BC')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == data['sha256'][path.name]
    native = path.stem in seed['textures'] and path.stem != 'T_PostContact'
    if STEP == 'import' and not native:
        tex = lib.import_asset(path, directory, u.Texture2D)
        tex.set_editor_properties(dict(srgb=key == 'BC', compression_settings=channels[key],
                                       flip_green_channel=invert, never_stream=fixed))
        assert assets.save_loaded_asset(tex, False), rel
    else:
        tex = assets.load_asset(directory + '/' + path.stem)
    if not native:
        check_filename(tex, path)
    size = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    dims = data['sizes'][subject] if subject else ([2048]*2 if rel == data['contact'] else [1024]*2)
    assert size == dims, (path.name, size, dims)
    assert tex.srgb == (key == 'BC') and tex.compression_settings == channels[key], rel
    assert tex.get_editor_property('flip_green_channel') == invert
    assert tex.get_editor_property('mip_gen_settings') != u.TextureMipGenSettings.TMGS_NO_MIPMAPS
    assert tex.get_editor_property('never_stream') == fixed
    report['textures'][path.stem] = dict(size=size, srgb=tex.srgb, resident=fixed, compression=channels[key].name, flipY=invert)
    return tex


def layered(graph, contact, detail):
    prop = u.MaterialProperty
    bc = mel.get_material_property_input_node(graph, prop.MP_BASE_COLOR)
    orm = mel.get_material_property_input_node(graph, prop.MP_ROUGHNESS)

    def node(cls, x, y, **settings):
        item = mel.create_material_expression(graph, cls, x, y)
        if settings:
            item.set_editor_properties(settings)
        return item

    def link(src, channel, dest, port):
        assert mel.connect_material_expressions(src, channel, dest, port), (channel, port)
        return dest

    def scale(src, channel, amount, bias, x, y):
        mult = node(u.MaterialExpressionMultiply, x, y, const_b=amount)
        plus = node(u.MaterialExpressionAdd, x+210, y, const_b=bias)
        link(src, channel, mult, 'A')
        return link(mult, '', plus, 'A')

    def times(a, b, x, y, ch=''):
        item = node(u.MaterialExpressionMultiply, x, y)
        link(a, ch, item, 'A')
        return link(b, '', item, 'B')

    def sample(tex, channel, tiling, y):
        uv = node(u.MaterialExpressionTextureCoordinate, -2250, y, coordinate_index=channel,
                  u_tiling=tiling, v_tiling=tiling)
        mask = node(u.MaterialExpressionTextureSample, -2020, y, texture=tex,
                    sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        return link(uv, '', mask, 'UVs')

    # Broad contact on UV1 follows the room. Medium-distance paint breakup and
    # fine roughness stay on the UV0 tile, independent of the contact atlas.
    shadow = sample(contact, 1, 1., -940)
    micro = sample(detail, 0, 5.37, -510)
    coverage = scale(shadow, 'R', .74, .26, -1720, -900)
    color = scale(micro, 'R', .19, .905, -1720, -670)
    patina = scale(micro, 'B', -.09, 1., -1720, -430)
    gloss = scale(micro, 'G', .48, .76, -1720, -190)
    finish = times(times(coverage, color, -1230, -800), patina, -975, -625)
    assert mel.connect_material_property(times(bc, finish, -206, -410), '', prop.MP_BASE_COLOR)
    assert mel.connect_material_property(times(orm, gloss, -206, 80, 'G'), '', prop.MP_ROUGHNESS)
    assert assets.save_loaded_asset(graph, False)


def print_base(graph, fallback):
    # The runtime sets LettersActive only after validating the FText canvas.
    # An unbound map in the editor still renders the underlying plate.
    prop = u.MaterialProperty.MP_BASE_COLOR
    base = mel.get_material_property_input_node(graph, prop)
    sample = mel.create_material_expression(graph, u.MaterialExpressionTextureSampleParameter2D, -950, -730)
    sample.set_editor_properties(dict(parameter_name='Letters', texture=fallback,
                                      sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS))
    active = mel.create_material_expression(graph, u.MaterialExpressionScalarParameter, -690, -525)
    active.set_editor_properties(dict(parameter_name='LettersActive', default_value=0.))
    weight = mel.create_material_expression(graph, u.MaterialExpressionMultiply, -485, -690)
    assert mel.connect_material_expressions(sample, 'R', weight, 'A')
    assert mel.connect_material_expressions(active, '', weight, 'B')
    ink = mel.create_material_expression(graph, u.MaterialExpressionConstant3Vector, -475, -910)
    ink.set_editor_property('constant', u.LinearColor(.79, .724, .54, 1.))
    over = mel.create_material_expression(graph, u.MaterialExpressionLinearInterpolate, -175, -520)
    for source, dest in ((base, 'A'), (ink, 'B'), (weight, 'Alpha')):
        assert mel.connect_material_expressions(source, '', over, dest)
    assert mel.connect_material_property(over, '', prop)
    assert assets.save_loaded_asset(graph, False)


def masters(maps, contact, detail):
    prop = u.MaterialProperty
    names = ('M_Layered', 'M_WiredGlass', 'M_Idle', 'M_Control', 'M_Fitting', 'M_Legend')
    if STEP == 'import':
        surface = lib.master(DEST, names[0], report, maps['Plaster'])
        layered(surface, contact, detail)
        glass = lib.master(DEST, names[1], report, maps['Haze'])
        glass.set_editor_properties(dict(
            blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
            translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING))
        dirt = mel.get_material_property_input_node(glass, prop.MP_ROUGHNESS)
        opacity = mel.create_material_expression(glass, u.MaterialExpressionMultiply, -215, 390)
        opacity.set_editor_property('const_b', .52)
        assert mel.connect_material_expressions(dirt, 'R', opacity, 'A')
        floor = mel.create_material_expression(glass, u.MaterialExpressionAdd, -35, 430)
        floor.set_editor_property('const_b', .035)
        assert mel.connect_material_expressions(opacity, '', floor, 'A')
        assert mel.connect_material_property(floor, '', prop.MP_OPACITY)
        assert assets.save_loaded_asset(glass, False)
        for key, name, strength in (('Scope', names[2], 3.2), ('Vector', names[3], 1.15)):
            glow = lib.master(DEST, name, report, maps[key])
            color = mel.get_material_property_input_node(glow, prop.MP_BASE_COLOR)
            mul = mel.create_material_expression(glow, u.MaterialExpressionMultiply, -190, -490)
            mul.set_editor_property('const_b', strength)
            assert mel.connect_material_expressions(color, '', mul, 'A')
            if key == 'Vector':
                orm = mel.get_material_property_input_node(glow, prop.MP_ROUGHNESS)
                masked = mel.create_material_expression(glow, u.MaterialExpressionMultiply, 25, -420)
                assert mel.connect_material_expressions(mul, '', masked, 'A')
                assert mel.connect_material_expressions(orm, 'A', masked, 'B')
                mul = masked
            assert mel.connect_material_property(mul, '', prop.MP_EMISSIVE_COLOR)
            assert assets.save_loaded_asset(glow, False)
        lib.master(DEST, names[4], report)
        print_base(lib.master(DEST, names[5], report, maps['Legend']), maps['Legend']['ORM'])
    materials = [assets.load_asset(DEST + '/Materials/' + name) for name in names]
    surface, glass, screen, panel, plain, legend = materials
    assert all(materials) and glass.get_editor_property('blend_mode') == u.BlendMode.BLEND_TRANSLUCENT
    assert isinstance(mel.get_material_property_input_node(glass, prop.MP_OPACITY), u.MaterialExpressionAdd)
    assert all(isinstance(mel.get_material_property_input_node(m, prop.MP_EMISSIVE_COLOR),
                          u.MaterialExpressionMultiply) for m in (screen, panel))
    assert isinstance(mel.get_material_property_input_node(legend, prop.MP_BASE_COLOR),
                      u.MaterialExpressionLinearInterpolate)
    emission = mel.get_material_property_input_node(panel, prop.MP_EMISSIVE_COLOR)
    rough = mel.get_material_property_input_node(panel, prop.MP_ROUGHNESS)
    if isinstance(rough, u.MaterialExpressionAdd):
        # The stencil pass raises roughness while keeping the packed ORM sample.
        assert abs(rough.get_editor_property('const_b')-.225) < .001
        rough, = mel.get_inputs_for_material_expression(panel, rough)
    assert rough in mel.get_inputs_for_material_expression(panel, emission)
    # Verify both samples are connected to the active graph after serialization.
    nodes = set()

    def visit(expr):
        if not expr or expr in nodes:
            return
        nodes.add(expr)
        for item in mel.get_inputs_for_material_expression(surface, expr):
            visit(item)
    for pin in (prop.MP_BASE_COLOR, prop.MP_ROUGHNESS, prop.MP_NORMAL):
        visit(mel.get_material_property_input_node(surface, pin))
    for tex, index, tiling in ((contact, 1, 1.), (detail, 0, 5.37)):
        expr, = [e for e in nodes if isinstance(e, u.MaterialExpressionTextureSample)
                 and e.get_editor_property('texture') == tex]
        uv = mel.get_inputs_for_material_expression(surface, expr)[0]
        assert isinstance(uv, u.MaterialExpressionTextureCoordinate)
        assert uv.get_editor_property('coordinate_index') == index
        assert abs(uv.get_editor_property('u_tiling')-tiling) < .001
        assert abs(uv.get_editor_property('v_tiling')-tiling) < .001
    report['graph'] = {name: mel.get_num_material_expressions(m) for name, m in zip(names, materials)}
    return materials


def materials():
    maps = {name: {key: texture(path, key, name) for key, path in paths.items()}
            for name, paths in data['maps'].items()}
    surface, glass, screen, panel, plain, legend = masters(maps, texture(data['contact'], 'ORM'),
                                                   texture(data['detail'], 'ORM'))
    overrides = {'Haze': glass, 'Scope': screen, 'Vector': panel, 'Legend': legend}
    result = {}
    report['parents'] = {}
    for subject in list(maps) + [key[3:] for key in data['paint']]:
        name = 'MI_'+subject
        parent = overrides.get(subject, surface) if subject in maps else plain
        source = data['paint'].get(name)
        vectors, scalars = {}, {}
        if source:
            color = source['color']
            energy = source['glow'] * 2.45
            vectors = {'Color': u.LinearColor(*color, 1.),
                       'Emission': u.LinearColor(*(v*energy for v in color), 1.)}
            scalars = {'Roughness': source['roughness'], 'Metallic': source['metallic']}
        if STEP == 'import':
            item = u.AssetToolsHelpers.get_asset_tools().create_asset(
                name, DEST+'/Materials', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(item, parent)
            for key, tex in maps.get(subject, {}).items():
                mel.set_material_instance_texture_parameter_value(item, key, tex)
            for key, value in vectors.items():
                mel.set_material_instance_vector_parameter_value(item, key, value)
            for key, value in scalars.items():
                mel.set_material_instance_scalar_parameter_value(item, key, value)
            mel.update_material_instance(item)
            assert assets.save_loaded_asset(item, False), name
        else:
            item = assets.load_asset(DEST + '/Materials/' + name)
        assert item.get_editor_property('parent') == parent, name
        for key, tex in maps.get(subject, {}).items():
            assert mel.get_material_instance_texture_parameter_value(item, key) == tex, name
        for key, value in vectors.items():
            actual = mel.get_material_instance_vector_parameter_value(item, key)
            assert all(abs(getattr(actual, k)-getattr(value, k)) < .001 for k in 'rgba'), name
        for key, value in scalars.items():
            assert abs(mel.get_material_instance_scalar_parameter_value(item, key)-value) < .001
        if subject == 'Legend':
            assert mel.get_material_instance_texture_parameter_value(item, 'Letters') == maps['Legend']['ORM']
            assert mel.get_material_instance_scalar_parameter_value(item, 'LettersActive') == 0.
        result[name] = item
        report['parents'][name] = parent.get_name()
    assert len(result) == len(data["maps"]) + len(data["paint"])
    return result


def meshes(mats, subset=None):
    opts = u.FbxImportUI()
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if STEP == 'import':
        # Preserve the explicit slots, transforms, artist normals, UV0/UV1 and UCX.
        u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
        opts.set_editor_properties(dict(import_mesh=True, import_as_skeletal=False, import_materials=False,
                                        import_textures=False, automated_import_should_detect_type=False,
                                        mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
        opts.static_mesh_import_data.set_editor_properties(dict(
            combine_meshes=True, auto_generate_collision=False, one_convex_hull_per_ucx=True,
            generate_lightmap_u_vs=False, build_nanite=False, reorder_material_to_fbx_order=True,
            normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    result = {}
    for name, spec in data['meshes'].items():
        if subset and name not in subset:
            continue
        directory = DEST + '/Meshes'
        native = name in ('SM_Fabric', 'SM_Windows')
        if STEP == 'import':
            if native:
                mesh = assets.load_asset(directory + '/' + name)
            else:
                task = u.AssetImportTask()
                task.set_editor_properties(dict(filename=str(local_input('FBX/' + name + '.fbx')),
                    destination_path=directory, automated=True, save=False, options=opts, replace_existing=True))
                u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
                mesh, = task.get_objects()
                assert isinstance(mesh, u.StaticMesh) and mesh.get_path_name() == f'{directory}/{name}.{name}'
            for i, entry in enumerate(mesh.get_editor_property('static_materials')):
                mesh.set_material(i, mats[str(entry.material_slot_name)])
            # UV1 stores contact shading. This dynamic-light fixture never uses baked lighting.
            mesh.set_editor_property('light_map_coordinate_index', 0)
            # Millimetre ribs and screw threads collapse in FP16 at tiled coordinates.
            build = reader.get_lod_build_settings(mesh, 0)
            build.set_editor_property('use_full_precision_u_vs', True)
            reader.set_lod_build_settings(mesh, 0, build)
            assert assets.save_loaded_asset(mesh, False), name
        else:
            mesh = assets.load_asset(directory + '/' + name)
        if not native:
            check_filename(mesh, local_input('FBX/' + name + '.fbx'))
        settings = reader.get_lod_build_settings(mesh, 0)
        assert settings.get_editor_property('use_full_precision_u_vs'), name
        assert not settings.recompute_normals and not settings.generate_lightmap_u_vs, name
        assert not mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
        assert mesh.get_num_lods() == 1 and mesh.get_editor_property('light_map_coordinate_index') == 0
        slots = [str(s.material_slot_name) for s in mesh.get_editor_property('static_materials')]
        # Slot indices are part of the G03 handoff. A permutation changes section overrides.
        assert slots == spec['slots'], (name, slots, spec['slots'])
        assert all(mesh.get_material(i) == mats[s] for i, s in enumerate(slots)), name
        indices = [reader.get_lod_material_slot(mesh, 0, i) for i in range(mesh.get_num_sections(0))]
        assert set(indices) == set(range(len(slots))), (name, indices, slots)
        bb = mesh.get_bounding_box()
        size = [round(v, 4) for v in (bb.max - bb.min).to_tuple()]
        actual = dict(size=size, fullPrecisionUV=True, triangles=mesh.get_num_triangles(0),
                      uv=reader.get_num_uv_channels(mesh, 0), hulls=reader.get_convex_collision_count(mesh),
                      slots=slots)
        print('DEScent mesh', name, actual)
        assert actual['uv'] == 2 and actual['hulls'] == spec['hulls'], name
        assert actual['triangles'] == spec['tri'], (name, spec['tri'], actual)
        assert all(abs(a-b) < .05 for a, b in zip(size, spec['size'])), (name, size, spec['size'])
        result[name] = mesh
        report['meshes'][name] = actual
    return result


def import_assets():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    for suffix in ('PNG', 'JPG', 'JPEG'):
        u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.' + suffix + ' 0')
    meshes(materials())
    (SOURCE.parent/'Readback.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')

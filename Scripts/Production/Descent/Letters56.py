"""Bake FText on the kits' existing UVs using UE's own canvas and runtime font."""
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import Mode56
import Signs56
import Stencils56

BASE = Mode56.CHAPTER
lib = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary
bl = u.BlueprintEditorLibrary
render = u.RenderingLibrary
# These are the pixel centres of the factory plates in the original UV layouts.
# The opening sign names the NEXT room, checkpoint 03.
ARRIVAL = [
    ('CheckpointNo', 141, 109, 103, '03'), ('Checkpoint', 698, 109, 68, 'КПП  •  СЕКТОР Б'),
    ('Livery', 1616, 83, 67, 'СЛУЖЕБНЫЙ'), ('Unit', 1616, 164, 38, 'ПОДЪЁМНИК   /   02'),
    ('Housing', 592, 317, 79, 'ЖИЛОЙ СЕКТОР   ↑'), ('Dispatch', 1616, 318, 62, 'ДИСПЕТЧЕР'),
    ('Safety', 448, 493, 56, 'ВНИМАНИЕ'), ('Rule1', 448, 626, 44, 'НЕ ПРИСЛОНЯТЬСЯ'),
    ('Rule2', 448, 748, 44, 'К СТВОРКАМ ДВЕРИ'), ('Rule3', 448, 873, 41, 'ПРИ АВАРИИ НАЖАТЬ'),
    ('Rule4', 448, 989, 44, 'КНОПКУ «СТОП»'), ('Serial', 1248, 485, 54, 'ПС–02    № 4187'),
    ('Weight', 1248, 595, 43, 'ГРУЗ   ДО   2000 КГ'), ('Limit', 1248, 676, 34, 'НЕ БОЛЕЕ  12  ЧЕЛОВЕК'),
    ('Inspection', 1248, 757, 33, 'ОСМОТР     14 / 09'), ('Stop', 1824, 479, 63, 'СТОП'),
    ('Open', 1824, 606, 51, 'ДВЕРИ'), ('Radio', 1824, 736, 42, 'СВЯЗЬ  02'),
    ('Floor', 1248, 925, 99, '− 01'), ('Call', 1824, 866, 46, 'ВЫЗОВ'), ('Bolt', 1824, 993, 49, 'ЗАСОВ'),
    ('Shift', 576, 1149, 73, 'СМЕНА   /   03'), ('Sill', 1600, 1153, 51, 'ОСТОРОЖНО   ПОРОГ'),
    ('Unload', 1444, 1502, 80, 'РАЗГРУЗКА'), ('Panel', 720, 1712, 54, 'РМ   17 / 4'),
    ('Service', 1776, 1714, 49, 'ПС  /  02'), ('LiftDoor', 1236, 1922, 86, 'СЛУЖЕБНЫЙ ЛИФТ')]
TRANSIT = [('Power', 581, 95, 57, 'ЩИТОВАЯ'), ('Feeder', 581, 178, 35, 'СИЛОВОЙ ВВОД'),
           ('Sector', 1406, 122, 81, 'СЕКТОР  Б'), ('Back', 1376, 376, 77, 'КПП')]


def lettering(groups):
    """Keep localisable FText defaults in a data-only Blueprint, including on re-bake."""
    name = 'BP_DescentLettering'
    path = BASE + '/' + name
    if lib.does_asset_exist(path):
        bp = lib.load_asset(path)
    else:
        factory = u.BlueprintFactory()
        factory.set_editor_property('parent_class', u.PrimaryDataAsset)
        bp = u.AssetToolsHelpers.get_asset_tools().create_asset(name, BASE, u.Blueprint, factory)
    text_type = bl.get_basic_type_by_name('text')
    initial = u.get_default_object(bp.generated_class())
    defaults = {}
    for rows in groups:
        for key, x, y, height, caption in rows:
            member = 'Legend' + key
            try:
                initial.get_editor_property(member)
            except Exception:
                assert bl.add_member_variable(bp, member, text_type), member
                defaults[member] = u.Text(caption)
    if defaults:
        bl.compile_blueprint(bp)
        obj = u.get_default_object(bp.generated_class())
        for member, value in defaults.items():
            obj.set_editor_property(member, value)
        assert lib.save_loaded_asset(bp, False)
    obj = u.get_default_object(bp.generated_class())
    texts = {key: obj.get_editor_property('Legend'+key) for rows in groups for key, *_ in rows}
    assert all(isinstance(t, u.Text) and not t.is_empty_or_whitespace() for t in texts.values())
    return texts


def atlas(world, path, rows, labels, font):
    target = render.create_render_target2d(world, 2048, 2048, u.TextureRenderTargetFormat.RTF_RGBA8)
    render.clear_render_target2d(world, target, u.LinearColor(0, 0, 0, 1))
    canvas, size, context = render.begin_draw_canvas_to_render_target(world, target)
    try:
        for key, x, y, height, _ in rows:
            caption = u.TextLibrary.conv_text_to_string(labels[key])
            font.set_editor_property('legacy_font_size', height)
            scale = u.Vector2D(1.,1.)
            if key.startswith(('TX','HS','DV')):
                # Each label lives in its own 512 x 128 px masked cell.
                # Fit translated or edited text with an inset against mip bleed.
                extent = canvas.clipped_text_size(font, caption)
                assert extent.x > 0 and extent.y > 0, (key, caption, extent)
                available = 54 if key.startswith('TXKey') else 459
                scale = u.Vector2D(min(1., available/extent.x), min(1., 125/extent.y))
                if scale.x < .99:
                    print('SFV56 fit', key, round(extent.x), round(scale.x,3))
            canvas.draw_text(font, caption, u.Vector2D(x, y), scale=scale, centre_x=True, centre_y=True,
                             shadow_color=u.LinearColor(0, 0, 0, 0), shadow_offset=u.Vector2D())
    finally:
        render.end_draw_canvas_to_render_target(world, context)
    settings = u.TextureCompressionSettings.TC_MASKS
    if lib.does_asset_exist(path):
        tex = lib.load_asset(path)
        render.convert_render_target_to_texture2d_editor_only(world, target, tex)
    else:
        tex = render.render_target_create_static_texture2d_editor_only(target, path, settings)
    assert tex and tex.get_path_name().split('.')[0] == path, tex
    tex.set_editor_properties(dict(srgb=False, compression_settings=settings, never_stream=False,
                                   mip_gen_settings=u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP))
    assert lib.save_loaded_asset(tex, False)
    render.release_render_target2d(target)
    return tex


def main():
    Mode56.guard()
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    font = u.new_object(u.Font)
    master = lib.load_asset('/Engine/EngineFonts/Roboto')
    font.set_editor_properties(dict(font_cache_type=master.get_editor_property('font_cache_type'),
        composite_font=master.get_editor_property('composite_font'), legacy_font_name='Bold'))
    phase = os.environ.get('SFV_DESCENT_STEP')
    if phase in ('vector','vector-check','vector-lcd','vector-mesh'):
        import Readout56
        Readout56.bake(world,font,lettering,atlas,phase)
        return
    if phase in ('rooms', 'room-ink'):
        import RoomLabels56
        RoomLabels56.bake(world, font, lettering, atlas, refresh=phase == 'room-ink')
        return
    labels = lettering((ARRIVAL, TRANSIT, Signs56.ATLAS))
    for kit, rows in (('Arrival', ARRIVAL), ('Transit', TRANSIT)):
        texture = atlas(world, BASE+'/'+kit+'/Textures/T_'+kit+'Letters_M', rows, labels, font)
        mi = lib.load_asset(BASE+'/'+kit+'/Materials/MI_Index')
        mel.set_material_instance_texture_parameter_value(mi, 'Letters', texture)
        mel.set_material_instance_scalar_parameter_value(mi, 'LettersActive', 1.)
        mel.update_material_instance(mi)
        assert lib.save_loaded_asset(mi, False)
        assert mel.get_material_instance_texture_parameter_value(mi, 'Letters') == texture
        assert mel.get_material_instance_scalar_parameter_value(mi, 'LettersActive') == 1.
    extra = atlas(world, BASE+'/Checkpoint/Textures/T_Directions_M', Signs56.ATLAS, labels, font)
    Stencils56.import_assets(world, extra)
    print('SFV56 PASS lettering', len(labels))


if __name__ == '__main__':
    main()

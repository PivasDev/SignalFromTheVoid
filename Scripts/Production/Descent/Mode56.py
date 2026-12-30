"""Create the visual map's mode, retaining the GTX player and controller."""
import os
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = '/Game/SFV/Production/Chapter01'
ENGINE = '/Script/SignalFromTheVoid.'


def guard():
    if (not __debug__ or not u.SystemLibrary.get_engine_version().startswith('5.6.1-44394996+')
            or Path(u.Paths.convert_relative_path_to_full(u.Paths.get_project_file_path())).resolve()
            != ROOT/'SignalFromTheVoid.uproject'):
        raise RuntimeError('Expected the team project on UE 5.6.1 CL 44394996')


def game_mode(parent_name='SFVProductionMode'):
    parent = u.load_class(None, ENGINE + parent_name)
    assert parent
    library = u.EditorAssetLibrary
    name = 'BP_DescentMode'
    path = CHAPTER + '/' + name
    if library.does_asset_exist(path):
        bp = library.load_asset(path)
    else:
        factory = u.BlueprintFactory()
        factory.set_editor_property('parent_class', parent)
        bp = u.AssetToolsHelpers.get_asset_tools().create_asset(name, CHAPTER, u.Blueprint, factory)
        assert bp
    if not u.MathLibrary.class_is_child_of(bp.generated_class(), parent):
        u.BlueprintEditorLibrary.reparent_blueprint(bp, parent)
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    prototype = u.get_default_object(bp.generated_class())
    prototype.set_editor_property('chapter_id', 'Ch01')
    assert library.save_loaded_asset(bp, False)
    assert str(prototype.get_editor_property('chapter_id')) == 'Ch01'
    assert prototype.get_editor_property('default_pawn_class').get_name() == 'SFVExplorer'
    assert prototype.get_editor_property('player_controller_class').get_name() == 'SFVOperator'
    return bp.generated_class()


if __name__ == '__main__':
    guard()
    step = os.environ.get('SFV_DESCENT_STEP')
    if step not in ('production', 'chapter'):
        raise ValueError(step)
    print('SFV56 PASS mode', game_mode('SFVDescentMode' if step == 'chapter' else 'SFVProductionMode'))

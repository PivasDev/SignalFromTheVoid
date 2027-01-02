"""Map-owned room sound anchors for the RTX 3050 Chapter 01 audio delivery."""
import json
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from Mode56 import guard, CHAPTER

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'Saved/Descent56'
MAP = CHAPTER + '/L_Descent'
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
DATA = Path(__file__).with_name('AudioLayout56.json')
PREFIX = 'SFV.Audio.Room.'


def definitions():
    rows = json.loads(DATA.read_text(encoding='utf8'))
    assert len(rows) == 9
    assert len({row['id'] for row in rows}) == len(rows)
    assert len({row['clip'] for row in rows}) == len(rows)
    assert all(row['id'].startswith(PREFIX) for row in rows)
    return rows


def find():
    found = {}
    for actor in actors.get_all_level_actors():
        for tag in actor.tags:
            key = str(tag)
            if key.startswith(PREFIX):
                assert key not in found, ('Duplicate emitter', key)
                found[key] = actor
    return found


def vec(position):
    return u.Vector(*position)


def verify_loaded():
    expected = definitions()
    found = find()
    assert set(found) == {row['id'] for row in expected}, set(found)
    for row in expected:
        actor = found[row['id']]
        assert isinstance(actor, u.AmbientSound), row['id']
        component = actor.get_component_by_class(u.AudioComponent)
        assert component and not component.get_editor_property('auto_activate'), row['id']
        assert component.get_editor_property('sound') is None, row['id']
        assert actor.get_actor_location() == vec(row['location']), row['id']
        assert list(map(str, actor.tags)) == [row['id']], row['id']
        assert not actor.get_actor_enable_collision(), row['id']
        assert actor.get_editor_property('hidden'), row['id']
    return len(found)


def apply_loaded():
    found = find()
    expected = definitions()
    assert not set(found).difference(row['id'] for row in expected)
    added = 0
    for row in expected:
        key = row['id']
        actor = found.get(key)
        if isinstance(actor, u.TargetPoint):
            assert actors.destroy_actor(actor), key
            actor = None
        if actor is None:
            actor = actors.spawn_actor_from_class(u.AmbientSound, vec(row['location']), u.Rotator(), transient=False)
            actor.set_actor_label('Room audio '+row['name'])
            actor.set_folder_path('Audio/Room anchors')
            added += 1
        assert isinstance(actor, u.AmbientSound), key
        component = actor.get_component_by_class(u.AudioComponent)
        assert component and component.get_editor_property('sound') is None, key
        component.set_editor_property('auto_activate', False)
        actor.set_actor_location(vec(row['location']), False, True)
        actor.set_actor_hidden_in_game(True)
        actor.set_actor_enable_collision(False)
        actor.set_editor_property('tags', [key])
    assert verify_loaded() == len(expected)
    return added


def delivery_status():
    registry = u.AssetRegistryHelpers.get_asset_registry()
    audio = CHAPTER + '/Audio'
    registry.scan_paths_synchronous([audio], force_rescan=True)
    names = {str(item.asset_name) for item in registry.get_assets_by_path(audio, recursive=True)}
    expected = definitions()
    missing = sorted(({row['clip'] for row in expected} | {row['attenuation'] for row in expected}) - names)
    report = dict(anchors=len(expected), missingAudioAssets=missing)
    (OUT/'AudioLayout56.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf8')
    return report


if __name__ == '__main__':
    guard()
    assert levels.load_level(MAP)
    step = os.environ.get('SFV_DESCENT_STEP')
    if step == 'apply':
        print('SFV56 room audio anchors added', apply_loaded())
        assert levels.save_current_level()
    elif step != 'verify':
        raise ValueError(step)
    assert verify_loaded() == 9
    report = delivery_status()
    print('SFV56 PASS audio layout', report)

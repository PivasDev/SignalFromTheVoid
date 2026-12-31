"""Transient visual inspection in the current play world. Never save gameplay data."""
import unreal as u
from Mode56 import CHAPTER

GAME = u.GameplayStatics


def tags(actor):
    return {str(t) for t in actor.get_editor_property('tags')}


def surface(key):
    path = CHAPTER+'/Transit/Materials/MI_'+key
    obj = u.load_asset(path)
    assert obj, key
    return obj


def power(world, reserve):
    """Preview normal and reserve circuits, maintaining the dedicated supply to B04 and B06."""
    on = 'Night' if reserve else 'Day'
    counts = dict(Day=0, Night=0, Permanent=0, Lamp04=0, Line=0)
    for actor in GAME.get_all_actors_of_class(world, u.Light):
        groups = tags(actor) & counts.keys()
        if not groups:
            continue
        key, = groups
        c = actor.get_component_by_class(u.LightComponent)
        counts[key] += 1
        if key in ('Day', 'Night'):
            c.set_visibility(key == on)
            assert c.is_visible() == (key == on)
        elif key == 'Permanent':
            assert c.is_visible(), key
    assert min(counts.values()) > 0
    off, red = surface('Quiet'), surface('Safety')
    lit, dim = surface('Tube'), surface('ColdRed')
    for actor in GAME.get_all_actors_of_class(world, u.StaticMeshActor):
        keys = tags(actor)
        c = actor.static_mesh_component
        if 'Fluorescence' in keys or 'Emergency' in keys:
            actor.set_actor_hidden_in_game(on not in keys)
            c.set_visibility(on in keys)
            continue
        if 'Permanent' in keys or not keys:
            continue
        for slot, mat in (('MI_Tube', off if reserve else lit), ('MI_ColdRed', red if reserve else dim)):
            i = c.get_material_index(slot)
            if i >= 0:
                c.set_material(i, mat)
                assert c.get_material(i) == mat
    print('SFV56 supply', on, counts)
    return counts


def receipt(world, issued):
    changed = {}
    for actor in GAME.get_all_actors_of_class(world, u.StaticMeshActor):
        keys = tags(actor) & {'Duplicate471','Report471','BandOpen','BandClosed'}
        if not keys:
            continue
        key, = keys
        assert key not in changed, key
        visible = issued != (key == 'BandClosed')
        actor.set_actor_hidden_in_game(not visible)
        actor.static_mesh_component.set_visibility(visible)
        assert actor.static_mesh_component.is_visible() == visible
        changed[key] = visible
    assert len(changed) == 4, changed
    print('SFV56 report preview', changed)
    return changed

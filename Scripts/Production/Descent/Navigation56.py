"""Staff navigation for full L_Descent. Save and reload after place(b), then
rebuild(world), save again and verify(world) on a fresh load or in PIE.
"""
import math

import unreal as u

import CheckAnchors


CENTER = (2300, 100, 150)
EXTENT = (900, 210, 210)
STAFF = ('Post', 'Listen', 'Block')
NAV = u.NavigationSystemV1
actors = u.GameplayStatics.get_all_actors_of_class


def _bounds(volume):
    center, extent = (v.to_tuple() for v in volume.get_actor_bounds(False))
    if math.dist(center, CENTER) > .1 or math.dist(extent, EXTENT) > .1:
        raise RuntimeError(f'Staff NavMesh bounds {center} ± {extent}, expected {CENTER} ± {EXTENT}')
    return dict(center=center, extent=extent)


def place(b):
    volume = b.spawn(u.NavMeshBoundsVolume, CENTER, 'Staff navigation', folder='Navigation')
    _, size = volume.get_actor_bounds(False)
    if min(size.to_tuple()) <= 0:
        raise RuntimeError(f'NavMeshBoundsVolume has no brush: {size}')
    volume.set_actor_scale3d(u.Vector(*(a / c for a, c in zip(EXTENT, size.to_tuple()))))
    _bounds(volume)
    world = volume.get_world()
    if not NAV.get_navigation_system(world):
        settings = world.get_world_settings()
        settings.set_editor_property('navigation_system_config', u.NavigationSystemConfig(outer=settings))
    return volume


def _system(world):
    level = u.GameplayStatics.get_current_level_name(world)
    if level != 'L_Descent':
        raise RuntimeError(f'Expected L_Descent, got {level}')
    meshes = actors(world, u.RecastNavMesh)
    if len(meshes) != 1:
        raise RuntimeError(f'Expected one RecastNavMesh before navigation query, found {len(meshes)}. '
                           'Reload the map with the saved bounds in the full editor.')
    return meshes[0]


def pie_bounds(world):
    # Static NavigationSystemV1 script calls resolve GetWorld on an outer-less
    # class default during PIE in 5.6. Query the actual level actors here.
    # Issue path requests via AIBlueprintHelperLibrary on the live controller.
    mesh = _system(world)
    volume, = actors(world, u.NavMeshBoundsVolume)
    spec = CheckAnchors.read_spec('full')
    goals = {k: spec['Ch01.Staff.'+k][:3] for k in STAFF}
    return dict(bounds=_bounds(volume), recast=mesh.get_name(), goals=goals)


def rebuild(world):
    # UE 5.6 only dispatches RebuildNavigation for a registered NavDataSet.
    # Build() waits for tile generation. Never rebuild in the readback audit.
    _system(world)
    u.SystemLibrary.execute_console_command(world, 'RebuildNavigation')
    return verify(world)


def _anchors(world, mesh):
    marks = actors(world, u.TargetPoint)
    spec = CheckAnchors.read_spec('full')
    projected = {}
    for key in STAFF:
        tag = 'Ch01.Staff.' + key
        found = [a for a in marks if a.actor_has_tag(tag)]
        if len(found) != 1:
            raise RuntimeError(f'{tag}: found {len(found)} TargetPoints')
        xyz = found[0].get_actor_location()
        if math.dist(xyz.to_tuple(), spec[tag][:3]) > .01:
            raise RuntimeError(f'{tag}: {xyz} differs from §4.1 {spec[tag][:3]}')
        point = NAV.project_point_to_navigation(world, xyz, mesh, None, u.Vector(15, 15, 20))
        if point is None or math.dist(xyz.to_tuple()[:2], point.to_tuple()[:2]) > 15:
            raise RuntimeError(f'{tag}: no walkable surface within 15 cm XY / 20 cm Z of {xyz}, got {point}')
        projected[key] = point
    return projected


def _route(world, mesh, name, start, end, ignore):
    path = NAV.find_path_to_location_synchronously(world, start, end, mesh)
    if not path or not path.is_valid() or path.is_partial():
        raise RuntimeError(f'{name}: missing, invalid or partial path from {start} to {end}')
    points = [p.to_tuple() for p in path.path_points]
    if (len(points) < 2 or math.dist(points[0], start.to_tuple()) > 1
            or math.dist(points[-1], end.to_tuple()) > 1):
        raise RuntimeError(f'{name}: wrong path endpoints {points}, expected {start} to {end}')
    # The default Recast agent can be only 144 cm tall. Sweep the actual staff
    # capsule over the flat Z=0 corridor with Walk56's 3 cm floor clearance.
    centers = [u.Vector(x, y, 91) for x, y, z in points]
    for a, b in zip(centers, centers[1:]):
        hit = u.SystemLibrary.capsule_trace_single_by_profile(
            world, a, b, 34., 88., 'Pawn', False, ignore, u.DrawDebugTrace.NONE)
        if hit:
            raise RuntimeError(f'{name}: R34 H176 blocked {a} to {b}: {hit.to_tuple()}')
    return dict(length_cm=path.get_path_length(), points=points)


def verify(world, *, editor=True):
    mesh = _system(world)
    if NAV.is_navigation_being_built(world):
        raise RuntimeError('L_Descent navigation still building, retry on a later tick')
    volumes = actors(world, u.NavMeshBoundsVolume)
    if len(volumes) != 1:
        raise RuntimeError(f'Expected one staff NavMeshBoundsVolume, found {len(volumes)}')
    bounds = _bounds(volumes[0])
    marks = _anchors(world, mesh)
    ignore = actors(world, u.Pawn)
    routes = {}
    for a, b in (('Post', 'Listen'), ('Listen', 'Post'), ('Post', 'Block'),
                 ('Block', 'Post'), ('Block', 'Listen')):
        name = a + '->' + b
        routes[name] = _route(world, mesh, name, marks[a], marks[b], ignore)
    data = dict(bounds=bounds, capsule_radius=34, capsule_height=176,
                projected={k: v.to_tuple() for k, v in marks.items()}, routes=routes)
    if editor:  # Editor-only Recast construction metadata is stripped in -game.
        data.update(recast_radius=mesh.get_editor_property('agent_radius'),
                    recast_height=mesh.get_editor_property('agent_height'))
    return data

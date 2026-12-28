"""UE 5.6.1 Python commandlet. Import source meshes in memory, trace a disposable world, save nothing."""
import json
import math
import os
from pathlib import Path

import unreal as ue


run = Path(os.environ["SFV_TRANSFER_RUN"]).resolve()
art = Path(os.environ["SFV_TRANSFER_ENV"]).resolve() / "ArtSource/Production"
asset_path = "/Game/SFV/Production/TransferProbe/" + run.name
results = {"engine": ue.SystemLibrary.get_engine_version(), "meshes": {}, "probes": [], "rays": [], "sockets": {}}


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def import_mesh(path, spec):
    name = path.stem
    require(path.is_file() and path.suffix.lower() == ".fbx" and path.stat().st_size > 10000, f"Source {path}")
    task = ue.AssetImportTask()
    options = ue.FbxImportUI()
    options.set_editor_properties(dict(import_mesh=True, import_as_skeletal=False, import_materials=False,
                                       import_textures=False, automated_import_should_detect_type=False,
                                       mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH))
    options.static_mesh_import_data.set_editor_properties(dict(
        combine_meshes=True, auto_generate_collision=False, one_convex_hull_per_ucx=True,
        generate_lightmap_u_vs=False, build_nanite=False, reorder_material_to_fbx_order=True,
        normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    task.set_editor_properties(dict(filename=str(path), destination_path=asset_path, options=options,
                                    automated=True, replace_existing=False, save=False))
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported = task.get_objects()
    require(len(imported) == 1 and isinstance(imported[0], ue.StaticMesh), f"{name} must import as one mesh")
    mesh = imported[0]
    require(mesh.get_name() == name and mesh.get_path_name().startswith(asset_path + "/"), f"{name} package")
    reader = ue.get_default_object(ue.StaticMeshEditorSubsystem)
    slots = [str(s.material_slot_name) for s in mesh.get_editor_property("static_materials")]
    box = mesh.get_bounding_box()
    bounds = [[p.x, p.y, p.z] for p in (box.min, box.max)]
    row = dict(tri=mesh.get_num_triangles(0), hulls=reader.get_convex_collision_count(mesh),
               uv=reader.get_num_uv_channels(mesh, 0), slots=slots, bounds=bounds)
    results["meshes"][name] = row
    require(not mesh.get_editor_property("nanite_settings").get_editor_property("enabled"), f"{name} Nanite")
    require(row["hulls"] == spec["hulls"] and row["uv"] == 2, f"{name} wrong UCX/UV: {row}")
    require(slots == spec["slots"], f"{name} slot order: {slots}, expected {spec['slots']}")
    require(abs(row["tri"] - spec["tri"]) <= max(1, .01 * spec["tri"]), f"{name} triangles: {row['tri']}")
    require(all(math.dist(a, b) < .1 for a, b in zip(bounds, spec["bounds"])), f"{name} unit/pivot: {bounds}")
    ue.log(f"SFV_NATIVE {name} triangles={row['tri']} hulls={row['hulls']} uv={row['uv']} slots={len(slots)}")
    return mesh


def main():
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.get_project_file_path())).resolve()
    require(project.name == "SignalFromTheVoid.uproject" and results["engine"].startswith("5.6.1-"), "Wrong project or UE")
    require(run.parent == project.parent / "Saved/GtxTransfer" and run.name.isalnum(), "Wrong transfer run")
    require("-SFVTransferQA" in ue.SystemLibrary.get_command_line() and ue.SystemLibrary.is_unattended(),
            "Run through CheckTransfer.py in a dedicated editor process")
    world = ue.EditorLoadingAndSavingUtils.new_blank_map(False)
    require(world and not world.get_path_name().startswith("/Game/"), "Need an unsaved empty world")
    # Select the same FBX importer as the source audit for this commandlet process only.
    ue.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 0")
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    vector = ue.Vector

    def place(mesh, at, yaw=0):
        actor = actors.spawn_actor_from_class(ue.StaticMeshActor, vector(*at), ue.Rotator(yaw=yaw), transient=True)
        comp = actor.static_mesh_component
        comp.set_mobility(ue.ComponentMobility.MOVABLE)
        comp.set_static_mesh(mesh)
        comp.set_collision_profile_name("BlockAll")
        # ECollisionResponse::ECR_Block is 2 in the 5.6.1 EngineTypes.h.
        for channel in (ue.CollisionChannel.ECC_PAWN, ue.CollisionChannel.ECC_VISIBILITY):
            require(comp.get_collision_response_to_channel(channel).value == 2,
                    f"{mesh.get_name()} must block {channel}")
        return actor

    def blocked(start, end, ignore):
        return ue.SystemLibrary.line_trace_single(world, vector(*start), vector(*end),
                                                  ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignore,
                                                  ue.DrawDebugTrace.NONE, True) is not None

    def ray(label, start, end, hidden, ignore=None):
        hit = blocked(start, end, [ignore] if ignore else [])
        row = dict(label=label, start=start, end=end, visibility=hit, expected=hidden,
                   ignored=ignore.get_name() if ignore else None)
        results["rays"].append(row)
        require(hit == hidden, f"Unexpected Visibility: {row}")

    def probe(label, start, end, stop, hidden):
        # Only the tested meshes exist here. Trace their simple collision with the Production
        # standing capsule at Z=93 and the player's separate eye ray at Z=160.
        def point(xy, z):
            return vector(*xy, z)

        capsule = ue.SystemLibrary.capsule_trace_single_by_profile(
            world, point(start, 93), point(end, 93), 34, 88, "Pawn",
            False, [], ue.DrawDebugTrace.NONE, True)
        sight = blocked((*start, 160), (*end, 160), [])
        row = dict(label=label, start=start, end=end, capsule=capsule is not None, visibility=sight,
                   expected_capsule=stop, expected_visibility=hidden)
        results["probes"].append(row)
        require((row["capsule"], row["visibility"]) == (stop, hidden), f"{row} expected {(stop, hidden)}")

    def source(group, key):
        spec = read(art / group / "Modules.json")["assets"][key]
        lod = spec["lods"][0]
        mesh = import_mesh(art / group / "FBX" / ("SM_" + key + ".fbx"),
                           dict(tri=lod["tri"], slots=["MI_" + s for s in lod["slots"]],
                                hulls=len(spec["hulls"]), bounds=lod["bounds"]))
        # RTX authors the sockets in Modules.json, not in the mesh FBX.
        if group == "Arrival":
            for name, pos in spec["sockets"].items():
                if not name.startswith("Use"):
                    continue
                socket = ue.StaticMeshSocket(outer=mesh)
                socket.set_editor_properties(dict(socket_name=name, relative_location=vector(*pos[:3]),
                                                  relative_rotation=ue.Rotator(yaw=pos[3]),
                                                  relative_scale=vector(1, 1, 1)))
                mesh.add_socket(socket)
        return mesh

    checkpoint = read(run / "Checkpoint.json")
    sealed = Path(os.environ["SFV_TRANSFER_SEALED"]) / "FBX"
    post = {}
    for name in ("SM_Fabric", "SM_Returns", "SM_Portals", "SM_Sash", "SM_Windows"):
        mesh = import_mesh(sealed / (name + ".fbx"), checkpoint[name])
        # SM_Windows is visual only. Its two blockers belong to SM_Returns.
        if checkpoint[name]["hulls"]:
            post[name] = place(mesh, checkpoint[name]["at"])
    for y in (-20, 0, 20):
        probe("post east", (660, y), (1780, y), False, False)
        probe("post west", (1780, y), (660, y), False, False)
    probe("post liner", (660, 30), (1780, 30), True, False)
    probe("post west end", (660, 0), (550, 0), True, True)
    probe("post east end", (1780, 0), (1910, 0), True, True)
    for x in (900, 1100):
        probe("post window", (x, -180), (x, -350), True, True)
    for x, side in ((1300, -1), (1100, 1)):
        probe("post side door front", (x, side * 200), (x, side * 400), True, True)
        probe("post side door back", (x, side * 400), (x, side * 200), True, True)

    # Each ray traverses a former gap. Ignoring just the intended mesh must
    # reopen it, so nearby scenery cannot accidentally pass a blocked-ray test.
    for owner, x, y, dx, bottom, top in (("SM_Returns", 900, -300, 65, 104, 236),
                                         ("SM_Returns", 1100, -300, 65, 104, 236),
                                         ("SM_Portals", 1300, -307, 59.75, .5, 219.5),
                                         ("SM_Portals", 1100, 300, 59.75, .5, 219.5)):
        for px, z in ((x - dx, 165), (x + dx, 165), (x, bottom), (x, top)):
            for offset in (-50, 50):
                start, end = (px, y - offset, z), (px, y + offset, z)
                ray(owner + " sealed", start, end, True)
                ray(owner + " without blocker", start, end, False, post[owner])

    place(source("Transit", "Wall180"), (0, 2000, 0))
    probe("solid wall", (-110, 2000), (110, 2000), True, True)
    pane = place(source("Transit", "Pane"), (0, 2400, 0))
    probe("glass", (-110, 2400), (110, 2400), True, True)
    # Negative controls. A broad object query can hit a mesh that ignores the player.
    # Change just one response at a time and verify the other channel independently.
    glass = pane.static_mesh_component
    for channel, stop, hidden in ((ue.CollisionChannel.ECC_PAWN, False, True),
                                  (ue.CollisionChannel.ECC_VISIBILITY, True, False)):
        previous = glass.get_collision_response_to_channel(channel)
        # Obtain ECR_Ignore (0) from the actual response enum returned by the component.
        glass.set_collision_response_to_channel(channel, type(previous).cast(0))
        probe("glass ignores " + ("Pawn" if hidden else "Visibility"),
              (-110, 2400), (110, 2400), stop, hidden)
        glass.set_collision_response_to_channel(channel, previous)
    probe("glass restored", (-110, 2400), (110, 2400), True, True)
    for key in ("Portal", "Jamb", "Sill"):
        place(source("Transit", key), (800, 2000, 0))
    leaf = place(source("Transit", "Leaf"), (788, 1937.3, 0))
    probe("closed transit leaf", (580, 2000), (990, 2000), True, True)
    leaf.set_actor_rotation(ue.Rotator(yaw=90), False)
    for y in (1980, 2000, 2020):
        probe("open transit entrance", (580, y), (990, y), False, False)
        probe("open transit return", (990, y), (580, y), False, False)

    layout = read(art / "Arrival/Layout.json")
    parts = {item["id"]: item for item in layout["items"]}
    lift = {}
    for key in ("LiftFrame", "LiftDoorGear", "LiftLeft", "LiftRight", "LiftConsole",
                "LandingLintel", "LandingBar", "ArrivalRadio", "LatchBed"):
        part = parts[key + "_01"]
        x, y, z = part["at"]
        lift[key] = place(source("Arrival", key), (x, y + 4000, z), part["yaw"])
    probe("closed lift", (90, 4000), (300, 4000), True, True)
    probe("bar in place", (660, 4000), (890, 4000), True, False)
    expected = {"Ch01.Lift.Doors", "Ch01.Lift.Stop", "Ch01.Lift.Intercom", "Ch01.Reception.Latch"}
    require(len(layout["points"]) == 4 and {p["id"] for p in layout["points"]} == expected, "Arrival IDs")
    for point in layout["points"]:
        label = point["id"]
        comp = lift[parts[point["owner"]]["key"]].static_mesh_component
        socket = point["socket"]
        require(comp.does_socket_exist(socket), f"Missing {label} socket")
        target = comp.get_socket_location(socket)
        coords = (target.x, target.y - 4000, target.z)
        yaw = comp.get_socket_rotation(socket).yaw
        require(math.dist(coords, point["at"]) < .02 and abs(abs(yaw) - 180) < .01, f"{label} transform")
        x, y, z = point["approach"]
        eye, at = (x, y + 4000, z), (target.x, target.y, target.z)
        require(x < target.x and math.dist(eye, at) < point["reach"] == 200 and not point["twoSided"]
                and point["minCosine"] == .97 and point["hold"] == 0, f"{label} action")
        results["sockets"][label] = dict(socket=socket, at=coords, yaw=yaw, approach=point["approach"])
        ray(label + " direct", eye, at, False)
        pane.set_actor_location(vector((x + target.x) / 2, target.y, 0), False, True)
        ray(label + " glass", eye, at, True)
        ray(label + " without glass", eye, at, False, pane)
        pane.set_actor_location(vector(0, 2400, 0), False, True)
    for key, offset in (("LiftLeft", -63), ("LiftRight", 63), ("LandingBar", 130)):
        actor = lift[key]
        actor.set_actor_location(actor.get_actor_location() + vector(0, offset, 0), False, True)
    for y in (3980, 4000, 4020):
        probe("arrival outbound", (90, y), (890, y), False, False)
        probe("arrival return", (890, y), (90, y), False, False)
    probe("lift liner", (90, 4030), (300, 4030), True, False)
    require(len(results["meshes"]) == 20 and len(results["probes"]) == 36 and len(results["rays"]) == 76
            and len(results["sockets"]) == 4, "Incomplete import or route")
    results["passed"] = True
    ue.log("SFV_NATIVE_TRANSFER PASS meshes=20 probes=36 rays=76 sockets=4")


if __name__ == "__main__":
    try:
        main()
    finally:
        (run / "Native.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

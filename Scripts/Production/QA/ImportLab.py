r"""Headless compatibility probe, strictly in Saved/ImportLab on UE 5.9.0.

py -3.13 -B Scripts/Production/QA/ImportLab.py --engine "C:\path\to\UE_5.9"

Use --surfaces-only to test the PNGs before the FBX export exists. Each run
gets a fresh /Game/SFV folder inside the disposable project. Never copy these
packages to the game. NullRHI verifies graph wiring, not shaders or gameplay.
"""

import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[3]
LAB = ROOT / "Saved" / "ImportLab"
PROJECT = LAB / "ImportLab.uproject"
DESCRIPTOR = {"FileVersion": 3, "EngineAssociation": "5.9",
              "Description": "SFV isolated import test"}
TEXTURES = ROOT / "ArtSource" / "Production" / "Textures"
EXPORT = ROOT / "Saved" / "Production" / "FBX"
MANIFEST = EXPORT.parent / "Kit.json"
PALETTE = EXPORT.parent / "Materials.json"
SURFACES = ("Limewash", "Sage", "Paving", "Zinc")
SAMPLERS = {"BC": "COLOR", "N": "NORMAL", "ORM": "MASKS"}


def require(condition, text):
    if not condition:
        raise RuntimeError(str(text))


def guard():
    """Reject path redirects, other projects or additional game code."""
    for path in (LAB, PROJECT, LAB / "Content", LAB / "User", LAB / "Saved"):
        require(path.resolve() == path, f"Unexpected redirect {path}")
    if PROJECT.exists():
        require(json.loads(PROJECT.read_text(encoding="utf-8")) == DESCRIPTOR, PROJECT)
    elif LAB.exists():
        require(not any(LAB.iterdir()), f"Occupied folder {LAB}")
    for folder in ("Source", "Plugins"):
        require(not (LAB / folder).exists(), f"Unexpected {folder} in {LAB}")


def launch():
    import argparse
    import os
    import subprocess
    import uuid

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--surfaces-only", action="store_true")
    args = parser.parse_args()
    engine = args.engine.resolve() / "Engine"
    version = json.loads((engine / "Build/Build.version").read_text(encoding="utf-8"))
    require([version[k + "Version"] for k in ("Major", "Minor", "Patch")] == [5, 9, 0],
            "This import lab targets UE 5.9.0 only")
    guard()
    if not args.surfaces_only:
        require(MANIFEST.is_file() and PALETTE.is_file() and any(EXPORT.glob("SM_*.fbx")),
                f"Export the FBX files, {MANIFEST} and {PALETTE} first")
    if not PROJECT.exists():
        LAB.mkdir(parents=True, exist_ok=True)
        with PROJECT.open("x", encoding="utf-8") as file:
            json.dump(DESCRIPTOR, file)
    (LAB / "Content").mkdir(exist_ok=True)
    run = "Run_" + uuid.uuid4().hex[:12]
    log = LAB / (run + ".log")
    report = LAB / (run + ".json")
    env = dict(os.environ, SFV_LAB_RUN=run, SFV_LAB_SURFACES=str(int(args.surfaces_only)))
    cmd = [str(engine / "Binaries/Win64/UnrealEditor-Cmd.exe"), str(PROJECT),
           "-run=pythonscript", "-script=" + str(Path(__file__).resolve()),
           "-nullrhi", "-unattended", "-nosound", "-nop4", "-NoLiveCoding",
           "-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities",
           "-userdir=" + str(LAB / "User"), "-DDC=(ZenLocal(Sandbox=SFVImportLab))",
           "-NoShaderCompile", "-stdout", "-FullStdOutLogOutput"]
    print(log, flush=True)
    with log.open("xb") as stream:
        for mode in ("import", "reload"):
            env["SFV_LAB_MODE"] = mode
            result = subprocess.run(cmd, cwd=LAB, env=env, stdout=stream, stderr=subprocess.STDOUT)
            require(result.returncode == 0 and report.is_file(), f"{mode} failed, see {log}")
    print(report)
    data = json.loads(report.read_text(encoding="utf-8"))
    print(data["version"], {key: len(data[key]) for key in ("textures", "materials", "instances", "meshes")})
    require(data.get("reloaded"), "The second commandlet did not verify the saved packages")
    require(not data["mismatches"], json.dumps(data["mismatches"], indent=2))


def import_asset(source, dest, kind, options=None):
    task = u.AssetImportTask()
    task.set_editor_properties(dict(filename=str(source), destination_path=dest,
                                    automated=True, save=False))
    if options is not None:
        task.set_editor_property("options", options)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    objects = task.get_objects()
    require(len(objects) == 1 and isinstance(objects[0], kind),
            f"{source.name} produced {task.imported_object_paths}")
    item = objects[0]
    require(item.get_path_name() == f"{dest}/{source.stem}.{source.stem}", item.get_path_name())
    return item


def surface_maps(base, name, result):
    opts = u.TextureCompressionSettings
    maps = {}
    for key, compression in (("BC", opts.TC_DEFAULT), ("N", opts.TC_NORMALMAP),
                             ("ORM", opts.TC_MASKS)):
        source = TEXTURES / f"T_{name}_{key}.png"
        item = import_asset(source, base + "/Textures", u.Texture2D)
        item.set_editor_properties(dict(srgb=key == "BC", compression_settings=compression))
        require(u.EditorAssetLibrary.save_loaded_asset(item, False), source)
        size = [item.blueprint_get_size_x(), item.blueprint_get_size_y()]
        require(size == [1024, 1024] and item.srgb == (key == "BC")
                and item.compression_settings == compression, source)
        if key == "N":
            require(not item.get_editor_property("flip_green_channel"), source)
        result["textures"][source.stem] = dict(size=size, srgb=item.srgb,
                                                compression=compression.name)
        maps[key] = item
    return maps


def master(base, name, result, maps=None):
    """Build a shared graph. NullRHI saves its expressions without compiling shaders."""
    mel = u.MaterialEditingLibrary
    material = u.AssetToolsHelpers.get_asset_tools().create_asset(
        name, base + "/Materials", u.Material, u.MaterialFactoryNew())
    nodes, links = {}, {}

    def parameter(key, kind, **properties):
        node = mel.create_material_expression(material, kind, -500, len(nodes) * 330 - 300)
        node.set_editor_properties(dict(parameter_name=key, **properties))
        nodes[key] = node

    def connect(target, key, channel=""):
        prop = getattr(u.MaterialProperty, "MP_" + target)
        require(mel.connect_material_property(nodes[key], channel, prop), (name, target))
        links[prop.name] = [key, channel]

    if maps:
        for key in ("BC", "ORM", "N"):
            parameter(key, u.MaterialExpressionTextureSampleParameter2D, texture=maps[key],
                      sampler_type=getattr(u.MaterialSamplerType, "SAMPLERTYPE_" + SAMPLERS[key]))
        connect("BASE_COLOR", "BC")
        connect("NORMAL", "N")
        connect("AMBIENT_OCCLUSION", "ORM", "R")
        connect("ROUGHNESS", "ORM", "G")
        connect("METALLIC", "ORM", "B")
    else:
        parameter("Color", u.MaterialExpressionVectorParameter, default_value=u.LinearColor(1, 1, 1, 1))
        parameter("Metallic", u.MaterialExpressionScalarParameter, default_value=0.0)
        parameter("Roughness", u.MaterialExpressionScalarParameter, default_value=0.5)
        parameter("Emission", u.MaterialExpressionVectorParameter, default_value=u.LinearColor(0, 0, 0, 1))
        connect("BASE_COLOR", "Color")
        connect("METALLIC", "Metallic")
        connect("ROUGHNESS", "Roughness")
        connect("EMISSIVE_COLOR", "Emission")
        if name == "M_Glass":
            material.set_editor_properties(dict(blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
                translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE))
            parameter("Opacity", u.MaterialExpressionScalarParameter, default_value=0.10)
            connect("OPACITY", "Opacity")
    require(mel.get_num_material_expressions(material) == len(nodes), name)
    require(u.EditorAssetLibrary.save_loaded_asset(material, False), name)
    result["materials"][name] = links
    return material


def instance(base, name, parent, result, textures=None, parameters=None):
    # Asset names from the exported palette may not include package paths.
    require(re.fullmatch(r"MI_[A-Za-z0-9_]+", name) and name not in result["instances"], name)
    mel = u.MaterialEditingLibrary
    item = u.AssetToolsHelpers.get_asset_tools().create_asset(
        name, base + "/Materials", u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(item, parent)
    values = {}
    for key, tex in (textures or {}).items():
        require(mel.set_material_instance_texture_parameter_value(item, key, tex), (name, key))
        values[key] = tex.get_name()
    for key, value in (parameters or {}).items():
        if isinstance(value, list):
            ok = mel.set_material_instance_vector_parameter_value(item, key, u.LinearColor(*value, 1))
        else:
            ok = mel.set_material_instance_scalar_parameter_value(item, key, value)
        require(ok, (name, key))
        values[key] = value
    mel.update_material_instance(item)
    require(u.EditorAssetLibrary.save_loaded_asset(item, False), name)
    result["instances"][name] = dict(parent=parent.get_name(), parameters=values)
    return item


def build_materials(base, result, surfaces_only):
    maps = {name: surface_maps(base, name, result) for name in SURFACES}
    surface = master(base, "M_Surface", result, maps["Limewash"])
    materials = {}
    for subject, textures in maps.items():
        name = "MI_" + subject
        materials[name] = instance(base, name, surface, result, textures=textures)
    if surfaces_only:
        return materials
    paint = master(base, "M_Paint", result)
    glass = master(base, "M_Glass", result)
    for name, entry in json.loads(PALETTE.read_text(encoding="utf-8-sig")).items():
        color = entry["color"]  # Blender exports linear values, including emissive tints.
        values = dict(Color=color, Metallic=entry["metallic"], Roughness=entry["roughness"],
                      Emission=[c * entry["glow"] for c in color])
        parent = paint
        if entry["glass"]:
            parent = glass
            # Blender's glazing mixes 90% transparent with 10% shaded surface.
            values["Opacity"] = entry.get("opacity", 0.10)
        materials[name] = instance(base, name, parent, result, parameters=values)
    return materials


def geometry(base, materials, result):
    expected = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    files = sorted(EXPORT.glob("SM_*.fbx"))
    difference = set(expected) ^ {path.stem for path in files}
    require(files and not difference, f"Kit.json and FBX files disagree: {sorted(difference)}")

    # Match the project's FbxImportUI path in this process only. Disable collision
    # and UV generation so a missing UCX body or lightmap cannot pass as imported.
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 0")
    options = u.FbxImportUI()
    options.set_editor_properties(dict(import_mesh=True, import_as_skeletal=False,
        import_materials=False, import_textures=False, automated_import_should_detect_type=False,
        mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH))
    options.static_mesh_import_data.set_editor_properties(dict(
        combine_meshes=True, auto_generate_collision=False, one_convex_hull_per_ucx=True,
        generate_lightmap_u_vs=False, build_nanite=False, reorder_material_to_fbx_order=True,
        normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS))
    # The subsystem isn't instantiated under -run=pythonscript. These queries
    # are stateless reads on the supplied mesh, safe on its class default.
    reader = u.get_default_object(u.StaticMeshEditorSubsystem)
    for path in files:
        mesh = import_asset(path, base + "/Meshes", u.StaticMesh, options)
        slots = [str(slot.material_slot_name) for slot in mesh.get_editor_property("static_materials")]
        assigned = {}
        for index, slot in enumerate(slots):
            require(slot in materials, (path.stem, "missing material", slot))
            material = materials[slot]
            mesh.set_material(index, material)
            require(mesh.get_material(index) == material, slot)
            assigned[slot] = material.get_name()
        require(u.EditorAssetLibrary.save_loaded_asset(mesh, False), path)
        bounds = mesh.get_bounding_box()
        settings = reader.get_lod_build_settings(mesh, 0)
        require(not settings.recompute_normals and not settings.generate_lightmap_u_vs, path)
        record = dict(
            size=[round(val, 4) for val in (bounds.max - bounds.min).to_tuple()],
            minimum=[round(val, 4) for val in bounds.min.to_tuple()],
            maximum=[round(val, 4) for val in bounds.max.to_tuple()],
            triangles=mesh.get_num_triangles(0), vertices=mesh.get_num_vertices(0),
            uv_channels=reader.get_num_uv_channels(mesh, 0),
            lightmap=mesh.get_editor_property("light_map_coordinate_index"),
            lods=mesh.get_num_lods(), sections=mesh.get_num_sections(0),
            hulls=reader.get_convex_collision_count(mesh), materials=slots, assigned=assigned)
        record["section_slots"] = [reader.get_lod_material_slot(mesh, 0, i)
                                   for i in range(record["sections"])]
        require(slots and set(record["section_slots"]) == set(range(len(slots))),
                (path.stem, "invalid or unused slot", record["section_slots"]))
        result["meshes"][path.stem] = record
        want = dict(expected[path.stem], uv_channels=2, lightmap=1)
        for key in ("triangles", "hulls", "materials", "size", "uv_channels", "lightmap"):
            target = want[key]
            value = record[key]
            ok = value == target
            if key == "size":
                ok = len(target) == 3 and all(0 < a and abs(a - b) <= 0.05
                                              for a, b in zip(value, target))
            elif key in ("triangles", "hulls"):
                ok = ok and value > 0
            if not ok:
                result["mismatches"].append(
                    dict(mesh=path.stem, field=key, expected=target, actual=value))


def readback(base, path):
    """Reopen persisted packages in a new commandlet without importer state."""
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data["packages"] == base, path)
    load = u.EditorAssetLibrary.load_asset
    mel = u.MaterialEditingLibrary
    for name, want in data["textures"].items():
        tex = load(base + "/Textures/" + name)
        require(tex.compression_settings.name == want["compression"] and tex.srgb == want["srgb"],
                name)
    for name, links in data["materials"].items():
        material = load(base + "/Materials/" + name)
        require(mel.get_num_material_expressions(material) == len({k for k, _ in links.values()}),
                name)
        if name == "M_Glass":
            require(material.get_editor_property("blend_mode") == u.BlendMode.BLEND_TRANSLUCENT
                    and material.get_editor_property("translucency_lighting_mode")
                    == u.TranslucencyLightingMode.TLM_SURFACE, name)
        for target, (key, channel) in links.items():
            prop = getattr(u.MaterialProperty, target)
            node = mel.get_material_property_input_node(material, prop)
            require(node and str(node.get_editor_property("parameter_name")) == key, (name, target))
            if name == "M_Surface":
                require(isinstance(node, u.MaterialExpressionTextureSampleParameter2D)
                        and node.get_editor_property("sampler_type").name == "SAMPLERTYPE_" + SAMPLERS[key]
                        and node.get_editor_property("texture") == load(base + "/Textures/T_Limewash_" + key),
                        (name, key))
            if channel:
                require(mel.get_material_property_input_node_output_name(material, prop) == channel,
                        (name, target))
    for name, spec in data["instances"].items():
        item = load(base + "/Materials/" + name)
        require(item.parent == load(base + "/Materials/" + spec["parent"]), name)
        for key, target in spec["parameters"].items():
            if isinstance(target, str):
                value = mel.get_material_instance_texture_parameter_value(item, key)
                ok = value == load(base + "/Textures/" + target)
            elif isinstance(target, list):
                value = mel.get_material_instance_vector_parameter_value(item, key)
                ok = all(abs(a - b) < 1e-5 for a, b in zip((value.r, value.g, value.b), target))
            else:
                value = mel.get_material_instance_scalar_parameter_value(item, key)
                ok = abs(value - target) < 1e-5
            require(ok, (name, key, target, value))
    reader = u.get_default_object(u.StaticMeshEditorSubsystem)
    for name, want in data["meshes"].items():
        mesh = load(base + "/Meshes/" + name)
        require(mesh.get_num_triangles(0) == want["triangles"]
                and reader.get_num_uv_channels(mesh, 0) == want["uv_channels"]
                and reader.get_convex_collision_count(mesh) == want["hulls"], name)
        slots = [str(slot.material_slot_name) for slot in mesh.get_editor_property("static_materials")]
        indices = [reader.get_lod_material_slot(mesh, 0, i) for i in range(mesh.get_num_sections(0))]
        require(indices == want["section_slots"] and slots == want["materials"], name)
        for index in indices:
            slot = slots[index]
            material = mesh.get_material(index)
            require(slot in data["instances"] and isinstance(material, u.MaterialInstanceConstant)
                    and material == load(base + "/Materials/" + slot), (name, slot))
    data["reloaded"] = True
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def commandlet():
    import os

    guard()
    actual = Path(u.Paths.convert_relative_path_to_full(u.Paths.get_project_file_path()))
    content = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir()))
    require(actual.resolve() == PROJECT and content.resolve() == LAB / "Content", actual)
    run = os.environ.get("SFV_LAB_RUN", "")
    require(re.fullmatch("Run_[a-f0-9]{12}", run), "Run via the Python launcher")
    version = u.SystemLibrary.get_engine_version()
    require(version.startswith("5.9.0-"), version)
    base = "/Game/SFV/" + run
    dest = content / "SFV" / run
    path = LAB / (run + ".json")
    require(dest.resolve() == dest and path.resolve() == path, dest)
    if os.environ["SFV_LAB_MODE"] == "reload":
        readback(base, path)
        return
    require(not dest.exists(), dest)
    result = dict(version=version, project=actual.name, packages=base,
                  textures={}, materials={}, instances={}, meshes={}, mismatches=[])
    surfaces_only = os.environ["SFV_LAB_SURFACES"] == "1"
    materials = build_materials(base, result, surfaces_only)
    if not surfaces_only:
        geometry(base, materials, result)
    with path.open("x", encoding="utf-8") as report:
        json.dump(result, report, indent=2)


if __name__ == "__main__":
    if "unreal" in sys.modules:
        import unreal as u
        commandlet()
    else:
        launch()

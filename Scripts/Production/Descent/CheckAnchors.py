"""Read-only UE 5.6.1 audit of L_Descent, using CHAPTER_01_PLAN.md §4.1.

Use -run=pythonscript -script=<absolute path> or -ExecutePythonScript=<path>.
SFV_ANCHOR_STAGE defaults to full. Use entry or power during construction.
"""
import json
import math
import os
from pathlib import Path
import re


MAP = "/Game/SFV/Production/Chapter01/L_Descent"
POWER = {"Ch01.Transit.Gate", "Ch01.Transit.Speaker", "Ch01.Power.Feeder"}
COUNTS = {"entry": 9, "power": 12, "full": 21}


def parse_spec(text, stage="full"):
    if stage not in COUNTS:
        raise ValueError(f"Unknown SFV_ANCHOR_STAGE {stage!r}")
    sections = re.findall(r"^###\s+4\.1\.\s+[^\n]+\n(.*?)(?=^#{1,3} |\Z)", text, re.M | re.S)
    if len(sections) != 1:
        raise ValueError("Expected one section 4.1")
    rows = [line.strip() for line in sections[0].splitlines() if "|" in line]
    if (len(rows) < 2 or re.sub(r"\s+", "", rows[0]) != "|ID|X/Y/Z,см|Yaw|"
            or not re.fullmatch(r"\|(?:\s*:?-{3,}:?\s*\|){3}", rows[1])):
        raise ValueError("Invalid section 4.1 table header")

    def number(token):
        token = token.strip().replace("−", "-").replace(",", ".")
        if re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", token) and math.isfinite(float(token)):
            return float(token)
        raise ValueError(f"Bad number {token!r} in section 4.1")

    points = {}
    seen = set()
    for row in rows[2:]:
        match = re.fullmatch(
            r"\|\s*`(Ch01\.[A-Za-z0-9]+\.[A-Za-z0-9]+)`(?:\s+\([^|()]+\))?\s*"
            r"\|([^|/]+)/([^|/]+)/([^|/]+)\|([^|]+)\|", row)
        if not match:
            raise ValueError(f"Invalid anchor row {row}")
        tag, *values = match.groups()
        if tag.casefold() in seen or tag in {"Ch01.Security.Duplicate", "Ch01.Security.Recording"}:
            raise ValueError(f"Duplicate or non-anchor ID {tag}")
        seen.add(tag.casefold())
        points[tag] = tuple(map(number, values))

    entry = {key: value for key, value in points.items() if value[0] < 1400}
    power = {key: value for key, value in points.items() if key in entry or key in POWER}
    stages = {"entry": entry, "power": power, "full": points}
    counts = {key: len(value) for key, value in stages.items()}
    if counts != COUNTS:
        raise ValueError(f"Invalid section 4.1 anchor counts {counts}, expected {COUNTS}")
    return stages[stage]


def read_spec(stage="full"):
    plan = Path(__file__).resolve().parents[3] / "docs/Production/CHAPTER_01_PLAN.md"
    return parse_spec(plan.read_text(encoding="utf-8-sig"), stage)


def check_transform(actor, label, expected, errors):
    # No automatic 15 cm waiver. A deliberate shift needs a ray test and STATE entry.
    position = actor.get_actor_location().to_tuple()
    rotation = actor.get_actor_rotation()
    angles = (rotation.pitch, rotation.yaw, rotation.roll)
    scale = actor.get_actor_scale3d().to_tuple()
    if not math.dist(position, expected[:3]) <= 0.01:
        errors.append(f"{label} XYZ {position}, expected {expected[:3]}")
    if not all(abs((a - b + 180) % 360 - 180) <= 0.01
               for a, b in zip(angles, (0, expected[3], 0))):
        errors.append(f"{label} pitch/yaw/roll {angles}, expected (0, {expected[3]}, 0)")
    if not math.dist(scale, (1, 1, 1)) <= 0.0001:
        errors.append(f"{label} scale {scale}, expected (1, 1, 1)")


def check_world(u, world, spec):
    if not world or world.get_path_name() != MAP + ".L_Descent":
        raise ValueError(f"Could not load {MAP}")
    errors = []
    settings = world.get_world_settings()
    partition = settings.get_editor_property("world_partition") is not None
    composition = settings.get_editor_property("enable_world_composition")
    # UWorld.StreamingLevels is private. ULevelStreaming is Within=World,
    # including descriptors for sublevels whose actors are currently unloaded.
    streaming = [s.get_name() for s in u.ObjectIterator(u.LevelStreaming) if s.get_outer() == world]
    if partition or composition or streaming:
        errors.append(f"World partition={partition}, composition={composition}, streaming={streaming}")
    mode = settings.get_editor_property("default_game_mode")
    mode_name = mode.get_name() if mode else None
    chapter = None
    if mode_name != "BP_DescentMode_C":
        errors.append(f"Expected BP_DescentMode_C, got {mode_name}")
    else:
        chapter = str(u.get_default_object(mode).get_editor_property("chapter_id"))
        if chapter != "Ch01":
            errors.append(f"Expected ChapterId Ch01, got {chapter}")

    points = starts = 0
    seen = set()
    for actor in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
        tags = [str(t) for t in actor.get_editor_property("tags")]
        if isinstance(actor, u.TargetPoint):
            points += 1
            if actor.get_class() != u.TargetPoint.static_class():
                errors.append(f"{actor.get_name()} must be a plain TargetPoint")
            if len(tags) != 1 or tags[0] not in spec:
                errors.append(f"{actor.get_name()} unexpected TargetPoint Tags {tags}")
                continue
            tag = tags[0]
            if tag in seen:
                errors.append(f"Duplicate TargetPoint {tag} on {actor.get_name()}")
            seen.add(tag)
            check_transform(actor, tag, spec[tag], errors)
        elif any(t.casefold().startswith("ch01.") for t in tags):
            errors.append(f"{actor.get_name()} non-TargetPoint with chapter Tags {tags}")
        if isinstance(actor, u.PlayerStart):
            starts += 1
            if str(actor.get_editor_property("player_start_tag")) != "Lift":
                errors.append(f"{actor.get_name()} expected PlayerStartTag Lift")
            check_transform(actor, "PlayerStart", (0, 0, 94, 0), errors)
    if starts != 1:
        errors.append(f"Expected one PlayerStart, got {starts}")
    if points != len(spec):
        errors.append(f"Expected {len(spec)} TargetPoints, got {points}")
    errors.extend(f"Missing {tag}" for tag in sorted(spec.keys() - seen))
    return dict(points=points, starts=starts, mode=mode_name, chapter=chapter,
                partition=partition, composition=composition, streaming=streaming, errors=errors)


def main():
    import unreal as u

    stage = os.environ.get("SFV_ANCHOR_STAGE", "full")
    report = dict(map=MAP, stage=stage, expected=COUNTS.get(stage))
    try:
        version = u.SystemLibrary.get_engine_version()
        report["engine"] = version
        if version.split("-")[0] != "5.6.1":
            raise ValueError(f"Expected UE 5.6.1, got {version}")
        spec = read_spec(stage)
        report.update(check_world(u, u.EditorLoadingAndSavingUtils.load_map(MAP), spec))
    except Exception as exc:
        report["errors"] = [f"{type(exc).__name__}: {exc}"]
    report["ok"] = not report["errors"]
    output = Path(__file__).resolve().parents[3] / "Saved/Descent56/Anchors.json"
    output.parent.mkdir(exist_ok=True, parents=True)
    data = json.dumps(report, separators=(",", ":"))
    output.write_text(data + "\n", encoding="utf-8")
    print("SFV_ANCHORS", "PASS" if report["ok"] else "FAIL", data)
    if not report["ok"]:
        raise RuntimeError(f"Anchor check failed. See {output}")


if __name__ == "__main__":
    main()

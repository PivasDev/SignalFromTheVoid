"""Run py -3.13 -B Scripts/Production/Descent/TestAnchors.py outside UE."""
from pathlib import Path
from types import SimpleNamespace
import unittest

import CheckAnchors as check


class SpecTests(unittest.TestCase):
    def test_published_spec(self):
        full, entry, power = map(check.read_spec, ("full", "entry", "power"))
        self.assertEqual((len(full), len(entry), len(power)), (21, 9, 12))
        self.assertEqual(power.keys() - entry.keys(), check.POWER)
        self.assertEqual(entry["Ch01.Lift.Intercom"], (766.51, -112, 127, 180))
        self.assertEqual(full["Ch01.Staff.Listen"], (1800, 40, 0, -90))
        self.assertNotIn("Ch01.Staff.Listen", power)
        with self.assertRaises(ValueError):
            check.read_spec("preview")

    def test_malformed_table_even_outside_stage(self):
        plan = Path(__file__).resolve().parents[3] / "docs/Production/CHAPTER_01_PLAN.md"
        text = plan.read_text(encoding="utf-8")
        row = next(line for line in text.splitlines() if line.startswith("| `Ch01.Staff.Listen`"))
        for bad in ("", row + "\n" + row, row.replace("Listen", "Post"), row.rstrip("|"),
                    row.replace("1800", "nan"), row.replace("40 /", "40.1,2 /"),
                    row.replace("−90", "90 deg"), row.replace("Staff.Listen", "Security.Duplicate")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check.parse_spec(text.replace(row, bad), "entry")


class Actor:
    def __init__(self, tags, xyz_yaw):
        self.tags = tags
        self.position = xyz_yaw[:3]
        self.angles = SimpleNamespace(pitch=0, yaw=xyz_yaw[3], roll=0)
        self.scale = (1, 1, 1)

    def get_editor_property(self, key):
        return getattr(self, key)

    def get_name(self):
        return type(self).__name__

    def get_class(self):
        return type(self)

    def get_actor_location(self):
        return SimpleNamespace(to_tuple=lambda: self.position)

    def get_actor_rotation(self):
        return self.angles

    def get_actor_scale3d(self):
        return SimpleNamespace(to_tuple=lambda: self.scale)


class Point(Actor):
    @staticmethod
    def static_class():
        return Point


class Start(Actor):
    player_start_tag = "Lift"


class WorldTests(unittest.TestCase):
    def setUp(self):
        self.spec = check.read_spec()
        self.start = Start([], (0, 0, 94, 0))
        self.actors = [Point([key], pose) for key, pose in self.spec.items()] + [self.start]
        self.mode = SimpleNamespace(get_name=lambda: "BP_DescentMode_C", chapter_id="Ch01")
        self.settings = dict(world_partition=None, enable_world_composition=False, default_game_mode=self.mode)
        self.world = SimpleNamespace(get_path_name=lambda: check.MAP + ".L_Descent",
                                     get_world_settings=lambda: SimpleNamespace(get_editor_property=self.settings.__getitem__))
        self.streams = []
        self.u = SimpleNamespace(TargetPoint=Point, PlayerStart=Start, EditorActorSubsystem=object,
                                 LevelStreaming=object, ObjectIterator=lambda cls: self.streams,
                                 get_default_object=lambda mode: SimpleNamespace(get_editor_property=lambda key: getattr(mode, key)),
                                 get_editor_subsystem=lambda cls: SimpleNamespace(get_all_level_actors=lambda: self.actors))

    def errors(self):
        return "\n".join(check.check_world(self.u, self.world, self.spec)["errors"])

    def test_valid(self):
        self.actors[0].angles.yaw = -180
        self.actors.append(Actor(["Other"], (0, 0, 0, 0)))
        self.assertEqual(self.errors(), "")

    def test_tags(self):
        self.actors[0].tags.append("Extra")
        self.actors[1].tags = []
        self.actors[2].tags = ["Ch01.Unknown.Action"]
        self.actors[3].tags = self.actors[4].tags
        self.actors.append(Actor(["Other", "ch01.Power.Feeder"], (0, 0, 0, 0)))
        errors = self.errors()
        for reason in ("Extra", "Tags []", "Unknown", "Duplicate", "Missing Ch01.Lift.Doors", "non-TargetPoint"):
            self.assertIn(reason, errors)

    def test_pose(self):
        point = self.actors[0]
        point.position = (157, 108, 132)
        point.scale = (1, 1, float("nan"))
        for axis in ("pitch", "yaw", "roll"):
            with self.subTest(axis=axis):
                old = getattr(point.angles, axis)
                setattr(point.angles, axis, 5)
                errors = self.errors()
                for reason in ("XYZ", "scale", "pitch/yaw/roll"):
                    self.assertIn(reason, errors)
                setattr(point.angles, axis, old)

    def test_start(self):
        self.start.player_start_tag = "Other"
        self.start.position = (0, 0, 88)
        self.actors.append(self.start)
        for reason in ("PlayerStartTag Lift", "PlayerStart XYZ", "one PlayerStart"):
            self.assertIn(reason, self.errors())

    def test_world(self):
        self.mode.chapter_id = "Lab"
        self.assertIn("ChapterId", self.errors())
        self.settings["default_game_mode"] = None
        self.assertIn("BP_DescentMode", self.errors())
        self.settings["default_game_mode"] = self.mode
        self.mode.chapter_id = "Ch01"
        self.settings["world_partition"] = object()
        self.assertIn("partition=True", self.errors())
        self.settings["world_partition"] = None
        self.settings["enable_world_composition"] = True
        self.assertIn("composition=True", self.errors())
        self.settings["enable_world_composition"] = False
        self.streams.append(SimpleNamespace(get_name=lambda: "Sublevel", get_outer=lambda: self.world))
        self.assertIn("Sublevel", self.errors())


if __name__ == "__main__":
    unittest.main()

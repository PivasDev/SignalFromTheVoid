"""Verify Chapter 01 launch and evidence requirements without starting Unreal."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

run = runpy.run_path(str(Path(__file__).with_name("ChapterRoute.py")))["run"]
log = runpy.run_path(str(Path(__file__).with_name("TestVerifyAutomation.py")))["LOG"]
log = log.replace("SFV.Production.Lab", "SFV.Chapter01.Route")
marker = "SFV_CH01_COMPLETE world=PIE last=B07"
pie = log.replace("LogAutomationController: Display: Test Completed.",
                  f"UEDPIE_0_Entry\n{marker}\nLogAutomationController: Display: Test Completed.")


class ChapterRouteTests(unittest.TestCase):
    def test_isolate_playable_layout(self):
        with patch("subprocess.call", return_value=0) as call:
            self.assertEqual(run("ch01", Path("UnrealEditor.exe")), 0)
            self.assertIn('ChapterRoute\\B07"', call.call_args.args[0])

    def test_require_world_and_one_walk_inside_test(self):
        check = run.__globals__["verify_route"]
        check(pie, 0, "current", True)
        for invalid in [log, log + "\n" + marker, pie.replace("PIE last", "Game last"), pie.replace("B07", "B03"),
                        pie.replace(marker, marker + "\n" + marker), pie.replace("UEDPIE_0_Entry", "Entry")]:
            with self.assertRaises(SystemExit):
                check(invalid, 0, "current", True)

    def test_launch_flags_and_dx_captures(self):
        def fake_engine(command, cwd, path, *_):
            self.assertIn("-SFVChapterQA", command)
            self.assertIn(f'-UserDir="{path.parent}"', command)
            self.assertIn("Automation RunTests SFV.Chapter01.Route;SoftQuit", command)
            if "-game" in command:
                self.assertIn("-dx11 -windowed -ResX=1280 -ResY=720", command)
                self.assertIn("-SFVScreenshots", command)
                self.assertIn("t.MaxFPS 0,", command)
                for name in captures:
                    (path.parent / name).write_bytes(b"fixture")
                text = pie.replace("UEDPIE_0_Entry", "Entry").replace("world=PIE", "world=Game")
            else:
                self.assertIn("-nullrhi", command)
                self.assertIn("GlobalDefaultGameMode=/Script/SignalFromTheVoid.SFVChapterMode", command)
                self.assertIn("t.MaxFPS 60,", command)
                text = pie
            path.write_text(text.replace("current", path.parent.name), encoding="utf-8")
            return 0

        with TemporaryDirectory() as folder, patch.dict(run.__globals__, ROOT=Path(folder), wait_for_tests=fake_engine):
            editor = Path(folder) / "UnrealEditor.exe"
            captures = ["ChapterLift.png", "ChapterReception.png", "ChapterDock.png"]
            self.assertEqual(run("ch01pie", editor), 0)
            self.assertEqual(run("ch01dx", editor), 0)
            captures.pop()
            with self.assertRaisesRegex(SystemExit, "ChapterDock"):
                run("ch01dx", editor)


if __name__ == "__main__":
    unittest.main()

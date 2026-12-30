"""Verify Chapter 01 launch and evidence requirements without starting Unreal."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

run = runpy.run_path(str(Path(__file__).with_name("ChapterRoute.py")))["run"]
log = runpy.run_path(str(Path(__file__).with_name("TestVerifyAutomation.py")))["LOG"]
log = log.replace("SFV.Production.Lab", "SFV.Chapter01.Route")
marker = """SFV_CH01_LIFT stop=1 blocked=1 resumed=1 travel=63
SFV_CH01_ITEMS pass=471 chip=1 device=17 receipt=471
SFV_CH01_RETURN same_tray=1 duplicate=1
SFV_CH01_END via=Ch01.Staff.Operator
SFV_CH01_LINE dead=1 wrong=1 cancelled=1 restored=1 diverted=1
SFV_CH01_END via=Ch01.Comms.Socket
SFV_CH01_COMPLETE world=PIE last=B11 pawn=SFVExplorer_0 restart=B01"""
pie = log.replace("LogAutomationController: Display: Test Completed.",
                  f"UEDPIE_0_Entry\n{marker}\nLogAutomationController: Display: Test Completed.")


class ChapterRouteTests(unittest.TestCase):
    def test_isolate_playable_layout(self):
        with patch("subprocess.call", return_value=0) as call:
            self.assertEqual(run("ch01", Path("UnrealEditor.exe")), 0)
            self.assertIn('ChapterRoute\\B11-Items"', call.call_args.args[0])

    def test_require_world_and_one_walk_inside_test(self):
        check = run.__globals__["verify_route"]
        check(pie, 0, "current", True)
        for invalid in [log, log + "\n" + marker, pie.replace("PIE last", "Game last"), pie.replace("B11", "B03"),
                        pie.replace("Ch01.Comms.Socket", "Ch01.Staff.Operator"), pie.replace("duplicate=1", "duplicate=0"),
                        pie.replace("restart=B01", ""), pie.replace("SFVExplorer", "Spectator"),
                        pie.replace("resumed=1", "resumed=0"), pie.replace("receipt=471", "receipt=999"),
                        pie.replace("cancelled=1", "cancelled=0"),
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
            captures = [f"Chapter{name}.png" for name in run.__globals__["CAPTURES"]]
            self.assertEqual(run("ch01pie", editor), 0)
            self.assertEqual(run("ch01dx", editor), 0)
            captures.remove("ChapterEnd.png")
            with self.assertRaisesRegex(SystemExit, "ChapterEnd"):
                run("ch01dx", editor)


if __name__ == "__main__":
    unittest.main()

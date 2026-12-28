"""Regression checks for the UE 5.6 automation log contract. No engine launch required."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

automation = runpy.run_path(str(Path(__file__).with_name("VerifyAutomation.py")))
verify = automation["verify"]

COMMAND = "LogInit: Command Line: -SFVRunId=current"
FOUND = "LogAutomationCommandLine: Display: Found 1 automation tests based on 'SFV.Production.Lab'"
START = "LogAutomationController: Display: Test Started. Name={Lab} Path={SFV.Production.Lab}"
RESULT = "LogAutomationController: Display: Test Completed. Result={Success} Name={Lab} Path={SFV.Production.Lab}"
STATUS = "LogAutomationCommandLine: Display: **** TEST COMPLETE. EXIT CODE: 0 ****"
QUEUE = "LogAutomationCommandLine: Display: ...Automation Test Queue Empty 1 tests performed."
CLOSE = "Log file closed, 12/27/26 00:45:00"
LOG = "\n".join([COMMAND, FOUND, START, RESULT, STATUS, QUEUE, CLOSE])
EXPECTED = {"SFV.Production.Lab"}


class AutomationLogTests(unittest.TestCase):
    def test_isolate_lab_simulation_rate_from_profiles_and_pie(self):
        class CapturedLaunch(Exception):
            pass

        def capture(command, *_):
            raise CapturedLaunch(command)

        run = automation["run"]
        with TemporaryDirectory() as folder:
            root = Path(folder)
            game = root / "stand-in.exe"
            game.touch()
            previous = root / "Saved/CoreQA/previous"
            quick = previous / automation["QUICK"]
            quick.parent.mkdir(parents=True)
            quick.write_bytes(b"Lab A")
            (previous / "Verified.txt").write_text(" + ".join(sorted(automation["CORE_TESTS"])), encoding="ascii")
            with patch.dict(run.__globals__, ROOT=root, GAME=game, wait_for_tests=capture):
                for mode, prefix in (("coretest", "t.MaxFPS 120,"), ("corepie", ""),
                                     ("coreqa", "t.MaxFPS 30,"), ("corecontinue", "t.MaxFPS 30,"),
                                     ("corebench", "t.MaxFPS 0,"), ("profiles", "t.MaxFPS 0,"), ("qa", "")):
                    with self.subTest(mode=mode):
                        with self.assertRaises(CapturedLaunch) as launch:
                            run(mode, root / "UnrealEditor.exe")
                        command = str(launch.exception)
                        self.assertEqual(command.count("t.MaxFPS"), int(bool(prefix)))
                        self.assertIn(f'-ExecCmds="{prefix}Automation RunTests SFV.', command)
                        self.assertIn(';SoftQuit"', command)
                        if mode == "coretest":
                            self.assertIn("-nullrhi", command)
                            self.assertIn("-game", command)
                            self.assertIn("Automation RunTests SFV.Production.;SoftQuit", command)

    def test_complete_run(self):
        verify(LOG, EXPECTED, run_id="current")

    def test_bad_runs(self):
        cases = {
            "stale log": LOG.replace("current", "current-old"),
            "unidentified log": LOG.replace(COMMAND, ""),
            "no tests": COMMAND + "\n" + QUEUE.replace("1 tests", "0 tests"),
            "discovery mismatch": LOG.replace("Found 1", "Found 2"),
            "missing test": LOG.replace(RESULT, ""),
            "result before start": LOG.replace(START + "\n" + RESULT, RESULT + "\n" + START),
            "failed test": LOG.replace("Success", "Fail"),
            "wrong test": LOG.replace("Lab", "Saves"),
            "duplicate start": LOG.replace(START, START + "\n" + START),
            "duplicate result": LOG.replace(RESULT, RESULT + "\n" + RESULT),
            "extra failure": LOG.replace(RESULT, RESULT + "\n" + RESULT.replace("Success", "Fail")),
            "early exit": LOG.split(STATUS)[0],
            "truncated shutdown": LOG.replace(CLOSE, ""),
            "fatal error": LOG.replace(CLOSE, "Fatal error: assertion\n" + CLOSE),
            "handled ensure": LOG.replace(CLOSE, "=== Handled ensure: ===\n" + CLOSE),
            "missing status": LOG.replace(STATUS, ""),
            "failed status": LOG.replace("EXIT CODE: 0", "EXIT CODE: -1"),
            "missing queue": LOG.replace(QUEUE, ""),
            "duplicate queue": LOG + "\n" + QUEUE,
            "early queue": LOG.replace(QUEUE, "").replace(STATUS, QUEUE + "\n" + STATUS),
            "queue count": LOG.replace("Empty 1", "Empty 2"),
            "debug view": LOG + "\nSet new viewmode: Wireframe",
        }
        for reason, text in cases.items():
            with self.subTest(reason=reason), self.assertRaises(SystemExit):
                verify(text, EXPECTED, run_id="current")

    def test_process_failure(self):
        with self.assertRaises(SystemExit):
            verify(LOG, EXPECTED, code=1, run_id="current")

    def test_empty_expectation(self):
        with self.assertRaises(SystemExit):
            verify("", set(), run_id="current")

    def test_contract_coverage_and_checkpoint_compatibility(self):
        baseline = {"SFV.Production." + name for name in ("Equipment", "Lab", "Passage", "Saves")}
        contracts = {"SFV.Production.ArrivalContract", "SFV.Production.DecoderContract"}
        self.assertEqual(automation["GATE_TESTS"], baseline)
        self.assertEqual(automation["CONTRACT_TESTS"], contracts)
        self.assertTrue(baseline | contracts <= automation["CORE_TESTS"])
        copy = automation["copy_checkpoint"]
        with TemporaryDirectory() as folder, patch.dict(copy.__globals__, ROOT=Path(folder)):
            previous = Path(folder) / "Saved/CoreQA/previous"
            quick = automation["QUICK"]
            (previous / quick).parent.mkdir(parents=True)
            (previous / quick).write_bytes(b"Lab A")
            for name in ("LEGACY_TESTS", "EQUIPMENT_TESTS", "GATE_TESTS", "CORE_TESTS"):
                with self.subTest(version=name):
                    target = Path(folder) / name
                    marker = " + ".join(sorted(automation[name]))
                    (previous / "Verified.txt").write_text(marker, encoding="ascii")
                    copy(target)
                    self.assertEqual((target / quick).read_bytes(), b"Lab A")
            for tests in [baseline | {one} for one in contracts] + [contracts, baseline | {"Unknown"}]:
                with self.subTest(incomplete=tests), self.assertRaises(SystemExit):
                    (previous / "Verified.txt").write_text(" + ".join(sorted(tests)), encoding="ascii")
                    copy(Path(folder) / "invalid")
            self.assertFalse((Path(folder) / "invalid" / quick).exists())


if __name__ == "__main__":
    unittest.main()

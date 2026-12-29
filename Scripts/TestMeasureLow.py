"""G04 negative log/telemetry checks. Does not launch Unreal or query the GPU."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock, patch

low = runpy.run_path(str(Path(__file__).with_name("MeasureLow.py")))
ROW = ("LogTemp: Display: SFV_LOW_ROUTE run={} profile=0 resolution=85 shadows=0 frames=5400 seconds=180.00 "
       "fps=30.00 avg_ms=33.33 p95_ms=33.33 p99_ms=40.00 max_ms=120.00 over50=5 over100=2 viewport=1920x1080 "
       "gt_ms=3.12 rt_ms=5.20 gpu_ms=11.11 draws=75.13 valid_gt=5400 valid_rt=5399 valid_gpu=5400 valid_draws=5400 "
       "working_set_mib=457.8 streaming_mib=12.3 nonstreaming_mib=146.3 texture_pool_mib=600.0 "
       "gt_p95_ms=5.13 rt_p95_ms=7.21 gpu_p95_ms=15.23 peak_working_set_mib=512.0 commit_mib=634.1 "
       "peak_commit_mib=700.1 available_ram_mib=4852.4 warmup_s=12 laps=15 lap_s=12 turnarounds=15 "
       "returns=15 cap=30 actual_warmup_s=12.017 vram_samples=176 vram_peak_mib=740.2 "
       "vram_min_budget_mib=3000.0 vram_peak_pct=24.67")
WORK = low["ROOT"] / "Saved/CoreLow/current"
COMMAND = low["command_for"](WORK, 1080).split('" ', 1)[1]
LOG = "\n".join([
    "LogInit: Command Line: " + COMMAND,
    "LogInit: Engine Version: 5.6.1-44394996+++UE5+Release-5.6",
    "LogInit: Build Configuration: Development",
    "LogLoad: Took 0.028608 seconds to LoadMap(/Engine/Maps/Entry)",
    "[0]LogRHI:             Name: NVIDIA GeForce GTX 1650",
    '[0]LogCsvProfiler: Display: Metadata set : rhiname="D3D11"',
    '[0]LogCsvProfiler: Display: Metadata set : rhifeaturelevel="SM5"',
    '[0]t.MaxFPS = "30"',
    '[0]r.VSync = "0"',
    "LogAutomationCommandLine: Display: Found 1 automation tests based on 'SFV.Benchmark.Lab'",
    "LogAutomationController: Display: Test Started. Name={Lab} Path={SFV.Benchmark.Lab}",
    *[ROW.format(i) for i in range(1, 4)],
    "LogAutomationController: Display: Test Completed. Result={Success} Name={Lab} Path={SFV.Benchmark.Lab}",
    "LogAutomationCommandLine: Display: **** TEST COMPLETE. EXIT CODE: 0 ****",
    "LogAutomationCommandLine: Display: ...Automation Test Queue Empty 1 tests performed.",
    "Log file closed, 12/27/26 00:45:00",
])


def parse(text, resolution=1080):
    with redirect_stdout(StringIO()):
        return low["parse_log"](text, 0, "current", resolution)


class MeasureLowTests(unittest.TestCase):
    def test_budget_is_separate(self):
        baseline = parse(LOG)
        self.assertNotIn("p95_target_met", baseline)  # Rounded log text cannot decide the budget.
        self.assertEqual(baseline["over_100_ms"], 6)
        self.assertTrue(baseline["vram_under_85_pct"])
        self.assertNotIn("p99_within_1_25x", baseline)
        self.assertEqual(baseline["entry_load_seconds"], .028608)
        pressure = LOG.replace("vram_peak_mib=740.2", "vram_peak_mib=2700.0").replace("vram_peak_pct=24.67",
                                                                                        "vram_peak_pct=90.00")
        self.assertFalse(parse(pressure)["vram_under_85_pct"])
        slow = parse(LOG.replace("p95_ms=33.33", "p95_ms=33.34", 1))
        self.assertEqual(slow["runs"][0]["p95_ms"], 33.34)
        self.assertEqual(len(slow["runs"]), 3)
        extended = parse(LOG.replace("texture_pool_mib=600.0", "texture_pool_mib=600.0 extra=42"))
        self.assertEqual(extended["runs"][0]["extra"], "42")

    def test_720(self):
        command = low["command_for"](WORK, 720).split('" ', 1)[1]
        self.assertNotIn("-RenderOffscreen", command)
        fallback = LOG.replace(COMMAND, command).replace("1920x1080", "1280x720")
        self.assertEqual(parse(fallback, 720)["runs"][0]["viewport"], "1280x720")
        with self.assertRaises(ValueError):
            parse(fallback)

    def test_command_identity(self):
        simple = COMMAND.replace(f'"{WORK}"', str(WORK)).replace(f'"{WORK / "Run.log"}"', str(WORK / "Run.log"))
        self.assertEqual(len(parse(LOG.replace(COMMAND, simple))["runs"]), 3)
        for bad in (COMMAND.replace("-nosound ", ""), COMMAND.replace("-UserDir=", "-Unused="),
                    COMMAND.replace("-abslog=", "-Unused="), COMMAND + " -ResX=1280",
                    COMMAND + " -SFVRunId=stale", COMMAND + " -benchmark -fps=30"):
            with self.subTest(command=bad), self.assertRaises((ValueError, SystemExit)):
                parse(LOG.replace(COMMAND, bad))

    def test_invalid_evidence(self):
        for old, new in [
            ('r.VSync = "0"', 'r.VSync = "1"'),
            ("current", "old"), ("Log file closed,", ""), ("Success", "Fail"),
            ("-windowed", "-windowed -RenderOffscreen"), ("-SFVLowRoute", ""), ('MaxFPS = "30"', 'MaxFPS = "0"'),
            ("D3D11", "D3D12"), ("SM5", "SM6"), ("GTX 1650", "RTX 5070\nDescription : NVIDIA GeForce GTX 1650"),
            (ROW.format(2), ""), ("run=3", "run=2"), ("profile=0", "profile=1"), ("resolution=85", "resolution=90"),
            ("shadows=0", "shadows=1"), ("1920x1080", "1280x720"), ("seconds=180.00", "seconds=179.99"),
            ("frames=5400", "frames=0"), ("fps=30.00", "fps=14.00"), ("p95_ms=33.33", "p95_ms=nan"),
            ("p99_ms=40.00", "p99_ms=25"), ("over100=2", "over100=6"), ("valid_rt=5399", "valid_rt=5401"),
            ("gt_ms=3.12", "gt_ms=0"), ("gpu_ms=11.11", "gpu_ms=n/a"), ("valid_gpu=5400", "valid_gpu=0"),
            ("draws=75.13", "draws=75.13 draws=100"), ("working_set_mib=457.8", "working_set_mib=0"),
            ("actual_warmup_s=12.017", "actual_warmup_s=11.999"), ("returns=15", "returns=14"),
            ("vram_samples=176", "vram_samples=16"), ("vram_samples=176", "vram_samples=182"),
            ("vram_peak_pct=24.67", "vram_peak_pct=90.0"), ("vram_min_budget_mib=3000.0", "vram_min_budget_mib=0"),
            ("commit_mib=634.1", "commit_mib=900"), ("peak_working_set_mib=512.0", "peak_working_set_mib=5100"),
            ("0.028608 seconds", "0 seconds"), ("0.028608 seconds", "0.028608 ms"),
            ("valid_gpu=5400", "valid_gpu=1"), ("over100=2", "over100=0"), ("p99_ms=40.00", "p99_ms=110.00"),
            ("over50=5", "over50=271"), ("max_ms=120.00", "max_ms=99.99"),
        ]:
            with self.subTest(field=old), self.assertRaises((ValueError, SystemExit)):
                parse(LOG.replace(old, new, 1))
        with self.assertRaises(ValueError):
            parse(LOG + "\n" + ROW.format(4))

    def test_strict_counts_allow_rounding_on_threshold(self):
        rounded = LOG.replace("max_ms=120.00", "max_ms=100.00")
        self.assertEqual(parse(rounded)["over_100_ms"], 6)
        self.assertEqual(parse(rounded.replace("over100=2", "over100=0"))["over_100_ms"], 0)
        self.assertEqual(parse(LOG.replace("over50=5", "over50=54"))["runs"][0]["over50"], 54)
        with self.assertRaises(ValueError):
            parse(LOG.replace("over50=5", "over50=55"))

    def test_each_field_required(self):
        for token in ROW.format(1).split()[3:]:
            with self.subTest(field=token), self.assertRaises(ValueError):
                parse(LOG.replace(" " + token, "", 1))

    def test_gpu_limit_and_missing_counter(self):
        header = ("timestamp, index, name, pstate, power.draw [W], power.limit [W], enforced.power.limit [W], "
                  "power.default_limit [W], clocks.current.graphics [MHz], utilization.gpu [%], memory.used [MiB], "
                  "temperature.gpu\n")
        sample = "now, 0, NVIDIA GeForce GTX 1650, P8, 7.46, [N/A], 5.00, 50.00, 300, 100, 1956, 59\n"
        path = Mock()
        path.open.return_value = StringIO(header + sample * 2 + sample.replace("GTX 1650", "RTX 5070"))
        result = low["gpu_summary"](path)
        self.assertTrue(result["power_uncertain"])
        self.assertEqual(result["samples"], 2)
        self.assertIsNone(result["power.limit [W]"]["min"])
        self.assertEqual(result["enforced.power.limit [W]"]["max"], 5)
        path.open.return_value = StringIO(header + sample + sample.replace("1956", "[N/A]"))
        with self.assertRaises(ValueError):
            low["gpu_summary"](path)
        loaded = sample.replace("5.00, 50.00", "50.00, 50.00")
        idle = loaded.replace("300, 100", "1200, 3")
        path.open.return_value = StringIO(header + idle + loaded * 170)
        suspect = low["gpu_summary"](path)
        self.assertTrue(suspect["power_uncertain"])
        self.assertEqual(suspect["low_clock_loaded_samples"], 170)
        path.open.return_value = StringIO(header + idle + loaded.replace("300, 100", "300, 0"))
        self.assertFalse(low["gpu_summary"](path)["power_uncertain"])

    def test_frame_trace(self):
        data = ("frame,frame_ms,delta_ms,idle_ms,overshoot_ms,gt_ms,rt_ms,gpu_ms,draws,focused\n"
                "1,20,20,3,0.2,2,4,0,71,1\n2,30,31,9,0,2,4,8,72,1\n"
                "3,40,39,12,7,2,4,9,73,0\n4,110,110,0,0,2,4,40,74,1\n")
        route = dict(frames=4, seconds=.20, avg_ms=50, p95_ms=110, p99_ms=110, max_ms=110,
                     over50=1, over100=1, gt_ms=2, rt_ms=4, gpu_ms=19, draws=72.5,
                     gt_p95_ms=2, rt_p95_ms=4, gpu_p95_ms=40,
                     valid_gt=4, valid_rt=4, valid_gpu=3, valid_draws=4)
        validate = low["check_frames"]
        details = validate(data, route)
        self.assertEqual(details["focused_frames"], 3)
        self.assertEqual(details["worst_frame"], 4)
        self.assertEqual(details["overshoot_p95_ms"], 7)
        self.assertEqual(details["idle_p95_ms"], 12)
        for old, new in [("frame,", "idx,"), ("2,30,", "3,30,"), ("110,110", "109,110"),
                         ("12,7", "12,13"), ("4,9,73", "4,nan,73"), ("2,4,8", "2,4,0"),
                         ("73,0", "73,2"), ("40,74", "40,75"), ("3,40,", "3,40,0,")]:
            with self.subTest(field=old), self.assertRaises(ValueError):
                validate(data.replace(old, new, 1), route)
        for key in ("frames", "seconds", "p95_ms", "over50", "valid_gpu", "rt_ms", "gt_p95_ms"):
            with self.subTest(counter=key), self.assertRaises(ValueError):
                validate(data, {**route, key: route[key] + 1})

    def test_unrounded_budget(self):
        precise = "frame,frame_ms,delta_ms,idle_ms,overshoot_ms,gt_ms,rt_ms,gpu_ms,draws,focused\n"
        precise += "".join(f"{i+1},33.3344,33.3344,22,0.001,2,4,8,72,1\n" for i in range(5400))
        route = dict(frames=5400, seconds=180.01, avg_ms=33.33, p95_ms=33.33, p99_ms=33.33, max_ms=33.33,
                     over50=0, over100=0, gt_ms=2, rt_ms=4, gpu_ms=8, draws=72,
                     gt_p95_ms=2, rt_p95_ms=4, gpu_p95_ms=8,
                     valid_gt=5400, valid_rt=5400, valid_gpu=5400, valid_draws=5400)
        route["trace"] = low["check_frames"](precise, route)
        self.assertEqual(route["trace"]["p95_ms"], 33.3344)
        series = [{"trace": {"p95_ms": 33.33, "p99_ms": 41.66}} for _ in range(3)]
        targets = low["timing_targets"]
        self.assertTrue(targets(series)["p95_target_met"])
        self.assertTrue(targets(series)["p99_within_1_25x"])
        series[2] = route
        self.assertFalse(targets(series)["p95_target_met"])
        series[1]["trace"]["p99_ms"] = 41.67
        self.assertFalse(targets(series)["p99_within_1_25x"])

    def test_timeout_targets_only_live_bootstrapper(self):
        run = low["run_window"]
        for return_code in (None, 0):
            with self.subTest(return_code=return_code), patch.dict(run.__globals__, sample_gpu=Mock(), TIMEOUT=0), \
                    patch("subprocess.Popen") as launch, patch("subprocess.run") as cleanup:
                launch.return_value.pid = 123
                launch.return_value.poll.return_value = return_code
                with self.assertRaises(TimeoutError):
                    run("fake", Path("GPU.csv"), {})
                launch.assert_called_once_with("fake", cwd=low["GAME"].parent)
                if return_code is None:
                    cleanup.assert_called_once_with(["taskkill", "/PID", "123", "/T", "/F"], timeout=15, check=True)
                else:
                    cleanup.assert_not_called()

    def test_focus_is_independent_of_budget(self):
        runs = [dict(frames=5400, trace=dict(focused_frames=5400, p95_ms=35, p99_ms=39)) for _ in range(3)]
        coverage = low["focus_coverage"]
        self.assertEqual(coverage(runs), dict(focused_runs=[1, 2, 3], all_frames_focused=True))
        self.assertFalse(low["timing_targets"](runs)["p95_target_met"])
        runs[0]["trace"]["focused_frames"] = 0
        runs[2]["trace"]["focused_frames"] = 5399
        self.assertEqual(coverage(runs), dict(focused_runs=[2], all_frames_focused=False))
        for value in (5401, -1):
            runs[0]["trace"]["focused_frames"] = value
            with self.assertRaises(ValueError):
                coverage(runs)
        with self.assertRaises(ValueError):
            coverage(runs[1:])

    def test_failed_automation_does_not_wait_for_full_route_timeout(self):
        run = low["run_window"]
        for marker in (b"LogAutomationCommandLine: Display: **** TEST COMPLETE. EXIT CODE: -1 ****",
                       b"LogWindows: Error: Fatal error: test", b"Fatal error:"):
            with self.subTest(marker=marker), patch.dict(run.__globals__, sample_gpu=Mock()), \
                    patch("subprocess.Popen") as launch, patch("subprocess.run") as cleanup, \
                    patch("time.monotonic", side_effect=[0, 1, 1, 3, 12]):
                process = launch.return_value
                process.pid = 654
                process.poll.return_value = None
                process.wait.side_effect = [low["subprocess"].TimeoutExpired("test", 3), 1]
                gpu = Mock()
                log = gpu.with_name.return_value
                log.open.return_value = BytesIO(b"X" * 80000 + b"\r\n[2026.12.29-11.11.22:195][ 12]" + marker + b"\r\n")
                with self.assertRaisesRegex(TimeoutError, "failed"):
                    run("fake", gpu, {})
                cleanup.assert_called_once_with(["taskkill", "/PID", "654", "/T", "/F"], timeout=15, check=True)

    def test_log_lock_and_success_leave_normal_deadline(self):
        run = low["run_window"]
        with patch.dict(run.__globals__, sample_gpu=Mock()), patch("subprocess.Popen") as launch, \
                patch("subprocess.run") as cleanup, patch("time.monotonic", side_effect=[0, 1, 1, 10, 10, 25, 25]):
            process = launch.return_value
            process.poll.return_value = 0
            process.wait.side_effect = [low["subprocess"].TimeoutExpired("test", 3)] * 2 + [0]
            gpu = Mock()
            gpu.with_name.return_value.open.side_effect = [PermissionError(), BytesIO(
                b"LogTemp: Display: Checking for Fatal error: none\r\n"
                b"LogTemp: Display: previous TEST COMPLETE. EXIT CODE: 1\r\n"
                b"LogTemp: Display: LogAutomationCommandLine: Display: **** TEST COMPLETE. EXIT CODE: -1 ****\n"
                b"[2026.12.29-11.11.22:195][ 99]LogAutomationCommandLine: Display: **** TEST COMPLETE. EXIT CODE: 0 ****\n")]
            self.assertEqual(run("fake", gpu, {}), 0)
            cleanup.assert_not_called()

    def test_log_tail_cannot_start_in_the_middle_of_a_quote(self):
        log = Mock()
        marker = b"LogAutomationCommandLine: Display: **** TEST COMPLETE. EXIT CODE: 1 ****\n"
        log.open.return_value = BytesIO(b"LogTemp: Display: quoted " + marker.ljust(65536))
        self.assertFalse(low["automation_failed"](log))
        log.open.return_value = BytesIO(b"previous\n" + marker.ljust(65536))
        self.assertTrue(low["automation_failed"](log))
        log.open.return_value = BytesIO(marker)
        self.assertTrue(low["automation_failed"](log))


if __name__ == "__main__":
    unittest.main()

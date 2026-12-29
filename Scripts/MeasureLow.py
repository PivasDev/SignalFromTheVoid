"""G04: measure one windowed Windows Development LOW output, three runs per launch."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

ue = runpy.run_path(str(Path(__file__).with_name("VerifyAutomation.py")))
ROOT, GAME, LAB_URL = ue["ROOT"], ue["GAME"], ue["LAB_URL"]
verify, sample_gpu = ue["verify"], ue["sample_gpu"]
ADAPTER = "NVIDIA GeForce GTX 1650"
OUTPUT = {1080: "1920x1080", 720: "1280x720"}
TEST = "SFV.Benchmark.Lab"
EXEC = f't.MaxFPS 30,Automation RunTests {TEST};SoftQuit'
TIMEOUT = 900
P95_BUDGET_MS = 33.33


def command_for(work, resolution):
    width, height = OUTPUT[resolution].split("x")
    return (f'"{GAME}" {LAB_URL} -dx11 -windowed -ResX={width} -ResY={height} '
            f'-SFVLabQA -SFVLowRoute -nosplash -nop4 -unattended -nosound -NoVSync '
            f'-SFVRunId={work.name} -UserDir="{work}" -abslog="{work / "Run.log"}" -ExecCmds="{EXEC}"')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_run(line, index, resolution):
    row = {}
    for token in line.split():
        key, sep, value = token.partition("=")
        require(key and sep and value and key not in row, f"Bad route field {token}")
        row[key] = value
    expected = dict(run=str(index), profile="0", resolution="85", shadows="0", viewport=OUTPUT[resolution],
                    warmup_s="12", laps="15", lap_s="12", turnarounds="15", returns="15", cap="30")
    for key, value in expected.items():
        require(row.get(key) == value, f"Expected {key}={value}, got {row.get(key)}")
    for key in ("run", "profile", "resolution", "shadows", "frames", "over50", "over100",
                "valid_gt", "valid_rt", "valid_gpu", "valid_draws", "warmup_s", "laps", "lap_s",
                "turnarounds", "returns", "cap", "vram_samples"):
        require(row.get(key, "").isdecimal(), f"Missing or invalid {key}")
        row[key] = int(row[key])
    for key in ("seconds", "fps", "avg_ms", "p95_ms", "p99_ms", "max_ms", "gt_ms", "rt_ms",
                "gpu_ms", "draws", "working_set_mib", "streaming_mib", "nonstreaming_mib", "texture_pool_mib",
                "gt_p95_ms", "rt_p95_ms", "gpu_p95_ms", "peak_working_set_mib", "commit_mib", "peak_commit_mib",
                "available_ram_mib", "actual_warmup_s", "vram_peak_mib", "vram_min_budget_mib", "vram_peak_pct"):
        require(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", row.get(key, "")), f"Missing or invalid {key}")
        row[key] = float(row[key])
        require(math.isfinite(row[key]) and row[key] > 0, f"Unavailable {key}")
    count, seconds = row["frames"], row["seconds"]
    require(0 < count and 0 <= row["over100"] <= row["over50"] <= count, "Bad frame counts")
    for key in ("valid_gt", "valid_rt", "valid_gpu", "valid_draws"):
        require(0 < row[key] <= count and row[key] * 100 >= 99 * count, f"Insufficient coverage: {key}")
    # UE rounds to hundredths. The last frame may extend the 180 s window.
    require(180 <= seconds <= 180.01 + row["max_ms"] / 1000, "Bad route duration")
    require(abs(count / seconds - row["fps"]) <= .01 and
            abs(1000 * seconds / count - row["avg_ms"]) <= .006 + 5 / count, "Inconsistent frame timing")
    require(row["p95_ms"] <= row["p99_ms"] <= row["max_ms"] and row["avg_ms"] <= row["max_ms"],
            "Inconsistent percentiles")
    for boundary in (50, 100):
        at_or_below = count - row[f"over{boundary}"]
        for key, percentile in (("p95_ms", 95), ("p99_ms", 99), ("max_ms", 100)):
            rank = (percentile * count + 99) // 100
            # A printed 100.00 can be a hair above or below the unrounded counter cutoff.
            require(row[key] == boundary or (row[key] > boundary) == (rank > at_or_below),
                    f"{key} contradicts over{boundary}")
    require(row["actual_warmup_s"] >= row["warmup_s"], "Incomplete warm-up")
    require(row["working_set_mib"] <= row["peak_working_set_mib"]
            and row["commit_mib"] <= row["peak_commit_mib"], "Inconsistent memory peaks")
    # DXGI sampling runs at most once a second on frame boundaries. The maximum measured
    # inter-frame interval bounds how late each reading can be, even on a slow machine.
    require(math.floor(seconds / (1 + row["max_ms"] / 1000)) <= row["vram_samples"] <= int(seconds) + 1
            and row["vram_samples"] > 1, "Incomplete video memory sampling")
    require(row["vram_peak_pct"] <= 100 * (row["vram_peak_mib"] + .05)
            / max(row["vram_min_budget_mib"] - .05, .01) + .0051, "Inconsistent video memory budget")
    return row


def parse_log(text, code, run_id, resolution):
    verify(text, {TEST}, code, run_id)
    command = re.search(r"^LogInit: Command Line: (.*)$", text, re.M)[1]
    work = ROOT / "Saved/CoreLow" / run_id
    expected = command_for(work, resolution).split('" ', 1)[1]
    # LogInit omits the executable and may omit quotes around paths without spaces.
    for path in (work, work / "Run.log"):
        if not any(char.isspace() for char in str(path)):
            command = command.replace(f'"{path}"', str(path))
            expected = expected.replace(f'"{path}"', str(path))
    require(command == expected, "Unexpected LOW launch arguments")
    require("LogInit: Build Configuration: Development" in text and
            re.search(r"^LogInit: Engine Version: 5\.6\.1\b", text, re.M), "Expected UE 5.6.1 Development")
    for key, value in (("rhiname", "D3D11"), ("rhifeaturelevel", "SM5")):
        require(re.findall(rf'Metadata set : {key}="([^"]+)"', text) == [value], f"Expected {value}")
    require(re.findall(r"LogRHI: +Name: (.*)$", text, re.M) == [ADAPTER], "Wrong active RHI adapter")
    require(re.findall(r't\.MaxFPS = "([^"]+)"', text) == ["30"], "Expected active 30 FPS cap")
    require(re.findall(r'r\.VSync = "([^"]+)"', text) == ["0"], "Expected VSync disabled")
    start = text.index("LogAutomationController: Display: Test Started.")
    end = text.index("LogAutomationController: Display: Test Completed.")
    lines = re.findall(r"LogTemp: Display: SFV_LOW_ROUTE (.*)$", text[start:end], re.M)
    require(len(lines) == text.count("SFV_LOW_ROUTE") == 3, "Expected three LOW results within the test")
    runs = [parse_run(line, i, resolution) for i, line in enumerate(lines, 1)]
    for previous, current in zip(runs, runs[1:]):
        for key in ("peak_working_set_mib", "peak_commit_mib"):
            require(current[key] >= previous[key], f"Process peak decreased: {key}")
    entry = re.findall(r"LogLoad: Took ([0-9.]+) seconds to LoadMap\(/Engine/Maps/Entry\)", text)
    require(len(entry) == 1 and float(entry[0]) > 0, "Missing or ambiguous Entry load time")
    return {"runs": runs, "entry_load_seconds": float(entry[0]),
            "over_100_ms": sum(row["over100"] for row in runs),
            "vram_under_85_pct": all(row["vram_peak_pct"] < 85 for row in runs),
            "pool_warnings": len(re.findall(r"texture streaming pool over budget|texture pool is over budget", text, re.I))}


def check_frames(text, run):
    """Verify the unsorted samples against the log before using them to diagnose a hitch."""
    header = "frame,frame_ms,delta_ms,idle_ms,overshoot_ms,gt_ms,rt_ms,gpu_ms,draws,focused".split(",")
    reader = csv.reader(text.splitlines(), strict=True)
    require(next(reader, None) == header, "Unexpected frame trace header")
    columns = {key: [] for key in header[1:]}
    for index, values in enumerate(reader, 1):
        require(len(values) == len(header) and values[0] == str(index) and values[-1] in ("0", "1"),
                f"Invalid frame row {index}")
        for key, raw in zip(columns, values[1:]):
            value = float(raw)
            require(math.isfinite(value) and value >= 0, f"Bad {key} at frame {index}")
            columns[key].append(value)
        require(columns["frame_ms"][-1] > 0 and columns["delta_ms"][-1] > 0
                and columns["overshoot_ms"][-1] <= columns["idle_ms"][-1], f"Bad timing at frame {index}")
    times = columns["frame_ms"]
    require(times and len(times) == run["frames"], "Incomplete frame trace")

    def percentile(values, p=95):
        return sorted(values)[(len(values) * p + 99) // 100 - 1]

    def match(key, value):
        # Nine decimal places in the trace and two in the UE aggregate.
        require(abs(run[key] - value) <= .005001, f"Frame trace disagrees with {key}")

    match("seconds", sum(times) / 1000)
    match("avg_ms", sum(times) / len(times))
    p95, p99 = percentile(times), percentile(times, 99)
    match("p95_ms", p95)
    match("p99_ms", p99)
    match("max_ms", max(times))
    for threshold in (50, 100):
        require(sum(t > threshold for t in times) <= run[f"over{threshold}"] <= sum(t >= threshold for t in times),
                f"Frame trace disagrees with over{threshold}")
    for name in ("gt", "rt", "gpu", "draws"):
        key = name if name == "draws" else name + "_ms"
        valid = [value for value in columns[key] if value > 0]
        require(valid and len(valid) == run["valid_" + name], f"Trace coverage mismatch for {name}")
        match(key, sum(valid) / len(valid))
        if name != "draws":
            match(name + "_p95_ms", percentile(valid))
    worst = times.index(max(times))
    return {"p95_ms": p95, "p99_ms": p99,
            "worst_frame": worst + 1, "worst_sample": {k: v[worst] for k, v in columns.items()},
            "focused_frames": int(sum(columns["focused"])), "idle_p95_ms": percentile(columns["idle_ms"]),
            "overshoot_p95_ms": percentile(columns["overshoot_ms"])}


def timing_targets(runs):
    require(len(runs) == 3, "Missing LOW series")
    return {"p95_target_met": all(r["trace"]["p95_ms"] <= P95_BUDGET_MS for r in runs),
            "p99_within_1_25x": all(r["trace"]["p99_ms"] <= 1000 / 30 * 1.25 for r in runs)}


def focus_coverage(runs):
    require(len(runs) == 3, "Missing LOW series")
    focused = []
    for index, row in enumerate(runs, 1):
        hits = row["trace"]["focused_frames"]
        require(row["frames"] > 0 and 0 <= hits <= row["frames"], "Invalid focus count")
        if hits == row["frames"]:
            focused.append(index)
    return {"focused_runs": focused, "all_frames_focused": len(focused) == len(runs)}


def gpu_summary(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream, skipinitialspace=True) if r.get("name") == ADAPTER]
    require(len(rows) >= 2 and len({r.get("index") for r in rows}) == 1 and rows[0].get("index"),
            "Missing or ambiguous GTX telemetry")
    require(all(re.fullmatch(r"P\d+", r.get("pstate") or "") for r in rows), "Missing GTX P-state")
    summary = {"adapter": ADAPTER, "samples": len(rows), "pstates": sorted({r["pstate"] for r in rows})}
    for key in ("power.draw [W]", "power.limit [W]", "enforced.power.limit [W]", "power.default_limit [W]",
                "clocks.current.graphics [MHz]", "utilization.gpu [%]", "memory.used [MiB]", "temperature.gpu"):
        values = [float(r[key]) for r in rows if re.fullmatch(r"\d+(?:\.\d+)?", r.get(key) or "")]
        if "limit" not in key:
            require(len(values) == len(rows) and max(values) > 0, f"Incomplete telemetry for {key}")
        summary[key] = {"min": min(values, default=None), "max": max(values, default=None),
                        "missing": len(rows) - len(values)}
    limit = summary["enforced.power.limit [W]"]["min"]
    # A startup boost cannot establish that the board left its idle clock under sustained load.
    summary["low_clock_loaded_samples"] = sum(float(r["clocks.current.graphics [MHz]"]) <= 300
                                               and float(r["utilization.gpu [%]"]) >= 50 for r in rows)
    summary["power_uncertain"] = (limit is None or limit <= 5 or summary["enforced.power.limit [W]"]["missing"] > 0
                                  or summary["clocks.current.graphics [MHz]"]["max"] <= 300
                                  or summary["low_clock_loaded_samples"] > 0)
    return summary


def total_memory():
    try:
        result = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                                check=True, capture_output=True, text=True, timeout=5)
        for name, mib in csv.reader(result.stdout.splitlines(), skipinitialspace=True):
            if name == ADAPTER and mib.isdecimal() and int(mib) > 0:
                return int(mib)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass  # Optional board capacity. Never infer it from the model name.
    return None


def build_identity():
    # HEAD can refer to the parent of a tested but uncommitted patch. Preserve the actual
    # benchmark input and measured game binary fingerprints in addition to that reference.
    test = ROOT / "Source/SignalFromTheVoid/Private/Production/Tests"
    binary = GAME.parent / "SignalFromTheVoid/Binaries/Win64/SignalFromTheVoid.exe"
    files = [test / "SFVLabRouteTest.cpp", test / "SFVLowVideoMemory.h", binary, Path(__file__).resolve()]
    result = {}
    for path in files:
        with path.open("rb") as stream:
            result[path.relative_to(ROOT).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def automation_failed(log):
    try:
        with log.open("rb") as stream:
            size = stream.seek(0, 2)
            # Include the preceding byte to keep a complete line at the 64 KiB boundary.
            stream.seek(max(0, size - 65536 - 1))
            tail = stream.read()
    except OSError:
        return False  # The log can be absent or locked during startup.
    if size > 65536:
        tail = tail.partition(b"\n")[2]  # The first line may start in the middle of a quote.
    return bool(re.search(
        rb"^(?:\[[0-9.:-]+\]\[ *\d+\])?"
        rb"(?:LogAutomationCommandLine: Display: \*{4} TEST COMPLETE\. EXIT CODE: -?[1-9]\d* \*{4}\r?$"
        rb"|(?:Log\w+: (?:Error|Fatal): )?Fatal error:)", tail, re.MULTILINE))


def run_window(command, gpu, report):
    sample_gpu(gpu)
    report["sample_count"] = 1
    sample_errors = report["sample_errors"] = []
    process = subprocess.Popen(command, cwd=GAME.parent)
    deadline = time.monotonic() + TIMEOUT
    failed = False
    log = gpu.with_name("Run.log")
    try:
        while time.monotonic() < deadline:
            try:
                return process.wait(timeout=min(3, max(0, deadline - time.monotonic())))
            except subprocess.TimeoutExpired:
                try:
                    sample_gpu(gpu)
                    report["sample_count"] += 1
                except (OSError, RuntimeError, subprocess.SubprocessError) as error:
                    # Preserve the UE log and let the game finish normally even if telemetry fails.
                    sample_errors.append(str(error))
                # UE may stall releasing D3D11 resources after SoftQuit has already failed.
                if not failed and automation_failed(log):
                    failed = True
                    deadline = min(deadline, time.monotonic() + 8)
        if failed:
            raise TimeoutError("LOW automation failed and did not shut down cleanly")
        raise TimeoutError(f"LOW timed out after {TIMEOUT}s")
    finally:
        if process.poll() is None:
            # Only this invocation's bootstrapper and its child game.
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], timeout=15, check=True)
            process.wait(timeout=15)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--resolution", type=int, choices=OUTPUT, action="append")
    options = parser.parse_args().resolution or [1080]
    if len(options) != 1:
        parser.error("Choose one output per invocation")
    resolution = options[0]
    if not GAME.is_file():
        sys.exit("Run Scripts\\UE.bat package first")
    start = datetime.now(timezone.utc)
    work = ROOT / "Saved/CoreLow" / start.strftime("%Y%m%d-%H%M%S-%f")
    work.mkdir(parents=True)
    gpu = work / "GPU.csv"
    command = command_for(work, resolution)
    report = {"run_id": work.name, "start_utc": start.isoformat(), "command": command,
              "output": OUTPUT[resolution], "p95_budget_ms": P95_BUDGET_MS, "p95_target_met": None, "valid": False}
    print("LOW output:", work, flush=True)
    try:
        report["head_sha"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        report["sha256"] = build_identity()
        report["vram_total_mib"] = total_memory()
        report["exit_code"] = run_window(command, gpu, report)
        text = (work / "Run.log").read_text(encoding="utf-8-sig", errors="replace")
        report.update(parse_log(text, report["exit_code"], work.name, resolution))
        for run in report["runs"]:
            trace = work / "Saved" / "LowFrames" / f"Run{run['run']}.csv"
            data = trace.read_bytes()
            run["trace"] = check_frames(data.decode("utf-8-sig"), run)
            run["trace"]["sha256"] = hashlib.sha256(data).hexdigest()
        report.update(timing_targets(report["runs"]))
        report.update(focus_coverage(report["runs"]))
        report["gpu"] = gpu_summary(gpu)
        require(not report["sample_errors"] and report["gpu"]["samples"] == report["sample_count"],
                "GPU sampling interrupted")
        report["valid"] = True
    except (SystemExit, ValueError, csv.Error, RuntimeError, OSError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
        sys.exit(f"Invalid LOW measurement: {error}")
    finally:
        report["end_utc"] = datetime.now(timezone.utc).isoformat()
        (work / "Report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("Valid measurement. All three p95 <= 33.33 ms:", report["p95_target_met"])
    print("FApp focused frames per run:", ", ".join(
        f'{r["trace"]["focused_frames"]}/{r["frames"]}' for r in report["runs"]))
    if not report["all_frames_focused"]:
        print("Focus was incomplete. Do not treat this as three foreground runs.")


if __name__ == "__main__":
    main()

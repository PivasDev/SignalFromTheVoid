"""Verify named UE tests and run the Windows Development archive with an isolated user directory."""
from datetime import datetime
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "SignalFromTheVoid.uproject"
GAME = ROOT / "Builds/Production/Windows/SignalFromTheVoid.exe"
LAB_MODE = "/Script/SignalFromTheVoid.SFVLabMode"
LAB_URL = f"/Engine/Maps/Entry?game={LAB_MODE}"
WINDOW = "-dx11 -windowed -ResX=1280 -ResY=720"
LEGACY_TESTS = {"SFV.Production.Saves", "SFV.Production.Lab"}
EQUIPMENT_TESTS = LEGACY_TESTS | {"SFV.Production.Equipment"}
GATE_TESTS = EQUIPMENT_TESTS | {"SFV.Production.Passage"}
CONTRACT_TESTS = {"SFV.Production.ArrivalContract", "SFV.Production.DecoderContract"}
CORE_TESTS = GATE_TESTS | CONTRACT_TESTS
FOLDERS = {"qa": "FoundationQA", "profiles": "FoundationBench", "coretest": "CoreTest",
           "corepie": "CorePIE", "coreqa": "CoreQA", "corecontinue": "CoreContinue", "corebench": "CoreBench"}
QUICK = Path("Saved/SaveGames/SFV_Production_Quick_A.sav")


def prototype_tests():
    source = ROOT / "Source/SignalFromTheVoid/Private/Tests"
    return {name for cpp in source.rglob("*.cpp")
            for name in re.findall(r'"(SFV\.Prototype\.\w+)"', cpp.read_text(encoding="utf-8"))}


def verify(text, expected, code=0, run_id=None):
    # Live runs include an invocation ID. Archived TestExit logs predate SoftQuit.
    if code or not expected or "Fatal error:" in text or "=== Handled ensure: ===" in text:
        sys.exit(f"Verification failed (exit {code}, expected {len(expected)} tests)")
    if run_id is not None:
        commands = re.findall(r"^LogInit: Command Line: (.*)$", text, re.MULTILINE)
        if not run_id or len(commands) != 1 or f"-SFVRunId={run_id}" not in commands[0].split():
            sys.exit("Stale or unrelated automation log: SFVRunId mismatch")

    found = re.findall(r"LogAutomationCommandLine: Display: Found (\d+) automation tests based on", text)
    starts = list(re.finditer(r"LogAutomationController: Display: Test Started\. Name=\{[^}]+\} Path=\{([^}]+)\}", text))
    results = list(re.finditer(
        r"LogAutomationController: (?:Display|Warning|Error): Test Completed\. "
        r"Result=\{(\w+)\} Name=\{[^}]+\} Path=\{([^}]+)\}", text))
    passed = [match[2] for match in results if match[1] == "Success"]
    started = [match[1] for match in starts]
    if (found != [str(len(expected))] or sorted(started) != sorted(expected)
            or sorted(passed) != sorted(expected) or len(results) != len(expected)):
        sys.exit(f"Unexpected automation results: expected {sorted(expected)}, found {found}, "
                 f"started {started}, completed {[match.groups() for match in results]}")
    start_offsets = {match[1]: match.end() for match in starts}
    if any(match.start() < start_offsets[match[2]] for match in results):
        sys.exit("Automation result precedes its test start")

    # UE 5.6 SoftQuit reports its status before IsTestingComplete emits the final count.
    last = results[-1].end()
    status = list(re.finditer(r"LogAutomationCommandLine: Display: \*{4} TEST COMPLETE\. EXIT CODE: (-?\d+) \*{4}", text))
    if run_id is not None or status:
        if len(status) != 1 or status[0][1] != "0" or status[0].start() < last:
            sys.exit("Missing, early or unsuccessful automation exit status")
        last = status[0].end()
    queue = list(re.finditer(
        r"LogAutomationCommandLine: Display: \.\.\.Automation Test Queue Empty (\d+) tests performed\.", text))
    if len(queue) != 1 or queue[0][1] != str(len(expected)) or queue[0].start() < last:
        sys.exit(f"Missing, early or mismatched automation queue completion: expected {len(expected)}, "
                 f"got {[match[1] for match in queue]}")
    if run_id is not None and "Log file closed," not in text[queue[0].end():]:
        sys.exit("Automation log ended before a clean shutdown")
    if "Set new viewmode:" in text:
        sys.exit("Unexpected change of debug view")
    print(f"Verified {len(passed)} named tests")


def write_launcher():
    launcher = GAME.with_name("Play-Production.bat")
    command = (f'start "" "%~dp0{GAME.name}" {LAB_URL} {WINDOW} '
               r'-UserDir="%LOCALAPPDATA%\SignalFromTheVoid\Production"')
    launcher.write_text(f"@echo off\n{command}\nexit /b %errorlevel%\n", encoding="ascii")
    print("Manual launch:", launcher)


def copy_checkpoint(work):
    runs = ROOT / "Saved" / FOLDERS["coreqa"]
    latest = max(runs.glob("*/Verified.txt"), default=None)
    if not latest or not (latest.parent / QUICK).is_file():
        sys.exit("Run Scripts\\UE.bat coreqa to create a verified Quick checkpoint")
    verified = set(latest.read_text(encoding="ascii").strip().split(" + "))
    if verified not in (CORE_TESTS, GATE_TESTS, EQUIPMENT_TESTS, LEGACY_TESTS):
        sys.exit("Unrecognized coreqa marker. Create a fresh coreqa checkpoint.")
    target = work / QUICK
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(latest.parent / QUICK, target)
    print("Checkpoint from:", latest.parent, flush=True)
    return verified == LEGACY_TESTS


def sample_gpu(path):
    fields = ("timestamp,index,name,pstate,power.draw,power.limit,enforced.power.limit,power.default_limit,"
              "clocks.current.graphics,utilization.gpu,memory.used,temperature.gpu,clocks_event_reasons.sw_power_cap")
    result = subprocess.run(["nvidia-smi", "--query-gpu=" + fields, "--format=csv,nounits"],
                            capture_output=True, text=True, timeout=5, check=True,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    lines = result.stdout.strip().splitlines()
    if len(lines) < 2:
        raise RuntimeError("nvidia-smi returned no samples")
    with path.open("a", encoding="utf-8") as stream:
        if not stream.tell():
            stream.write(lines[0] + "\n")
        stream.write("\n".join(lines[1:]) + "\n")


def wait_for_tests(command, cwd, log, timeout, gpu):
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    if gpu:
        print("GPU telemetry:", gpu, flush=True)
        sample_gpu(gpu)
    process = subprocess.Popen(command, cwd=cwd, startupinfo=startup)
    deadline = time.monotonic() + timeout
    failed = False
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                if failed:
                    sys.exit("Automation reported failure and did not shut down cleanly")
                sys.exit(f"Automation timeout after {timeout} seconds")
            try:
                return process.wait(timeout=min(3, remaining))
            except subprocess.TimeoutExpired:
                if gpu:
                    sample_gpu(gpu)
                if not failed and log.is_file():
                    # UE 5.6 may stall releasing D3D11 resources after SoftQuit sets GIsCriticalError.
                    with log.open("rb") as stream:
                        stream.seek(max(0, stream.seek(0, os.SEEK_END) - 65536))
                        tail = stream.read()
                    if re.search(rb"TEST COMPLETE\. EXIT CODE: -?[1-9]\d*|Fatal error:", tail):
                        failed = True
                        deadline = min(deadline, time.monotonic() + 8)
    finally:
        if process.poll() is None:
            # The packaged bootstrapper owns a child game process. Target only this invocation.
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           creationflags=subprocess.CREATE_NO_WINDOW, timeout=15, check=False)
            process.wait(timeout=15)


def run(mode, editor=None):
    if mode == "core":
        user = Path(os.environ["LOCALAPPDATA"]) / "SignalFromTheVoid/Production"
        subprocess.Popen(f'"{editor}" "{PROJECT}" {LAB_URL} -game {WINDOW} -NoLiveCoding -UserDir="{user}"',
                         cwd=ROOT)
        return
    packaged = mode not in ("coretest", "corepie")
    if packaged and not GAME.is_file():
        sys.exit("Run Scripts\\UE.bat package first")
    if mode == "launcher":
        write_launcher()
        return
    work = ROOT / "Saved" / FOLDERS[mode] / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    work.mkdir(parents=True)
    log = work / "Run.log"
    print("Log:", log, flush=True)
    if packaged:
        # Keep simulated input independent of desktop focus. The D3D11 viewport still renders.
        flags = [f'"{GAME}"', WINDOW, "-RenderOffscreen"]
    else:
        flags = [f'"{editor.with_name("UnrealEditor-Cmd.exe")}"', f'"{PROJECT}"',
                 "-nullrhi", "-nosound", "-NoLiveCoding"]
        if os.environ.get("SFV_ZEN_IPV4") == "attached":
            flags.append("-NoZenAutoLaunch=127.0.0.1:8558")
    if mode.startswith("core"):
        flags.append("-SFVLabQA")
        if mode == "corepie":
            flags.extend(["-RenderOffscreen", "-culture=en", '-LogCmds="LogAutomationTest Log"',
                          "-ini:Engine:[/Script/EngineSettings.GameMapsSettings]:GlobalDefaultGameMode=" + LAB_MODE])
        else:
            flags.insert(1 if packaged else 2, LAB_URL)
            if mode == "coretest":
                flags.append("-game")

    if mode == "profiles":
        expected = {"SFV.Benchmark.Profiles"}
        commands = "t.MaxFPS 0,Automation RunTests SFV.Benchmark.Profiles"
        flags.extend(["-SFVProfileQA", "-nosound"])
    elif mode == "corebench":
        expected = {"SFV.Benchmark.Lab"}
        commands = "t.MaxFPS 0,Automation RunTests SFV.Benchmark.Lab"
        flags.append("-nosound")
    elif mode == "qa":
        expected = prototype_tests()
        commands = "Automation RunTests SFV.Prototype."
        flags.extend(["-SFVScreenshots", '-LogCmds="LogAudio Verbose"'])
    elif mode == "corecontinue":
        expected = {"SFV.Production.Lab"}
        commands = "Automation RunTests SFV.Production.Lab"
        if copy_checkpoint(work):
            flags.append("-SFVLegacyLab")
        flags.append("-SFVContinue")
    else:
        expected = ({"SFV.Production.Lab"} | CONTRACT_TESTS) if mode == "corepie" else CORE_TESTS
        commands = "Automation RunTests SFV.Production."
        if mode == "coreqa":
            flags.append("-SFVScreenshots")

    if mode == "coretest":
        # Uncapped NullRHI can reach the 0.5 ms minimum step. From rest the
        # first movement then falls below UE's sweep threshold on fast CPUs.
        commands = "t.MaxFPS 120," + commands
    elif mode in ("coreqa", "corecontinue"):
        commands = "t.MaxFPS 30," + commands
    # Let the engine close its logs normally instead of forcing process termination on a log phrase.
    flags.extend(["-nosplash", "-unattended", "-nop4", f"-SFVRunId={work.name}",
                  f'-UserDir="{work}"', f'-abslog="{log}"', f'-ExecCmds="{commands};SoftQuit"'])
    timeout = 600 if mode in ("profiles", "corepie", "coretest") else 300
    code = wait_for_tests(" ".join(flags), GAME.parent if packaged else ROOT, log,
                          timeout, work / "GPU.csv" if mode == "corebench" else None)
    if not log.is_file():
        sys.exit(f"No UE log, launcher returned {code}")
    text = log.read_text(encoding="utf-8-sig", errors="replace")
    for line in text.splitlines():
        if any(tag in line for tag in ("Test Completed.", "SFV_ROUTE ", "SFV_LAB_ROUTE ", "tests performed.")):
            print(line)
    verify(text, expected, code, work.name)
    if mode == "corepie" and not re.search(r"UEDPIE_\d+_Entry\b", text):
        sys.exit("No evidence of a PIE world for Entry")
    if mode in ("profiles", "corebench"):
        prefix = "SFV_ROUTE" if mode == "profiles" else "SFV_LAB_ROUTE"
        if sorted(re.findall(prefix + r" profile=(\d+)\b", text)) != ["0", "1", "2"]:
            sys.exit("Expected exactly one sample from each graphics profile")
    if list(work.rglob("ScreenShot*.png")):
        sys.exit("Unexpected debug view or screenshot hotkey")
    if mode == "coreqa":
        if not (work / QUICK).is_file():
            sys.exit("Missing Quick checkpoint after the packaged run")
        captures = {"LabEntry", "LabRestored", "LabOverload", "LabPower", "LabDoor", "LabExit"}
        missing = captures - {path.stem for path in work.rglob("Lab*.png") if path.stat().st_size}
        if missing:
            sys.exit(f"Missing lab screenshots: {sorted(missing)}")
        (work / "Verified.txt").write_text(" + ".join(sorted(CORE_TESTS)) + "\n", encoding="ascii")


if __name__ == "__main__":
    if "--log" in sys.argv:
        expected = {"SFV.Prototype.Witness"} if "--pie" in sys.argv else prototype_tests()
        path = Path(sys.argv[sys.argv.index("--log") + 1])
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if "--nav" in sys.argv:
            expected = {"SFV.Integration.Navigation"}
            if "SFV_NAV completed round trip" not in text:
                sys.exit("No completed navigation round trip")
        verify(text, expected, run_id=os.environ.get("SFV_AUTOMATION_ID", ""))
    elif "--run" in sys.argv:
        run(sys.argv[2].lower(), Path(sys.argv[3]))
    else:
        run("profiles" if "--profiles" in sys.argv else "qa")

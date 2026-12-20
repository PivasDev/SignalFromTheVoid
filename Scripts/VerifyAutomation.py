"""Verify named UE tests and run the Windows Development archive with an isolated user directory."""
from datetime import datetime
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "Builds/GameFoundation/Windows/SignalFromTheVoid.exe"


def prototype_tests():
    source = ROOT / "Source/SignalFromTheVoid/Private/Tests"
    return {name for cpp in source.rglob("*.cpp")
            for name in re.findall(r'"(SFV\.Prototype\.\w+)"', cpp.read_text(encoding="utf-8"))}


def verify(text, expected, code=0):
    # A launcher may exit successfully even if the test failed or the queue was empty.
    results = re.findall(r"Test Completed\. Result=\{(\w+)\} .*?Path=\{([^}]+)\}", text)
    passed = {path for status, path in results if status == "Success"}
    if (code or not expected or passed != expected or len(results) != len(expected)
            or f"Automation Test Queue Empty {len(expected)} tests performed." not in text):
        sys.exit(f"Verification failed (exit {code}). Missing or failed: {sorted(expected - passed)}")
    if "Set new viewmode:" in text:
        sys.exit("Unexpected change of debug view")
    print(f"Verified {len(passed)} named tests")


def run(benchmark):
    if not GAME.is_file():
        sys.exit("Run Scripts\\UE.bat package first")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    work = ROOT / "Saved" / ("FoundationBench" if benchmark else "FoundationQA") / stamp
    work.mkdir(parents=True)
    log = work / "Run.log"
    if benchmark:
        expected = {"SFV.Benchmark.Profiles"}
        mode = ["-SFVProfileQA", "-nosound", '-ExecCmds="t.MaxFPS 0,Automation RunTests SFV.Benchmark.Profiles"']
    else:
        expected = prototype_tests()
        mode = ["-SFVScreenshots", '-LogCmds="LogAudio Verbose"', '-ExecCmds="Automation RunTests SFV.Prototype."']
    flags = ["-dx11", "-RenderOffscreen", "-windowed", "-ResX=1280", "-ResY=720",
             "-nosplash", "-unattended", "-nop4", '-TestExit="Automation Test Queue Empty"',
             f'-UserDir="{work}"', f'-abslog="{log}"', *mode]
    print("Log:", log, flush=True)
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    process = subprocess.Popen(f'"{GAME}" ' + " ".join(flags), cwd=GAME.parent, startupinfo=startup)
    try:
        code = process.wait(timeout=600 if benchmark else 240)
    except subprocess.TimeoutExpired:
        sys.exit(f"Timed out, check process {process.pid} and log")
    if not log.is_file():
        sys.exit(f"No UE log, launcher returned {code}")
    text = log.read_text(encoding="utf-8-sig", errors="replace")
    for line in text.splitlines():
        if any(tag in line for tag in ("Test Completed.", "SFV_ROUTE ", "Error: ", "tests performed.")):
            print(line)
    verify(text, expected, code)
    if benchmark and set(re.findall(r"SFV_ROUTE profile=(\d+)", text)) != {"0", "1", "2"}:
        sys.exit("Missing profile samples")
    if list(work.rglob("ScreenShot*.png")):
        sys.exit("Unexpected debug view or screenshot hotkey")


if __name__ == "__main__":
    if "--log" in sys.argv:
        expected = {"SFV.Prototype.Witness"} if "--pie" in sys.argv else prototype_tests()
        path = Path(sys.argv[sys.argv.index("--log") + 1])
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        if "--nav" in sys.argv:
            expected = {"SFV.Integration.Navigation"}
            if "SFV_NAV completed round trip" not in text:
                sys.exit("No completed navigation round trip")
        verify(text, expected)
    else:
        run("--profiles" in sys.argv)

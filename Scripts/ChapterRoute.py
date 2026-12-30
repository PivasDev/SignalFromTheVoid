"""Launch the isolated Chapter 01 fixture or verify a fresh PIE / D3D11 walk."""
from datetime import datetime
import os
from pathlib import Path
import re
import subprocess
import sys

# UE invokes this script with -I. Load only the project's neighbouring verifier.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from VerifyAutomation import PROJECT, ROOT, WINDOW, verify, wait_for_tests

MODE = "/Script/SignalFromTheVoid.SFVChapterMode"
URL = f"/Engine/Maps/Entry?game={MODE}"
TEST = "SFV.Chapter01.Route"
# The disposable world's checkpoint inventory changes as rooms are added.
LAYOUT = "B11"
SAVE_LAYOUT = "B11-Items"
CAPTURES = {"Lift", "Reception", "Pass", "Dock", "Sealed", "Before", "After", "Power", "Report", "Documents",
            "Duplicate", "Bypass", "Line", "Room", "End"}


def verify_route(text, code, run_id, pie):
    verify(text, {TEST}, code, run_id)
    trace = text.split("Test Started. Name=", 1)[1].split("Test Completed. Result=", 1)[0]
    world = "PIE" if pie else "Game"
    completed = re.findall(r"\bSFV_CH01_COMPLETE world=(\w+) last=(\w+) pawn=SFVExplorer_\d+ restart=(\w+)", trace)
    if completed != [(world, LAYOUT, "B01")] or trace.count("SFV_CH01_COMPLETE") != 1:
        sys.exit(f"Expected one completed Chapter 01 walk to {LAYOUT} and restart in {world}")
    if (trace.count("SFV_CH01_LIFT stop=1 blocked=1 resumed=1 travel=63") != 1 or
            trace.count("SFV_CH01_ITEMS pass=471 chip=1 device=17 receipt=471") != 1):
        sys.exit("Missing lift stop or item ownership evidence")
    ends = re.findall(r"\bSFV_CH01_END via=([\w.]+)", trace)
    if ends != ["Ch01.Staff.Operator", "Ch01.Comms.Socket"] or trace.count("SFV_CH01_RETURN same_tray=1 duplicate=1") != 1:
        sys.exit("Missing tray comparison or either exit")
    if trace.count("SFV_CH01_LINE dead=1 wrong=1 cancelled=1 restored=1 diverted=1") != 1:
        sys.exit("Missing LINE refusal, retry, cancellation or restore evidence")
    if pie and not re.search(r"UEDPIE_\d+_Entry\b", text):
        sys.exit("No evidence of a PIE world for Entry")


def run(mode, editor):
    if mode not in {"ch01", "ch01pie", "ch01dx"}:
        sys.exit("Use Scripts\\UE.bat ch01, ch01pie or ch01dx")
    flags = ["-NoLiveCoding"]
    if os.environ.get("SFV_ZEN_IPV4") == "attached":
        flags.append("-NoZenAutoLaunch=127.0.0.1:8558")
    if mode == "ch01":
        # Keep the optional local Zen owner alive until the game has exited.
        user = Path(os.environ["LOCALAPPDATA"]) / "SignalFromTheVoid/ChapterRoute" / SAVE_LAYOUT
        return subprocess.call(f'"{editor}" "{PROJECT}" {URL} -game {WINDOW} {" ".join(flags)} '
                               f'-UserDir="{user}"', cwd=ROOT)

    pie = mode == "ch01pie"
    work = ROOT / "Saved" / ("ChapterPIE" if pie else "ChapterDX") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    work.mkdir(parents=True)
    log = work / "Run.log"
    print("Log:", log, flush=True)
    command = [f'"{editor.with_name("UnrealEditor-Cmd.exe")}"', f'"{PROJECT}"']
    if pie:
        command.extend(["-nullrhi", "-culture=en", '-LogCmds="LogAutomationTest Log"',
                        "-ini:Engine:[/Script/EngineSettings.GameMapsSettings]:GlobalDefaultGameMode=" + MODE])
    else:
        command.extend([URL, "-game", WINDOW, "-SFVScreenshots"])
    command.extend([*flags, "-RenderOffscreen", "-nosound", "-nosplash", "-unattended", "-nop4",
                    "-SFVChapterQA", f"-SFVRunId={work.name}", f'-UserDir="{work}"', f'-abslog="{log}"',
                    f'-ExecCmds="t.MaxFPS {60 if pie else 0},Automation RunTests {TEST};SoftQuit"'])
    code = wait_for_tests(" ".join(command), ROOT, log, 600, None)
    if not log.is_file():
        sys.exit(f"No UE log, launcher returned {code}")
    text = log.read_text(encoding="utf-8-sig", errors="replace")
    for line in text.splitlines():
        if "SFV_CH01_" in line or "Test Completed." in line:
            print(line)
    verify_route(text, code, work.name, pie)
    if not pie:
        missing = {"Chapter" + name for name in CAPTURES} - {
            path.stem for path in work.rglob("Chapter*.png") if path.stat().st_size}
        if missing:
            sys.exit(f"Missing Chapter 01 screenshots: {sorted(missing)}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1].lower(), Path(sys.argv[2])))

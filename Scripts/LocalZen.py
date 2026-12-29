"""Run one UE check with the installed Zen cache on IPv4 loopback only."""
import http.client
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ZEN = Path(os.environ["LOCALAPPDATA"]) / "UnrealEngine/Common/Zen"


def ready():
    connection = http.client.HTTPConnection("127.0.0.1", 8558, timeout=1)
    try:
        connection.request("GET", "/health/ready")
        response = connection.getresponse()
        return response.status == 200 and response.read(16).strip() == b"OK!"
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def check(mode):
    print("Using local UE cache on 127.0.0.1:8558", flush=True)
    env = dict(os.environ, SFV_ZEN_IPV4="attached")
    return subprocess.call(["cmd.exe", "/d", "/c", r"Scripts\UE.bat", mode], env=env, cwd=ROOT)


def run(mode):
    if mode not in {"test", "pie", "nav", "coretest", "corepie", "coretransfer", "package",
                    "ch01", "ch01pie", "ch01dx"}:
        sys.exit("Unsupported local Zen check")
    if ready():
        return check(mode)
    if not (ZEN / "Data").is_dir():
        sys.exit("No installed local Zen cache")
    # Give Zen its own lifetime token. Release it and await shutdown before the next
    # batch command can attach to a service whose owner just exited.
    with subprocess.Popen([sys.executable, "-I", "-c", "import sys; sys.stdin.buffer.read(1)"],
                          stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as owner:
        # Use the same user installation, data and retention as the UE 5.6 autolauncher.
        service = subprocess.Popen(
            [ZEN / "Install/zenserver.exe", "--port", "8558", "--data-dir", ZEN / "Data",
             "--http", "asio", "--http-forceloopback", "--gc-cache-duration-seconds", "1209600",
             "--gc-interval-seconds", "21600", "--gc-low-diskspace-threshold", "2147483648",
             "--quiet", "--no-sentry", "--owner-pid", str(owner.pid)],
            cwd=ZEN / "Install", creationflags=subprocess.CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 30
        while not ready():
            if service.poll() is not None or time.monotonic() >= deadline:
                sys.exit("Zen did not become ready on 127.0.0.1:8558")
            time.sleep(.25)
        code = check(mode)
    try:
        service.wait(timeout=12)
    except subprocess.TimeoutExpired:
        print("Zen is still in use, leaving it running")
    return code


if __name__ == "__main__":
    sys.exit(run(sys.argv[1].lower()))

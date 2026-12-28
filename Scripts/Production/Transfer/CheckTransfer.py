"""GTX receipt. Set SFV_TRANSFER_ENV and SFV_TRANSFER_SEALED (an Export56 Sealed folder).

Run Export56, Readback56 and CheckPassage56 with both seal flags in the separate
RTX checkout first. This launcher never executes scripts from the source checkout.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROJECT = ROOT / "SignalFromTheVoid.uproject"
MASTER_SHA256 = "23ca4064725623c7de1b3d4fa2f985ecfaadf222aeecb3adaff2c676d21af748"
POST = ("SM_Fabric", "SM_Returns", "SM_Portals", "SM_Sash", "SM_Windows")


def git(folder, *arguments):
    return subprocess.check_output(["git", *arguments], cwd=folder, text=True, encoding="utf-8").strip()


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sealed_receipt(source, sealed):
    require(sealed.parent == source / "Saved/Post56", "Use an Export56 folder directly under Saved/Post56")
    manifest = sealed / "Source.json"
    require(manifest.is_file() and manifest.resolve() == manifest, "Missing or redirected Source.json")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    require(data.get("windowCollision") == data.get("sideDoorCollision") == "frame",
            "Re-export with --seal-windows --seal-doors")
    require(data.get("blendSHA256") == MASTER_SHA256, "Unknown Post01 master")
    checkpoint = source / "ArtSource/Production/Checkpoint"
    master = json.loads((checkpoint / "Post01.json").read_text(encoding="utf-8"))["meshes"]
    expected = {key: {k: master[key][k] for k in ("at", "tri", "hulls", "slots")} for key in POST}
    require(data.get("meshes") == expected, "Sealed assemblies do not match Post01")
    hashes = {"Source.json": digest(manifest)}
    for key in POST:
        fbx = sealed / "FBX" / (key + ".fbx")
        require(fbx.resolve() == fbx and fbx.is_file() and fbx.stat().st_size > 10000, f"Bad Sealed FBX: {key}")
        hashes[fbx.name] = digest(fbx)
    return hashes


def main():
    require(len(sys.argv) == 2 and PROJECT.is_file(), "Run Scripts\\UE.bat coretransfer")
    editor = Path(sys.argv[1]).with_name("UnrealEditor-Cmd.exe")
    blender = Path(os.environ.get("BLENDER_EXE", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"))
    require(editor.is_file() and blender.is_file(), "Need UE 5.6.1 and Blender 5.3.1 (BLENDER_EXE)")
    require(os.environ.get("SFV_TRANSFER_ENV"), "Set SFV_TRANSFER_ENV to the environment checkout")
    source = Path(os.environ["SFV_TRANSFER_ENV"]).resolve()
    require(source != ROOT and (source / "SignalFromTheVoid.uproject").is_file(), "Use a separate RTX checkout")
    require(os.environ.get("SFV_TRANSFER_SEALED"), "Set SFV_TRANSFER_SEALED to the verified Sealed folder")
    sealed = Path(os.environ["SFV_TRANSFER_SEALED"]).resolve()
    require(not git(source, "status", "--porcelain", "--", "ArtSource/Production"), "Modified source checkout")
    mesh = source / "ArtSource/Production/Checkpoint/Post01.blend"
    require(mesh.is_file() and digest(mesh) == MASTER_SHA256, "Get the corrected Post01.blend through Git LFS")
    hashes = sealed_receipt(source, sealed)
    run = ROOT / "Saved/GtxTransfer" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    run.mkdir(parents=True)
    print("Transfer evidence:", run, flush=True)
    env = dict(os.environ, SFV_TRANSFER_ENV=str(source), SFV_TRANSFER_SEALED=str(sealed), SFV_TRANSFER_RUN=str(run))
    tag = {"core": git(ROOT, "rev-parse", "HEAD"), "environment": git(source, "rev-parse", "HEAD"),
           "checkpoint_sha256": MASTER_SHA256, "sealed": sealed.name, "files_sha256": hashes}
    (run / "Receipt.json").write_text(json.dumps(tag, indent=2), encoding="utf-8")
    print(tag, flush=True)
    command = [blender, "--background", "--factory-startup", "--disable-autoexec", "--threads", "1",
               "--python-exit-code", "1", "--python", HERE / "ExportCheckpoint.py"]
    with (run / "Blender.log").open("wb") as stream:
        subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=180)
    log = run / "Run.log"
    flags = [editor, PROJECT, "-run=pythonscript", f"-script={HERE / 'Probe.py'}", "-SFVTransferQA",
             f"-SFVRunId={run.name}", "-nullrhi", "-NoShaderCompile", "-nosound", "-unattended", "-nop4",
             "-NoLiveCoding", "-nosplash", f"-UserDir={run}", f"-abslog={log}"]
    if os.environ.get("SFV_ZEN_IPV4") == "attached":
        flags.append("-NoZenAutoLaunch=127.0.0.1:8558")
    out = ROOT / "Content/SFV/Production/TransferProbe" / run.name
    require(not out.exists(), "Unexpected existing transfer package")
    with (run / "Console.log").open("wb") as stream:
        code = subprocess.run(flags, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=600).returncode
    require(not out.exists() or not any(out.rglob("*")), "Transfer probe unexpectedly wrote project content")
    require(code == 0 and log.is_file(), f"Editor returned {code}. Inspect {log}")
    text = log.read_text(encoding="utf-8-sig", errors="replace")
    success = "SFV_NATIVE_TRANSFER PASS meshes=20 probes=36 rays=76 sockets=4"
    require(text.count(success) == 1 and f"-SFVRunId={run.name}" in text and "Log file closed," in text
            and "Fatal error:" not in text and "=== Handled ensure: ===" not in text, "Incomplete native import log")
    audit = json.loads((run / "Native.json").read_text(encoding="utf-8"))
    require(audit.get("passed") and len(audit["meshes"]) == 20 and len(audit["probes"]) == 36
            and len(audit["rays"]) == 76 and len(audit["sockets"]) == 4, "Incomplete receipt")
    require(sealed_receipt(source, sealed) == hashes, "Sealed input changed during import")
    require(git(source, "rev-parse", "HEAD") == tag["environment"]
            and not git(source, "status", "--porcelain", "--", "ArtSource/Production"), "Source checkout changed")
    print(success, audit["engine"])


if __name__ == "__main__":
    main()

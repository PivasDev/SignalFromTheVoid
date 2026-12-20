"""Read-only validation of source assets before cooking, using UE's bundled Python."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TYPES = {
    "L": "World", "BP": "Blueprint", "WBP": "WidgetBlueprint",
    "SM": "StaticMesh", "SK": "SkeletalMesh", "M": "Material",
    "MI": "MaterialInstanceConstant", "T": "Texture2D", "SW": "SoundWave",
    "SC": "SoundCue", "IA": "InputAction", "IMC": "InputMappingContext",
    "DA": None,  # concrete data asset class is checked by the registry
}
PACKAGE = re.compile(r"/Game/SFV/(?:[A-Za-z][A-Za-z0-9_]*/)+([A-Z]+)_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*")


def git(*args, stdin=None):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, input=stdin,
                          encoding="utf-8", stdout=subprocess.PIPE).stdout


def manifest(rows, licenses):
    packages = {}
    seen = set()
    errors = []
    if not rows or rows[0] != "Package,Class,LicenseId" or len(rows) == 1:
        return {}, ["Empty manifest or invalid header"]
    for row in rows[1:]:
        fields = row.split(",")
        if len(fields) != 3:
            errors.append("Invalid row: " + row)
            continue
        path, kind, source = fields
        match = PACKAGE.fullmatch(path)
        if not match or match[1] not in TYPES:
            errors.append("Invalid path or prefix: " + path)
            continue
        if path.lower() in seen:
            errors.append("Duplicate package: " + path)
        seen.add(path.lower())
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", kind) or kind != (TYPES[match[1]] or kind):
            errors.append("Invalid class: " + row)
        if source not in licenses:
            errors.append("Unknown license ID: " + row)
        suffix = ".umap" if match[1] == "L" else ".uasset"
        packages["Content" + path[len("/Game"):] + suffix] = source
    return packages, errors


def check_files(expected, actual, lfs):
    errors = ["Missing: " + f for f in sorted(expected.keys() - actual.keys())]
    for name, digest in sorted(actual.items()):
        if name not in expected:
            errors.append("Unregistered content: " + name)
        if name not in lfs or not digest or digest != lfs[name]:
            errors.append("Not staged in LFS, pointer only or content mismatch: " + name)
    return errors


def validate():
    docs = ROOT / "docs"
    rows = (docs / "ASSET_MANIFEST.csv").read_text(encoding="utf-8-sig").splitlines()
    registry = (docs / "ASSET_LICENSES.md").read_text(encoding="utf-8-sig")
    licenses = set(re.findall(r"^\|\s*([A-Z]+-\d+)\s*·", registry, re.MULTILINE))
    expected, errors = manifest(rows, licenses)
    files = {}
    for path in (ROOT / "Content").rglob("*"):
        if not path.is_file() or path.name == ".gitkeep":
            continue
        name = path.relative_to(ROOT).as_posix()
        if path.is_symlink() or path.suffix not in (".umap", ".uasset"):
            errors.append("Unexpected content: " + name)
            continue
        with path.open("rb") as stream:
            digest = sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
            files[name] = digest.hexdigest() if stream.tell() else None
    attrs = git("check-attr", "-z", "--stdin", "filter", stdin="".join(f + "\0" for f in files)).split("\0")
    filtered = {name for name, value in zip(attrs[::3], attrs[2::3]) if value == "lfs"}
    lfs = {name: oid for oid, name in re.findall(r"^([0-9a-f]{64}) \* (.+)$",
           git("lfs", "ls-files", "--long"), re.MULTILINE) if name in filtered}
    errors.extend(check_files(expected, files, lfs))
    for error in errors:
        print("ERROR:", error)
    print(f"SFV assets: {len(expected)} in manifest, {len(files)} on disk, {len(errors)} errors")
    return int(bool(errors))


def self_test():
    header = "Package,Class,LicenseId"
    row = "/Game/SFV/Maps/L_Lab,World,SFV-001"
    licenses = {"SFV-001"}
    valid, errors = manifest([header, row], licenses)
    file = "Content/SFV/Maps/L_Lab.umap"
    assert not errors and valid == {file: "SFV-001"}
    for bad in (row, row.replace("Lab", "lab"), row.replace("Lab", "Bad Name"),
                row.replace("World", "Texture2D"), row.replace("SFV-001", "SFV-002"),
                row.replace("/SFV/", "/Other/"), row.replace("L_", "XYZ_"), ""):
        assert manifest([header, row, bad], licenses)[1], bad
    files = {file: "content"}
    assert not check_files(valid, files, files)
    assert check_files(valid, {}, files)
    assert check_files({}, files, files)
    assert check_files(valid, files, {})
    assert check_files(valid, files, {file: "other"})
    print("SFV asset validator self-test passed")


if __name__ == "__main__":
    self_test()
    sys.exit(validate())

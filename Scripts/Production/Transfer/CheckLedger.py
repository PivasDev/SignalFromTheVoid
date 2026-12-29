"""Check committed ledger rows in a trial merge. No package, rights or J01 approval."""
import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Scripts"))
import ValidateAssets

ANCHORS = {"SFV-007": "Private/Production/Lab", "SFV-016": "docs/Production/Environment"}
POST56 = "ArtSource/Production/Checkpoint/Unreal56/"


def git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, encoding="utf-8")
    if result.returncode:
        reason = result.stderr.strip() or result.stdout.strip() or "no result"
        raise ValueError(f"git {args[0]} failed: {reason}")
    return result.stdout


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()


def registry(text, label, required=()):
    rows = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.lstrip().startswith("|"):
            continue
        cell = line.split("|")[1].strip()
        if re.fullmatch(r"ID(?:\s+.*)?|:?-{3,}:?", cell):
            continue
        key, _, description = cell.partition("·")
        key = key.strip()
        where = f"{label}:{number}"
        if not re.fullmatch(r"[A-Z]+-[0-9]+", key) or line.count("|") < 3:
            raise ValueError(f"{where} invalid ledger row: {cell}")
        if key in rows:
            raise ValueError(f"{where} duplicate {key}")
        if key in ANCHORS and description.strip().partition(" ")[0] != ANCHORS[key]:
            raise ValueError(f"{where} expected {key} for {ANCHORS[key]}")
        rows[key] = line
    for key in required:
        if key not in rows:
            raise ValueError(f"{label} missing {key}")
    return rows


def checked_packages(text, rows):
    packages, errors = ValidateAssets.manifest(text.lstrip("\ufeff").splitlines(), rows)
    if errors:
        raise ValueError("; ".join(errors))
    return packages


def manifest(text, rows):
    packages = checked_packages(text, rows)
    if "SFV-023" in packages.values():
        raise ValueError("SFV-023 is for ArtSource QA only, review game use manually")
    return len(packages)


def post56(text, rows, files):
    packages = checked_packages(text, rows)
    for path, key in packages.items():
        if key != "SFV-023" or not path.startswith("Content/SFV/Production/Chapter01/Checkpoint/"):
            raise ValueError(f"Unexpected checkpoint package or license: {path} {key}")
    diff = packages.keys() ^ files
    if diff:
        raise ValueError(f"Checkpoint inventory mismatch: {sorted(diff)}")
    return len(packages)


def native_tree(revision):
    # Compare committed blob IDs, including the LFS pointers, without checking out packages.
    entries = git("ls-tree", "-r", "-z", revision, "--", POST56 + "Packages.csv", POST56 + "Content")
    result = {}
    for entry in entries.split("\0"):
        if not entry:
            continue
        info, path = entry.split("\t", 1)
        if not info.startswith("100644 blob "):
            raise ValueError(f"Unexpected checkpoint file mode: {path}")
        result[path.removeprefix(POST56)] = info
    return result


def native_count(environment, tree, rows):
    incoming = native_tree(environment)
    if incoming != native_tree(tree):
        raise ValueError("Checkpoint files changed in trial merge")
    if not incoming and "SFV-023" not in rows:
        return 0  # Before native R03.
    if "Packages.csv" not in incoming:
        raise ValueError("Missing checkpoint Packages.csv for SFV-023")
    table = git("show", tree + ":" + POST56 + "Packages.csv")
    return post56(table, rows, incoming.keys() - {"Packages.csv"})


def compare(base, core, environment, merged):
    for key in sorted(base.keys() | core.keys() | environment.keys() | merged.keys()):
        left, right = core.get(key), environment.get(key)
        if key in base and (left is None or right is None):
            raise ValueError(f"{key} deleted in a parent, review manually")
        if left == right or right == base.get(key):
            expected = left
        elif left == base.get(key):
            expected = right
        else:
            raise ValueError(f"{key} differs between parents, review manually")
        if merged.get(key) != expected:
            raise ValueError(f"{key} missing, added or overwritten in trial merge")


def read_rows(revision, label, required=()):
    return registry(git("show", revision + ":docs/ASSET_LICENSES.md"), label, required)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", required=True)
    parser.add_argument("--environment", required=True)
    args = parser.parse_args()
    core, environment = commit(args.core), commit(args.environment)
    print(f"core={core} environment={environment}", flush=True)
    left = read_rows(core, "core", ("SFV-007",))
    right = read_rows(environment, "environment", ("SFV-016",))
    bases = git("merge-base", "--all", core, environment).splitlines()
    if len(bases) != 1:
        raise ValueError("Need one merge base, review manually")
    base = read_rows(bases[0], "base")
    tree = git("merge-tree", "--write-tree", core, environment).splitlines()[0]
    merged = read_rows(tree, "merged", ANCHORS)
    compare(base, left, right, merged)
    packages = manifest(git("show", tree + ":docs/ASSET_MANIFEST.csv"), merged)
    native = native_count(environment, tree, merged)
    print(f"tree={tree} rows(core/environment/merged)={len(left)}/{len(right)}/{len(merged)} "
          f"manifest={packages} checkpoint56={native}")
    print("Ledger preservation PASS. No package, rights or J01 approval.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(f"Ledger FAIL: {error}")

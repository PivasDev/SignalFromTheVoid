"""Run with UE Python -I -B. Fixtures never modify the Git checkout."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import CheckLedger as ledger


LAB = "| SFV-007 · Private/Production/Lab и UI | lab |"
ART = "| SFV-016 · docs/Production/Environment | concepts |"
BARE = "| SFV-020 | original |"
ENGINE = "| UE-001 · /Engine | shapes |"
HEADER = "Package,Class,LicenseId\n"
MANIFEST = HEADER + "/Game/SFV/Maps/L_Lab,World,"
POST = "/Game/SFV/Production/Chapter01/Checkpoint/"
NATIVE = HEADER + POST + "QA/L_Post56,World,SFV-023\n" + POST + "Meshes/SM_Fabric,StaticMesh,SFV-023"
FILES = {"Content/SFV/Production/Chapter01/Checkpoint/QA/L_Post56.umap",
         "Content/SFV/Production/Chapter01/Checkpoint/Meshes/SM_Fabric.uasset"}


class LedgerTest(unittest.TestCase):
    def test_formats(self):
        rows = ledger.registry("\n".join([LAB, ART, BARE, ENGINE]), "fixture")
        self.assertEqual(rows, {"SFV-007": LAB, "SFV-016": ART, "SFV-020": BARE, "UE-001": ENGINE})
        self.assertEqual(ledger.manifest(MANIFEST + "SFV-020", rows), 1)

    def test_duplicate(self):
        for row in (BARE, ENGINE):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                ledger.registry(row + "\n" + row, "fixture")

    def test_anchors(self):
        for row in (LAB, ART):
            key, description = row.split("|")[1].strip().split(" · ")
            path = description.split()[0]
            for bad in ("", row.replace(path, path + "Other"), row.replace(path, "wrong")):
                with self.assertRaisesRegex(ValueError, key):
                    ledger.registry(bad, "fixture", required=(key,))

    def test_unknown_reference(self):
        with self.assertRaisesRegex(ValueError, "SFV-999"):
            ledger.manifest(MANIFEST + "SFV-999", {"UE-001": ENGINE})

    def test_manifest_duplicates_and_wrong_classes(self):
        sample = MANIFEST + "UE-001"
        row = sample.splitlines()[1]
        for bad in (sample + "\n" + row, sample + "\n" + row.replace("Lab", "lab"),
                    sample.replace("World", "StaticMesh"), HEADER):
            with self.assertRaises(ValueError):
                ledger.manifest(bad, {"UE-001": ENGINE})

    def test_artsource_is_not_in_game(self):
        with self.assertRaisesRegex(ValueError, "SFV-023"):
            ledger.manifest(NATIVE, {"SFV-023": "native"})

    def test_native_scope(self):
        rows = {"SFV-023": "native", "UE-001": ENGINE}
        self.assertEqual(ledger.post56(NATIVE, rows, FILES), 2)
        for bad in (NATIVE.replace("SFV-023", "UE-001", 1), NATIVE.replace("World", "Texture2D"),
                    NATIVE.replace(POST, "/Game/SFV/Other/"), NATIVE + "\n" + NATIVE.splitlines()[1]):
            with self.assertRaises(ValueError):
                ledger.post56(bad, rows, FILES)
        with self.assertRaisesRegex(ValueError, "SFV-023"):
            ledger.post56(NATIVE, {}, FILES)

    def test_native_paths(self):
        for bad in (set(), FILES | {"extra.uasset"}, {p.lower() for p in FILES},
                    {p.replace(".umap", ".uasset") for p in FILES}):
            with self.assertRaises(ValueError):
                ledger.post56(NATIVE, {"SFV-023": "native"}, bad)

    def test_trial_preserves_native_blobs(self):
        packages = {name: "100644 blob abc" for name in FILES | {"Packages.csv"}}
        rows = {"SFV-023": "native"}
        with patch.object(ledger, "native_tree", return_value={}):
            self.assertEqual(ledger.native_count("old", "trial", {}), 0)
            with self.assertRaisesRegex(ValueError, "Packages.csv"):
                ledger.native_count("new", "trial", rows)
        with patch.object(ledger, "native_tree", side_effect=[packages, {**packages, "Packages.csv": "changed"}]):
            with self.assertRaisesRegex(ValueError, "changed"):
                ledger.native_count("new", "trial", rows)
        with patch.object(ledger, "native_tree", return_value=packages), patch.object(ledger, "git", return_value=NATIVE):
            self.assertEqual(ledger.native_count("new", "trial", rows), 2)

    def test_loss_or_replacement(self):
        base = {"UE-001": ENGINE}
        core = {**base, "SFV-007": LAB}
        environment = {**base, "SFV-020": BARE}
        merged = core | environment
        ledger.compare(base, core, environment, merged)
        for bad in (core, {**merged, "SFV-020": BARE + " changed"}):
            with self.assertRaisesRegex(ValueError, "SFV-020"):
                ledger.compare(base, core, environment, bad)

    def test_single_edit_and_conflict(self):
        base = {"SFV-020": BARE}
        edited = {"SFV-020": BARE + " update"}
        ledger.compare(base, base, edited, edited)
        with self.assertRaisesRegex(ValueError, "SFV-020"):
            ledger.compare(base, base, edited, base)
        with self.assertRaisesRegex(ValueError, "SFV-020"):
            ledger.compare(base, {"SFV-020": BARE + " other"}, edited, edited)
        with self.assertRaisesRegex(ValueError, "SFV-020"):
            ledger.compare(base, {}, base, {})


if __name__ == "__main__":
    unittest.main()

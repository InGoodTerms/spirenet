"""Pure stdlib tests for panel reads; no game or GPU required."""
import json
import tempfile
import unittest
from pathlib import Path

from spire.panel_exclusions import read_panel_seeds, registered_panel_seeds


class PanelExclusionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def panel(self, name, seeds):
        p = self.root / name
        p.write_text(json.dumps({"seeds": seeds}), encoding="utf-8")
        return p

    def test_canonical_union(self):
        self.panel("a.json", ["oooooooooooi", "000000000002"])
        self.panel("b.json", ["000000000001", "000000000003"])
        self.assertEqual(registered_panel_seeds(self.root, ("a.json", "b.json")),
                         {"000000000001", "000000000002", "000000000003"})

    def test_required_panel_absent(self):
        self.panel("a.json", ["000000000001"])
        with self.assertRaisesRegex(ValueError, "missing"):
            registered_panel_seeds(self.root, ("missing.json",))

    def test_required_directory_absent(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            registered_panel_seeds(self.root / "absent", ("a.json",))

    def test_legacy_optional_directory_absent(self):
        self.assertEqual(registered_panel_seeds(self.root / "absent"), set())

    def test_invalid_seed_list(self):
        for seeds in ([], None, "000000000001", [1], ["invalid"], ["00000000000?"]):
            with self.subTest(seeds=seeds):
                with self.assertRaises(ValueError):
                    read_panel_seeds(self.panel("a.json", seeds))

    def test_duplicate_alias(self):
        with self.assertRaisesRegex(ValueError, "duplicate canonical"):
            read_panel_seeds(self.panel("a.json", ["000000000001", "OOOOOOOOOOOI"]))

    def test_invalid_json_not_silently_skipped(self):
        self.panel("a.json", ["000000000001"])
        (self.root / "broken.json").write_text("{", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "cannot read"):
            registered_panel_seeds(self.root)

    def test_duplicate_json_keys(self):
        p = self.root / "a.json"
        p.write_text('{"seeds":["000000000001"],"seeds":["000000000002"]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "cannot read"):
            read_panel_seeds(p)

    def test_missing_external_file(self):
        with self.assertRaisesRegex(ValueError, "cannot read"):
            read_panel_seeds(self.root / "missing.json")

    def test_required_names_never_paths(self):
        for name in ("../a.json", "/a.json", "a/b.json", "a\\b.json", "a"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "filename"):
                    registered_panel_seeds(self.root, (name,))

    def test_duplicate_required_names(self):
        with self.assertRaisesRegex(ValueError, "duplicate required"):
            registered_panel_seeds(self.root, ("a.json", "a.json"))

    def test_dangling_panel_symlink(self):
        (self.root / "a.json").symlink_to(self.root / "missing")
        with self.assertRaisesRegex(ValueError, "cannot read"):
            registered_panel_seeds(self.root, ("a.json",))


if __name__ == "__main__":
    unittest.main()

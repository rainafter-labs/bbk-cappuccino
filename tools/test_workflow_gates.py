import unittest

from tools.check_pr_hygiene import find_forbidden_tracked_paths
from tools.check_vm_exclusive import evaluate_vm_exclusivity


class WorkflowGatesTests(unittest.TestCase):
    def test_blocks_forbidden_artifacts_and_local_overrides(self) -> None:
        paths = [
            "README.md",
            "desktop/upstreams.local.toml",
            "emulator/roms/i518.rom",
            "dist/bbk.AppImage",
            "vm/disk.qcow2",
            "tools/workspace.py",
        ]
        violations = find_forbidden_tracked_paths(paths)
        self.assertEqual(
            [v[0] for v in violations],
            [
                "desktop/upstreams.local.toml",
                "emulator/roms/i518.rom",
                "dist/bbk.AppImage",
                "vm/disk.qcow2",
            ],
        )

    def test_vm_exclusivity_blocks_peer_running_and_allows_clean_target(self) -> None:
        self.assertEqual(evaluate_vm_exclusivity("mac26", {"mac26": False, "win11": False}), [])
        self.assertEqual(evaluate_vm_exclusivity("mac26", {"mac26": True, "win11": False}), [])
        errs = evaluate_vm_exclusivity("mac26", {"mac26": False, "win11": True})
        self.assertEqual(len(errs), 1)
        self.assertIn("win11", errs[0])

        errs_win = evaluate_vm_exclusivity("win11", {"mac26": True, "win11": False})
        self.assertEqual(len(errs_win), 1)
        self.assertIn("mac26", errs_win[0])


if __name__ == "__main__":
    unittest.main()

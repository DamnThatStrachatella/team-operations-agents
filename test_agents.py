import tempfile
import unittest
from pathlib import Path

from agents import BASE, TICKETS, audit, consultant, failures, prepare, release


class RepairTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.live = self.root / "report.py"
        self.src = BASE.replace(*TICKETS["FIX-042"])
        self.live.write_text(self.src, encoding="utf8")
        self.patch, self.key = prepare(self.src, "FIX-042")

    def test_unknown(self):
        self.assertIn("unknown", consultant(False, True, 3, []))
        self.assertIn("0 distinct", consultant(True, True, 3, []))

    def test_access(self):
        self.assertIn("restricted", consultant(True, False, 2, [1]))
        self.assertIn("restricted", consultant(False, False, 2, [1]))

    def test_repair(self):
        for ticket, change in TICKETS.items():
            with self.subTest(ticket=ticket):
                broken = BASE.replace(*change)
                self.assertEqual(len(failures(broken)), 1)
                patch, key = prepare(broken, ticket)
                self.assertTrue(audit(patch))
                self.live.write_text(broken, encoding="utf8")
                self.assertEqual(release(self.root, ticket, broken, key), "verified")
                self.assertEqual(self.live.read_text(), patch)

    def test_clean(self):
        self.assertIsNone(prepare(BASE, "clean"))

    def test_unknown_bug(self):
        self.assertIsNone(prepare(BASE.replace("14", "12"), "unknown"))

    def test_review_catches_uncovered_bug(self):
        src = BASE.replace("day < 1", "day < 0")
        self.assertFalse(failures(src))
        self.assertFalse(audit(src))

    def test_wrong_approval(self):
        self.assertEqual(release(self.root, "FIX-042", self.src, "x"), "approval required")
        self.assertEqual(self.live.read_text(), self.src)

    def test_stale(self):
        self.live.write_text(BASE)
        self.assertEqual(release(self.root, "FIX-042", self.src, self.key), "context changed")
        self.assertEqual(self.live.read_text(), BASE)

    def test_rollback(self):
        for smoke in (lambda _: False, lambda _: 1 / 0):
            self.assertEqual(release(self.root, "FIX-042", self.src, self.key, smoke),
                             "rolled back")
            self.assertEqual(self.live.read_text(), self.src)

    def test_replay(self):
        release(self.root, "FIX-042", self.src, self.key)
        self.assertEqual(release(self.root, "FIX-042", self.src, self.key), "context changed")

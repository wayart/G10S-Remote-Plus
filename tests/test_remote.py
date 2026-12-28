import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from remote import Remote, validate


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r = Remote(Path(tmp.name) / "remote.json")

    def test_profile(self):
        self.r.save("日常", "back", None, "keys", "Ctrl+Shift+Z")
        calls = []
        self.r.run("hid:548", lambda *e: calls.extend(e))
        self.assertEqual(calls, [(17,False),(16,False),(90,False),(90,True),(16,True),(17,True)])
        self.r.save("影音")
        self.assertEqual(self.r.action("back")[0], "none")
        self.r.save("日常", reset=True)
        self.assertEqual(Remote(self.r.path).action("back")[0], "none")

    def test_learn(self):
        self.r.save("日常", "ok", "mouse:1")
        self.assertEqual(Remote(self.r.path).resolve("mouse:1"), "ok")
        self.assertIsNone(self.r.resolve("key:13"))
        for bad in ["hid:207", "mouse:1", "key:0"]:
            with self.assertRaises(ValueError):
                self.r.save("日常", "back", bad)
        self.assertIsNone(self.r.resolve("hid:207"))

    def test_shared_back(self):
        self.r.path.write_text('{"profile":"日常","codes":{"home":"hid:547"},'
                               '"actions":{"日常":{"home":["keys","A"],"back":["keys","B"]}}}', encoding="utf8")
        r = Remote(self.r.path)
        self.assertEqual(r.action("back"), ["keys", "B"])
        for code in ("hid:547", "hid:548"):
            self.assertEqual(r.resolve(code), "back")

    def test_invalid(self):
        for kind, value in [("keys","Ctrl+Ctrl+A"),("keys","Win"),("url","file:///x"),
                            ("path","missing"),("cmd","echo test")]:
            with self.assertRaises(ValueError):
                validate(kind, value)

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from profiles import PRESETS, export_profile, read_profile, merge
from remote import Remote


class Profiles(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = Path(d.name)
        (root / "data").mkdir()
        self.r = Remote(root/"data"/"remote.json")
        self.out = root/"share.json"

    def test_roundtrip(self):
        for profile, keys in PRESETS.items():
            self.r.save(profile,"del","key:46","url","https://example.org/private")
            merge(self.r,keys)
            export_profile(self.r,self.out)
            self.assertEqual(read_profile(self.out),keys)
            self.assertNotIn("private",self.out.read_text())
            self.assertEqual(Remote(self.r.path).action("del")[0],"url")

    def test_reject(self):
        self.r.save("演示")
        before = self.r.path.read_bytes()
        for data in ({"menu":"not-a-key"},{"menu":["path","bad"]},{"voice":"Alt+F4"}):
            with self.assertRaises(ValueError):
                merge(self.r,data)
        self.assertEqual(before,self.r.path.read_bytes())
        self.out.write_text('{"format":"G10S-keys-v1","keys":{"menu":"F5"},"extra":1}')
        with self.assertRaises(ValueError):
            read_profile(self.out)

import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from receiver import Router, decode


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.replace = {"hid:548","key:38","mouse:1"}
        def action(code):
            if code in self.replace:
                self.events.append(code)
                return True
        self.r = Router(action, lambda *e:self.events.append(e), lambda *m:self.events.append(m))

    def test_one_action(self):
        for i in range(2):
            self.r.report(3, bytes([2,36,2]))
        self.replace.clear()
        self.r.report(3, bytes([2,0,0]))
        self.assertEqual(self.events, ["hid:548"])

    def test_keyboard(self):
        self.r.report(2, bytes([0,0,82,81,0,0,0,0]))
        self.r.release(2)
        self.assertEqual(self.events, ["key:38", ("key:40",True), ("key:40",False)])

    def test_motion(self):
        self.r.report(3, bytes([1,3,255,2,0,0]))
        self.r.report(3, bytes([1,0,0,0,0,0]))
        self.assertEqual(self.events, [(-1,2,0,0),"mouse:1",("mouse:4",True),("mouse:4",False)])

    def test_unknown(self):
        self.assertIsNone(decode(0, bytes(8)))
        self.assertIsNone(decode(3, bytes([8,1,2])))
        self.assertEqual(decode(3, bytes([2,207,0]))[1], ("hid:207",))

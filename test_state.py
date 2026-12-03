import unittest
from state import Workspace

class WorkspaceTests(unittest.TestCase):
    def test_independent_and_one_shot(self):
        a,b=Workspace(),Workspace()
        a.add(1,'horizontal'); a.add(2,'horizontal'); b.add(3,'horizontal')
        before=a.tree.rectangles((0,0,100,100),0)
        a.arm('vertical',2); a.last_focus=1
        self.assertEqual(before,a.tree.rectangles((0,0,100,100),0))
        b.add(4,'horizontal'); self.assertEqual(a.pending,'vertical')
        a.add(5,'horizontal'); self.assertEqual(a.tree.second.axis,'vertical'); self.assertIsNone(a.pending)
        self.assertEqual(a.tree.rectangles((0,0,100,100),0)[1],before[1])
        a.add(6,'horizontal'); self.assertEqual(a.tree.second.second.axis,'horizontal')

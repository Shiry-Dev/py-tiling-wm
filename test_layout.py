import unittest
from layout import Node, neighbor
class LayoutTest(unittest.TestCase):
    def test_tree(self):
        n=Node(1); n.insert(1,2,'horizontal'); n.insert(2,3,'vertical')
        r=n.rectangles((0,0,1000,800),10)
        self.assertEqual(r,{1:(0,0,495,800),2:(505,0,495,395),3:(505,405,495,395)})
        self.assertEqual(neighbor(r,2,'down'),3)
        self.assertTrue(n.resize(2,'vertical',.1))
        self.assertGreater(n.rectangles((0,0,1000,800),10)[2][3],395)
        n=n.remove(2); self.assertEqual(set(n.rectangles((0,0,1000,800),10)),{1,3})
    def test_single(self): self.assertIsNone(Node(1).remove(1))
if __name__=='__main__': unittest.main()

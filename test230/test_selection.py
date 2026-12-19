import unittest
from selection import Selection

class SelectionTests(unittest.TestCase):
    def test_rectangle_handles_and_move(self):
        s=Selection("rectangle",[(1,2),(11,12)])
        self.assertEqual(len(s.handles()),4)
        s.drag_handle(0,0,0)
        self.assertEqual(s.bounds(),(0,0,11,12))
        s.move(2,3)
        self.assertEqual(s.bounds(),(2,3,13,15))
    def test_ellipse(self):
        s=Selection("ellipse",[(0,0),(10,10)])
        self.assertTrue(s.contains(5,5))
        self.assertFalse(s.contains(0,0))
    def test_polygon_edit(self):
        s=Selection("polygon",[(0,0),(10,0),(0,10)])
        self.assertTrue(s.contains(2,2))
        self.assertFalse(s.contains(9,9))
        s.drag_handle(1,20,0)
        self.assertTrue(s.contains(9,2))
    def test_lasso_alpha(self):
        s=Selection("lasso",[(0,0),(4,0),(4,4),(0,4)])
        self.assertEqual(s.rgba_mask(6,6)[0],255)
        self.assertEqual(s.rgba_mask(6,6)[5],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):Selection("circle",[(0,0),(1,1)])
        with self.assertRaises(ValueError):Selection("polygon",[(0,0),(1,1)])
if __name__=="__main__":unittest.main()

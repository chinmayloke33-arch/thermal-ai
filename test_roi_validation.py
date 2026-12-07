import unittest
import numpy as np
from roi_validation import inspect_roi
class ROI(unittest.TestCase):
    def test_low_coverage(self):
        a=np.full((10,10),np.nan); a[:3]=42
        r=inspect_roi(a,(0,0,10,10)); self.assertEqual(r['status'],'low coverage'); self.assertEqual(r['value'],42); self.assertEqual(r['coverage'],.3)
    def test_full(self):
        self.assertEqual(inspect_roi(np.ones((10,10)),(0,0,10,10))['status'],'screening')
    def test_invalid(self):
        a=np.full((10,10),np.inf); a[0,:9]=40
        self.assertIsNone(inspect_roi(a,(0,0,10,10))['value'])
    def test_outside(self):
        self.assertEqual(inspect_roi(np.ones((10,10)),(-20,-20,-5,-5))['total'],0)
    def test_reversed(self):
        self.assertEqual(inspect_roi(np.ones((10,10)),(10,10,0,0))['valid'],100)
    def test_boundary(self):
        a=np.ones((10,10)); a[:2]=np.nan
        self.assertEqual(inspect_roi(a,(0,0,10,10))['status'],'screening')

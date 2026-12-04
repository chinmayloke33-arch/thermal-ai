import unittest
import numpy as np
from thermal_core import pixel_temperature_map, delta_from_values, _normalise_token, analyze_with_manual_bar
from PIL import Image
class Tests(unittest.TestCase):
 def test_palette_endpoints_and_mask(self):
  pal=np.array([[255,0,0],[0,255,0],[0,0,255]],dtype=np.uint8)
  rgb=np.tile(pal,(12,4,1))
  t=pixel_temperature_map(rgb,pal,20,60,(9,0,11,11),(0,0,5,12))
  np.testing.assert_allclose(t[0,:3],[60,40,20]); self.assertTrue(np.isnan(t[:,5:]).all())
 def test_reference(self):
  self.assertEqual(delta_from_values(40,31,35)['delta'],5)
  self.assertEqual(delta_from_values(30,31,35)['delta'],-5)
 def test_ocr(self):
  self.assertIsNone(_normalise_token('227')); self.assertEqual(_normalise_token('22.7'),22.7)
 def test_invalid_manual(self):
  im=Image.new('RGB',(100,100)); self.assertIsNone(analyze_with_manual_bar(im,(90,10),(90,80),float('nan'),20))
if __name__=='__main__': unittest.main()

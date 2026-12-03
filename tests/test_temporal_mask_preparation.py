import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from prepare_long_temporal import foreground

class MaskPreparationTests(unittest.TestCase):
    def test_rectangle_keeps_exterior_empty(self):
        bg=np.zeros((1218,563,3),np.uint8);target=bg.copy();target[600:610,200:210]=255
        mask=foreground(target,bg)
        self.assertEqual(int(mask.sum()),100)
        self.assertFalse(mask[599,199])

    def test_enclosed_hole_is_filled(self):
        bg=np.zeros((1218,563,3),np.uint8);target=bg.copy();target[600:612,200:212]=255
        target[604:608,204:208]=0
        mask=foreground(target,bg)
        self.assertTrue(mask[606,206]);self.assertEqual(int(mask.sum()),144)
        self.assertFalse(mask[599,199])

    def test_diagonal_is_not_replaced_by_its_rectangle(self):
        bg=np.zeros((1218,563,3),np.uint8);target=bg.copy()
        for i in range(15):target[600+i,200+i:203+i]=255
        mask=foreground(target,bg)
        self.assertLess(int(mask.sum()),100)
        self.assertFalse(mask[600,215]);self.assertFalse(mask[614,200])

if __name__=='__main__':unittest.main()

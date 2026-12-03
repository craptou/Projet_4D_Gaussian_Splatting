import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from compare_background_densification import added_change_error

class AddedChangeTests(unittest.TestCase):
    def test_shared_background_error_cancels(self):
        empty=np.full((4,4,3),.3)
        board=np.zeros_like(empty);board[1:3,1:3]=.2
        model_error=np.full_like(empty,.1)
        error=added_change_error(empty+model_error+board,empty+model_error,
                                 empty+board,empty,np.s_[:,:])
        self.assertAlmostEqual(error,0)
        self.assertGreater(float(np.abs(model_error).mean()),0)

    def test_ghost_outside_small_mask_is_counted_in_larger_roi(self):
        empty=np.zeros((5,5,3));board=empty.copy();board[2,2]=.5
        prediction=board.copy();prediction[1,2]=.5
        self.assertEqual(added_change_error(prediction,empty,board,empty,np.s_[2:3,2:3]),0)
        self.assertGreater(added_change_error(prediction,empty,board,empty,np.s_[:,:]),0)

if __name__=='__main__':unittest.main()

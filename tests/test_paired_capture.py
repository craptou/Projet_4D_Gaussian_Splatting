import sys
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from recover_paired_capture import refine


class PairedCaptureTests(unittest.TestCase):
    def test_camera_return_does_not_join_the_intervening_following_shot(self):
        reference = np.full((692, 320), 100, dtype=np.uint8)
        frames = np.repeat(reference[None], 30, axis=0)
        frames[5:10] = 150
        with patch('recover_paired_capture.decode_gray', return_value=frames):
            passage = refine(Path('unused.mp4'), [0, 3], reference)
        self.assertAlmostEqual(passage['source_start_seconds'], 1.1)
        self.assertAlmostEqual(passage['source_end_seconds'], 2.9)
        self.assertEqual(passage['frames'], 108)

    def test_board_motion_does_not_reject_an_unchanged_background(self):
        reference = np.full((692, 320), 100, dtype=np.uint8)
        frames = np.repeat(reference[None], 30, axis=0)
        frames[:, 450:480, 130:165] = 240
        with patch('recover_paired_capture.decode_gray', return_value=frames):
            passage = refine(Path('unused.mp4'), [0, 3], reference)
        self.assertEqual(passage['frames'], 168)

    def test_unmatched_camera_is_rejected(self):
        reference = np.full((692, 320), 100, dtype=np.uint8)
        frames = np.full((30, 692, 320), 150, dtype=np.uint8)
        with patch('recover_paired_capture.decode_gray', return_value=frames):
            with self.assertRaisesRegex(ValueError, 'No stable segment'):
                refine(Path('unused.mp4'), [0, 3], reference)


if __name__ == '__main__':
    unittest.main()

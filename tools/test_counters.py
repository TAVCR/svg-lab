import unittest
import numpy as np
import cv2
from pipeline.lettering import outline, triangular_counter


class Counters(unittest.TestCase):
    def test_blurred_triangle_and_round_counter(self):
        for factor in (1, 1.25):
            mask = np.full((180, 100),255,np.uint8)
            vertices = np.array([[40,10],[61,108],[50,114],[23,114],[15,102]])
            cv2.fillPoly(mask,[(vertices*factor).astype(np.int32)],0)
            c = cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0][0]
            d = outline(c,4)
            self.assertEqual(d.count('L'),2)
            self.assertNotIn('C',d)
        mask.fill(255)
        cv2.ellipse(mask,(50,90),(22,53),0,0,360,0,-1)
        c = cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0][0]
        self.assertIsNone(triangular_counter(c,(c[:,0,:]+.5)/4-2,4))

    def test_scaled_round_cavities(self):
        from pipeline.lettering import repeated_counters
        mask=np.full((220,320),255,np.uint8)
        for x,r in [(30,36),(170,52)]:
            cv2.ellipse(mask,(x,100),(r,round(1.4*r)),0,-90,90,0,-1)
        contours=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]
        paths=repeated_counters(contours,4)
        self.assertEqual(len(paths),2)
        for d in paths.values():
            self.assertIn("C",d)
            self.assertNotIn("L",d)

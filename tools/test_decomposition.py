import unittest
from pipeline.parts import metrics, holes, np

class Checks(unittest.TestCase):
    def test_metrics(self):
        a=np.ones((20,20),bool)
        a[4:8,4:8]=False
        self.assertEqual(holes(a),1)
        self.assertEqual(metrics(a,a)['iou'],1)
        self.assertFalse(metrics(a,~a)['holes'])

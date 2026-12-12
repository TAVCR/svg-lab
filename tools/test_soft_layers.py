import unittest
import numpy as np
from pipeline.run import soft_layers

class EdgeTests(unittest.TestCase):
    def test_mixed_edge_is_not_a_third_ink(self):
        colors=np.array([[10,10,210],[210,210,10],[110,110,110]])
        labels=np.zeros((14,24),int)
        labels[:,12:]=1
        labels[:,11]=2
        labels[:3,:3]=2
        mask=np.ones_like(labels,bool)
        mask[5:7,3:5]=False
        rgb=colors[labels].astype('float32')
        # A deliberate solid one-pixel stroke must survive.
        solid=list(soft_layers(rgb,mask,labels,colors))
        self.assertEqual(solid[2][8,11],1)
        # An approximate third shade with no solid local support is a blend.
        colors[2]=[130,100,110]
        rgb[:3,:3]=colors[2]
        layers=list(soft_layers(rgb,mask,labels,colors))
        self.assertEqual(layers[2][8,11],0)
        self.assertEqual(layers[2][1,1],1)
        self.assertTrue(all(not layer[~mask].any() for layer in layers))
        self.assertAlmostEqual(layers[1][8,11],.5)

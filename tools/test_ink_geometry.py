import unittest
import numpy as np
from PIL import Image
from xml.etree import ElementTree as ET
from pipeline.run import reconcile_inks
from pipeline.lettering import outline

class TestInkGeometry(unittest.TestCase):
    def test_keep_solid_and_distinct_inks(self):
        for shade,expected in [('#2424ce','#2424ce'),('#cc3311','#cc3311'),('#0000fc','#0000ff')]:
            root=ET.fromstring(f'<svg><svg x="0" y="0" width="180" height="50"><path fill="#0000ff"/></svg><svg x="182" y="0" width="10" height="10"><path fill="{shade}"/></svg></svg>')
            reconcile_inks(root,Image.new('RGB',(200,50),shade))
            self.assertEqual(root[1][0].get('fill'),expected)

    def test_intentional_diagonal(self):
        import cv2
        a=np.zeros((320,320),np.uint8)
        cv2.fillPoly(a,[np.array([[10,10],[10,300],[300,300],[300,90],[220,10]])],255)
        c=cv2.findContours(a,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0][0]
        self.assertEqual(outline(c,4).count('L'),4)

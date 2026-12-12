import unittest
from PIL import Image
import numpy as np
from xml.etree import ElementTree as ET
from pipeline.registered import registration
from pipeline.run import render


class RegistrationVariants(unittest.TestCase):
    def test_wide_counter_requires_diagonal_leg(self):
        for leg in ('M46 49L73 80H63L37 49Z',''):
            src=ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="45" fill="none" stroke="blue" stroke-width="8"/><path fill="blue" fill-rule="evenodd" d="M30 80V20H53Q70 20 70 35T53 51H39V80Z M39 27V44H53Q61 44 61 35T53 27Z"/><path fill="blue" d="{leg or "M0 0"}"/></svg>')
            original=Image.fromarray(render(src,42,42))
            crop=original.copy()
            crop.putalpha(Image.fromarray((np.array(original)[:,:,3]>65).astype('uint8')*255))
            self.assertEqual(registration(crop,original) is not None,bool(leg))

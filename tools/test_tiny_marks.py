import unittest
from PIL import Image, ImageDraw
from pipeline.registered import tiny_registration


class TinyMarks(unittest.TestCase):
    def test_no_false_registration(self):
        for width in (9,45):
            for size in (7,10,12):
                im=Image.new('RGBA',(90,90))
                ImageDraw.Draw(im).ellipse((2,2,87,87),outline='blue',width=width)
                self.assertIsNone(tiny_registration(im.resize((size,size),Image.Resampling.LANCZOS)))

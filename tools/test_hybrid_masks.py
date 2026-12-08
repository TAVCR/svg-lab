"""Regression cases for geometry, holes, detached marks and conservative fallback."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
from benchmark_masks import report
from hybrid_masks import refine

class MaskTests(unittest.TestCase):
    def test_slanted_glyph_and_ring(self):
        im=Image.new('RGBA',(300,120),'white')
        draw=ImageDraw.Draw(im)
        draw.polygon([(20,100),(52,12),(74,12),(43,100)],fill='#19397e')
        draw.ellipse((92,18,178,100),fill='#bd1721')
        draw.ellipse((112,37,158,81),fill='white')
        draw.rectangle((214,47,234,101),fill='#19397e')
        draw.ellipse((215,22,234,40),fill='#19397e')
        boxes=[[10,5,104,106],[69,5,200,108],[187,7,249,111]]
        baseline=[dict(shape='rectangle',points=[[l/299,t/119],[r/299,b/119]]) for l,t,r,b in boxes]
        ref=[dict(shape='rectangle',points=[[l/299,0],[r/299,1]]) for l,r in [(0,80),(81,185),(186,299)]]
        with tempfile.TemporaryDirectory() as folder:
            src=Path(folder)/'logo.png';im.save(src)
            regions,quality=refine(src,baseline,boxes,3)
        old=report(baseline,im,ref); new=report(regions,im,ref)
        self.assertEqual(len(regions),3)
        self.assertGreater(new['iou'],old['iou'])
        self.assertGreater(new['boundary_f1'],.98)
        self.assertGreater(new['coverage'],.99)
        self.assertLess(new['overlap'],.01)

    def test_white_ring_preserves_hole_in_baidu_input(self):
        from app import _masked_baidu_parts
        im=Image.new('RGBA',(100,100))
        draw=ImageDraw.Draw(im)
        draw.ellipse((10,10,90,90),fill='white')
        draw.ellipse((34,34,66,66),fill=(0,0,0,0))
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);src=folder/'ring.png';im.save(src)
            [(path,box)]=_masked_baidu_parts(src,folder,[dict(shape='rectangle',points=[[0,0],[1,1]])])
            with Image.open(path) as crop:
                self.assertEqual(box,(10,10,91,91))
                self.assertEqual(crop.getpixel((52,20)),(255,255,255))
                self.assertEqual(crop.getpixel((52,52)),crop.getpixel((0,0)))

if __name__=='__main__':
    unittest.main()

import unittest
from pipeline.parts import metrics, holes, np

class Checks(unittest.TestCase):
    def test_metrics(self):
        a=np.ones((20,20),bool)
        a[4:8,4:8]=False
        self.assertEqual(holes(a),1)
        self.assertEqual(metrics(a,a)['iou'],1)
        self.assertFalse(metrics(a,~a)['holes'])

    def test_order_and_text(self):
        from PIL import Image,ImageDraw
        from pipeline.parts import decompose
        import io
        im=Image.new('RGB',(220,100),'white')
        draw=ImageDraw.Draw(im)
        draw.rectangle((20,10,180,56),fill='red')
        for x in range(20,180,14):
            draw.rectangle((x,70,x+8,80),fill='green')
        data=io.BytesIO()
        im.save(data,'PNG')
        _,parts=decompose(data)
        self.assertEqual([p['kind'] for p in parts],['primitiva','texto_fuente'])

    def test_director_retry(self):
        from pipeline.director import choose
        from PIL import Image
        from pathlib import Path
        import tempfile
        replies=iter(['{}','{"regiones":[{"id":3,"clase":"compleja","motor":"baidu","texto":null,"pista_fuente":null}]}'])
        engines=['vtracer','baidu']
        with tempfile.TemporaryDirectory() as folder:
            choose(lambda *args:next(replies),{'crop':Image.new('RGBA',(10,10))},
                   {'id':3,'attempts':[]},engines,Path(folder))
        self.assertEqual(engines[0],'baidu')

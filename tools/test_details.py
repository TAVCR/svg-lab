import tempfile
import unittest
from unittest.mock import patch,Mock
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from pipeline.details import enrich

class References(unittest.TestCase):
    def test_match_and_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            def vector(color):
                return ET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" width="20" height="20"><rect width="20" height="20" fill="{color}"/></svg>')
            root=ET.Element('svg')
            red,blue=vector('red'),vector('blue')
            root.extend([red,blue])
            parts=[dict(crop=Image.new('RGBA',(20,20),color),box=[0,0,20,20],kind='forma_plana') for color in ('red','blue')]
            reports=[dict(id=i,score=1) for i in range(2)]
            job=dict(details=[],folder=folder,cancel_requested=False,fit_options=dict(texts={}))
            for i,(size,color) in enumerate([(80,'red'),(40,'red'),(50,'green'),(20,'blue')]):
                path=folder/f'{i}.png'
                im=Image.new('RGBA',(size+10,size+10))
                im.paste(color,(5,5,size+5,size+5))
                im.save(path)
                job['details'].append((path.name,path))
            with patch('pipeline.details.run',side_effect=lambda *args:([vector('red')],[{}])):
                enrich(Mock(),'job',parts,root,reports,job)
            self.assertIs(root[1],blue)
            self.assertIsNot(root[0],red)
            self.assertEqual([n['status']=='Aplicada' for n in reports[0]['references']],[True,False,False,False])
            enrich(Mock(),'job',[parts[0]]*2,root,reports,job)
            self.assertIn('Varias',reports[0]['references'][0]['status'])

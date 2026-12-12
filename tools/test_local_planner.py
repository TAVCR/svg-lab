import unittest
import tempfile
import json
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from pipeline.planner import plan_image,group_atoms


class LocalPlan(unittest.TestCase):
    def test_disconnected_same_ink_and_mixed_styles(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'input.png'
            im=Image.new('RGBA',(180,90))
            draw=ImageDraw.Draw(im)
            for x,y in [(10,10),(65,10),(10,60),(65,60)]:
                draw.rectangle((x,y,x+12,y+16),fill='purple')
            im.save(path)
            def ask(*args):
                return json.dumps([['script',[[0,1]]],['font',[2]],['font',[3]]])
            size,parts=plan_image(path,Path(tmp),ask)
            self.assertEqual([a['role'] for a in parts],['script','font','font'])
            self.assertEqual(parts[0]['box'],[10,10,78,27])
            for reply in ['invalid','[["script",[0,0,30]]]']:
                _,parts=plan_image(path,Path(tmp),lambda *args:reply)
                self.assertEqual(sum(np.count_nonzero(np.array(a['crop'])[:,:,3]) for a in parts),4*13*17)

    def test_two_sloping_rows(self):
        atoms=[dict(box=[x,y,16,25],color=[0,50,20],multi=False)
               for x,y in [(0,12),(20,6),(40,0),(0,60),(20,54)]]
        self.assertEqual(len(group_atoms(atoms,[['script',[i]] for i in range(5)])),2)

        rows=group_atoms(atoms,[['script',[[0,1,2],[3,4]]]])
        self.assertEqual([len(g[2]) for g in rows],[3,2])

        atoms[3]['box'][1]=22
        rows=group_atoms(atoms,[['script',[[0,1,2],[3,4]]]])
        self.assertEqual([len(g[2]) for g in rows],[3,2])

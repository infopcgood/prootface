from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from prootface.display_layout import validate_display_layout,region_pixels,apply_display_layout
from prootface.demo import DemoApplication,create_demo_server,validate_panel_layout
from test_offscreen import AVAILABLE,write_fixture

HAS_NUMPY=bool(importlib.util.find_spec('numpy'))


def definition():
    return dict(schema=1,regions=[
        dict(rect=[.1,.2,.3,.6],offset=[.4,0],control='layout_nose_forward')])


class DisplayLayoutTests(unittest.TestCase):
    def test_pullback_leaves_a_gap_keeps_nose_fixed_and_survives_lip_contact(self):
        nose=definition()['regions'][0]
        mouth={**nose,'control':'layout_mouth_forward',
               'pose_offsets':{'opening':[-.15,0],'spread':[-.05,0]}}
        layout=validate_display_layout(dict(schema=2,regions=[nose,mouth]))
        nose,mouth=layout['regions']
        retracted=dict(opening=.8,spread=.4,seal=0)
        self.assertEqual(region_pixels(nose,100,100,pose=retracted)[4],40)
        self.assertEqual(region_pixels(mouth,100,100,pose=retracted)[4],26)
        self.assertEqual(region_pixels(mouth,100,100,True,pose=retracted)[4],-26)
        self.assertEqual(region_pixels(mouth,100,100,pose={**retracted,'seal':1})[4],26)
        self.assertEqual(region_pixels(mouth,100,100,pose={})[4],40)
        self.assertEqual(region_pixels(mouth,100,100,amount=0,pose=retracted)[4],0)
        with self.assertRaises(ValueError):
            region_pixels(mouth,100,100,pose={'opening':float('nan')})
        before=deepcopy(mouth)
        mouth['pose_offsets']['opening'][0]=float('nan')
        with self.assertRaises(ValueError):
            validate_display_layout(dict(schema=1,regions=[mouth]))
        self.assertEqual(before['pose_offsets']['opening'][0],-.15)
        with self.assertRaisesRegex(ValueError,'schema 2'):
            validate_display_layout(dict(schema=1,regions=[before]))

    def test_rectangle_validation_and_single_side_reflection(self):
        d=validate_display_layout(definition())
        r=d['regions'][0]
        self.assertEqual(region_pixels(r,10,10),(1,2,3,6,4,0))
        self.assertEqual(region_pixels(r,10,10,True),(7,2,9,6,-4,0))
        for bad in ({},dict(schema=1,regions=[]),
                    dict(schema=1,regions=[dict(rect=[0,0,2,1],offset=[0,0],control='layout_a')])):
            with self.assertRaises(ValueError):validate_display_layout(bad)
        with self.assertRaises(ValueError):region_pixels(r,10,10,amount=float('nan'))

    @unittest.skipUnless(HAS_NUMPY,'NumPy unavailable')
    def test_pixels_move_without_changing_hue_or_erasing_another_feature(self):
        import numpy as np
        a=np.zeros((10,20,3),np.uint8)
        a[3,1]=[7,33,255];a[3,18]=[255,10,3];a[1,4]=[0,255,0]
        result=apply_display_layout(a,validate_display_layout(definition()),{})
        self.assertEqual(result[3,5].tolist(),[7,33,255])
        self.assertEqual(result[3,14].tolist(),[255,10,3])
        self.assertFalse(result[3,1].any());self.assertFalse(result[3,18].any())
        self.assertEqual(result[1,4].tolist(),[0,255,0])
        self.assertTrue(np.array_equal(a,apply_display_layout(a,validate_display_layout(definition()),{'layout_nose_forward':0})))
        self.assertEqual(a[3,1].tolist(),[7,33,255])

    @unittest.skipUnless(AVAILABLE,'EGL renderer unavailable')
    def test_native_renderer_uses_identical_post_render_layout(self):
        from prootface.offscreen import OffscreenRenderer
        import numpy as np
        with tempfile.TemporaryDirectory() as directory:
            path=write_fixture(directory)
            with OffscreenRenderer(path,64,64) as r:original=r.render_atlas({})
            c=json.loads(path.read_text());c['display_layout']=definition();path.write_text(json.dumps(c))
            with OffscreenRenderer(path,64,64) as r:moved=r.render_atlas({})
            self.assertTrue(np.array_equal(moved,apply_display_layout(original,validate_display_layout(definition()),{})))


class DemoTests(unittest.TestCase):
    def test_replay_holds_original_pose_and_external_expression_clock_continues(self):
        from test_expressions import rig_fixture
        with tempfile.TemporaryDirectory() as root:
            app=DemoApplication(Path(root)/'profile.json',[dict(blend_open=0),dict(blend_open=1)])
            app.configure_character(rig_fixture())
            app.tick(0);self.assertEqual(app.snapshot['pose']['blend_open'],0)
            app.tick(1/24);self.assertEqual(app.snapshot['pose']['blend_open'],1)
            app.command('/api/replay',{'paused':True},now=1/24)
            app.select_expression('happy',1/24)
            app.tick(.5)
            self.assertEqual(app.snapshot['pose']['blend_open'],1)
            self.assertEqual(app.snapshot['pose']['blend_expr_happy_rest'],1)
            before=(app.mode,app.paused,app.replay_elapsed)
            with self.assertRaises(ValueError):app.command('/api/replay',{'paused':False,'frame':999},now=.5)
            self.assertEqual(before,(app.mode,app.paused,app.replay_elapsed))

    def test_visual_geometry_does_not_accept_a_wiring_map(self):
        with self.assertRaises(ValueError):validate_panel_layout(dict(schema=1,side_width=25,pixels=[]))
        panel=dict(schema=1,visual_layout_only=True,positions=[[0,0],[1,0]],frame_size=[16,16],
                   fit=dict(mm_per_pixel=1,offset_mm=[0,0]))
        self.assertEqual(validate_panel_layout(panel),panel)

    @unittest.skipUnless(AVAILABLE,'Optional fixture image dependencies unavailable')
    def test_http_demo_serves_assets_replay_and_expression_api(self):
        with tempfile.TemporaryDirectory() as root:
            app=DemoApplication(Path(root)/'profile.json',[dict(blend_open=0),dict(blend_open=1)])
            character=write_fixture(root);app.configure_character(json.loads(character.read_text()));app.tick(0)
            panel=dict(schema=1,visual_layout_only=True,positions=[[0,0]],frame_size=[16,16],
                       fit=dict(mm_per_pixel=1,offset_mm=[0,0]))
            server=create_demo_server(app,'127.0.0.1',0,character,panel)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            url=f'http://127.0.0.1:{server.server_port}'
            try:
                for path in ('/','/panel-demo.mjs','/display-layout.mjs','/api/character','/api/panel-layout','/api/demo-info','/index.html'):
                    with urllib.request.urlopen(url+path,timeout=2) as r:self.assertEqual(r.status,200)
                request=urllib.request.Request(url+'/api/replay',json.dumps({'paused':True}).encode(),{'Content-Type':'application/json'})
                with urllib.request.urlopen(request,timeout=2) as r:self.assertEqual(r.status,200)
                self.assertTrue(app.paused)
            finally:
                app.stop.set();server.shutdown();server.server_close();thread.join(2)


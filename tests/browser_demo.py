"""Chromium smoke test using original synthetic geometry only."""
import json
from pathlib import Path
import tempfile
import threading
import time

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from prootface.demo import DemoApplication,create_demo_server
from prootface.display_layout import apply_display_layout,validate_display_layout
from test_expressions import rig_fixture


def main():
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        character=rig_fixture()
        character['display_layout']=dict(schema=3,regions=[
            dict(rect=[0,0,1,1],offset=[.08,0],control='layout_mouth_forward',
                 pose_offsets={'opening':[-.03,0]},corner_drop=dict(x_range=[0,.6],amount=.1,
                    pose_weights={'expression_mouth_neutral':1,'expression_mouth_happy':1},default=1))])
        character['anatomical_left_sign']=1
        path=root/'character.json';path.write_text(json.dumps(character))
        Image.new('RGB',(2,2),(0,90,255)).save(path.with_suffix('.png'))
        panel=dict(schema=1,visual_layout_only=True,positions=[[float(x),float(y)] for y in range(12) for x in range(16)],
                   frame_size=[96,72],fit=dict(mm_per_pixel=1/6,offset_mm=[0,0]))
        app=DemoApplication(root/'profile.json',[dict(blend_open=0,opening=0),dict(blend_open=.7,opening=.7),dict(blend_open=1,opening=1)])
        app.configure_character(character)
        server=create_demo_server(app,'127.0.0.1',0,path,panel)
        def tick():
            while not app.stop.is_set():
                with app.lock:app.tick(time.monotonic())
                app.stop.wait(1/24)
        threading.Thread(target=tick,daemon=True).start()
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser=playwright.chromium.launch(headless=True,args=['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader'])
                page=browser.new_page(viewport=dict(width=1400,height=1050),device_scale_factor=2)
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(f'http://127.0.0.1:{server.server_port}',wait_until='domcontentloaded')
                page.wait_for_function('window.prootfaceDemo?.ready',timeout=30000)
                assert page.evaluate('prootfaceDemo.samples.some(s=>s.some(p=>Math.max(...p)>5))')
                page.click('#pause');page.wait_for_function('prootfaceDemo.state.replay.paused')
                frozen=page.evaluate('prootfaceDemo.state.replay.frame')
                page.wait_for_timeout(200)
                assert page.evaluate('prootfaceDemo.state.replay.frame')==frozen
                before=page.locator('#panel-left').evaluate('(c)=>c.toDataURL()')
                page.click('#before')
                page.wait_for_function('prootfaceDemo.renderers[0].lastMesh && document.querySelector("#nose").value==="0"')
                page.wait_for_timeout(100)
                after=page.locator('#panel-left').evaluate('(c)=>c.toDataURL()')
                assert before!=after,'Before/after placement did not change rendered pixels'
                page.click('#after')
                page.uncheck('#pullback')
                assert page.evaluate('prootfaceDemo.renderers.every(r=>r.displayLayout.regions.every(a=>!a.pose_offsets))')
                page.check('#pullback')
                assert page.evaluate('prootfaceDemo.renderers.every(r=>r.displayLayout.regions.some(a=>a.pose_offsets))')
                page.uncheck('#corners')
                assert page.evaluate('prootfaceDemo.renderers.every(r=>r.displayLayout.regions.every(a=>!a.corner_drop))')
                page.check('#corners')
                assert page.evaluate('prootfaceDemo.renderers.every(r=>r.displayLayout.regions.some(a=>a.corner_drop))')
                page.click('#follow-face')
                page.wait_for_function('prootfaceDemo.state.expression.follow_face')
                assert page.locator('#follow-face').get_attribute('aria-pressed') == 'true'
                page.click('[data-expression="angry"]')
                page.wait_for_function('prootfaceDemo.state.pose.blend_expr_angry_rest>.99')
                assert page.locator('#follow-face').get_attribute('aria-pressed') == 'false'
                page.click('[data-pose="round"]')
                page.wait_for_function('prootfaceDemo.state.mode==="manual"&&prootfaceDemo.state.pose.blend_round>.2')
                page.select_option('#fps','6')
                # Test actual Canvas composition against native BGR composition.
                source=np.zeros((10,20,3),np.uint8)
                source[3,1]=[7,33,255];source[3,18]=[255,10,3]
                definition=dict(schema=3,regions=[dict(rect=[.1,.2,.3,.6],offset=[.4,0],control='layout_mouth_forward',
                    pose_offsets={'opening':[-.15,0],'spread':[-.05,0]},corner_drop=dict(x_range=[0,.6],amount=.2,
                    pose_weights={'expression_mouth_neutral':1,'expression_mouth_happy':1},default=1))])
                for pose in ({},{'opening':.8,'spread':.4},{'opening':1,'spread':1,'seal':1},
                             {'expression_mouth_neutral':0,'expression_mouth_happy':0}):
                  expected=apply_display_layout(source,validate_display_layout(definition),pose)
                  for side,name in enumerate(('left','right')):
                    rgb=source[:,side*10:(side+1)*10,::-1]
                    rgba=np.concatenate((rgb,np.full((10,10,1),255,np.uint8)),axis=2)
                    result=page.evaluate("""async ({pixels,layout,side,pose})=>{
                        const {composeDisplayLayout}=await import('/display-layout.mjs');
                        const source=document.createElement('canvas'),out=document.createElement('canvas');
                        source.width=out.width=10;source.height=out.height=10;
                        source.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(pixels),10,10),0,0);
                        composeDisplayLayout(source,out,layout,pose,side);
                        return [...out.getContext('2d').getImageData(0,0,10,10).data];
                    }""",dict(pixels=rgba.ravel().tolist(),layout=definition,side=name,pose=pose))
                    rendered=np.array(result,dtype=np.uint8).reshape(10,10,4)[:,:,:3][:,:,::-1]
                    assert np.array_equal(rendered,expected[:,side*10:(side+1)*10]),name
                page.wait_for_function("prootfaceDemo.diagnostics().client.timings.both_sides?.samples>1")
                diagnostic=page.evaluate("prootfaceDemo.diagnostics()")
                assert diagnostic['max_in_flight']==1
                assert page.evaluate('prootfaceDemo.renderers.every(r=>r.canvas.width===96&&r.canvas.height===72)')
                assert page.request.get(f'http://127.0.0.1:{server.server_port}/api/performance').json()['sequence']>0
                lean=page.request.get(f'http://127.0.0.1:{server.server_port}/api/animation').json()
                assert 'pose' in lean and 'raw' not in lean and 'calibration' not in lean
                print('Browser stage timings (CI, not CM4):',json.dumps(diagnostic))
                replacement=page.evaluate('({...prootfaceDemo.state,server_instance:"restarted-test",sequence:1})')
                page.route('**/api/animation',lambda route:route.fulfill(status=200,content_type='application/json',body=json.dumps(replacement)))
                page.wait_for_function('prootfaceDemo.state.server_instance==="restarted-test"&&prootfaceDemo.state.sequence===1')
                assert not errors,errors
                browser.close()
        finally:
            app.stop.set();server.shutdown();server.server_close()
    print('Chromium demo controls, rendered placement and native/Canvas pixel parity passed.')


if __name__=='__main__':
    main()


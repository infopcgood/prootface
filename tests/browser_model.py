"""Exercise the intentionally published current model, including high-DPI clients."""
import json
from pathlib import Path
import tempfile
import threading
import time

from playwright.sync_api import sync_playwright
from prootface.demo import DemoApplication,create_demo_server
from prootface.model import Style


def main():
    assets=Path(__file__).resolve().parents[1]/'assets/current'
    with tempfile.TemporaryDirectory() as directory:
        app=DemoApplication(Path(directory)/'profile.json',json.loads((assets/'poses.json').read_text()))
        app.configure_character(json.loads((assets/'character.json').read_text()))
        app.animator.style=Style(**json.loads((assets/'style.json').read_text()))
        server=create_demo_server(app,'127.0.0.1',0,assets/'character.json',json.loads((assets/'panel-layout.json').read_text()))
        def tick():
            while not app.stop.is_set():
                started=time.monotonic()
                app.tick(started);app.stop.wait(max(.001,1/24-(time.monotonic()-started)))
        threading.Thread(target=tick,daemon=True).start()
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser=playwright.chromium.launch(headless=True,args=['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader'])
                page=browser.new_page(viewport=dict(width=1400,height=1050),device_scale_factor=2)
                errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}',wait_until='domcontentloaded')
                page.wait_for_function('window.prootfaceDemo?.ready',timeout=30000)
                for name in ('neutral','happy','angry','sad','unamused'):
                    page.click('[data-expression="'+name+'"]')
                    page.wait_for_function('(name)=>prootfaceDemo.state.expression.parts.mouth.selected===name',arg=name)
                    page.wait_for_timeout(250)
                report=page.evaluate('prootfaceDemo.diagnostics()')
                assert report['max_in_flight']==1
                assert page.evaluate('prootfaceDemo.renderers.every(r=>r.canvas.width===512&&r.canvas.height===288)')
                assert page.evaluate('prootfaceDemo.samples.every(s=>s.some(p=>Math.max(...p)>5))')
                assert not errors,errors
                print('Published model browser timings (CI, not CM4):',json.dumps(report))
                browser.close()
        finally:
            app.stop.set();server.shutdown();server.server_close()
    print('Published model, five expressions, fixed source size and latest-only requests passed.')


if __name__=='__main__':
    main()

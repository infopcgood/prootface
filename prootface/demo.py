"""Local panel demo with recorded-pose replay and optional OpenSeeFace input.

Character, recording and panel coordinates are supplied externally. Running
this module without --udp-port never binds a tracker socket or drives LEDs.
"""
import argparse
import json
import math
from pathlib import Path
import socket
import threading
import time
from urllib.parse import urlsplit

from .model import Style
from .server import Application, WEB, make_http_server
from .timing import FRAME_SECONDS


def validate_panel_layout(data):
    if (not isinstance(data,dict) or data.get('schema') != 1
            or data.get('visual_layout_only') is not True):
        raise ValueError('Expected a visual panel layout, not a physical wiring map')
    points,frame,fit = data.get('positions'),data.get('frame_size'),data.get('fit')
    if (not isinstance(points,list) or not 1 <= len(points) <= 50000
            or any(not isinstance(p,list) or len(p)!=2 or
                   any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v)
                       for v in p) for p in points)
            or len({tuple(p) for p in points}) != len(points)
            or not isinstance(frame,list) or len(frame)!=2
            or any(type(v) is not int or not 1 <= v <= 2048 for v in frame)
            or not isinstance(fit,dict)):
        raise ValueError('Invalid visual panel geometry')
    scale,offset = fit.get('mm_per_pixel'),fit.get('offset_mm')
    if (isinstance(scale,bool) or not isinstance(scale,(int,float)) or not math.isfinite(scale) or scale<=0
            or not isinstance(offset,list) or len(offset)!=2
            or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in offset)):
        raise ValueError('Invalid fixed panel placement')
    return data


class DemoApplication(Application):
    def __init__(self,profile_path,poses,face_id=0):
        super().__init__(profile_path,face_id)
        if (not isinstance(poses,list) or not poses
                or any(not isinstance(p,dict) or not p or
                       any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v)
                           for v in p.values()) for p in poses)):
            raise ValueError('Expected nonempty flat recorded poses')
        self.poses=poses
        self.mode='replay'
        self.replay_elapsed=0.
        self.replay_last=None
        self.paused=False

    def tick(self,now):
        with self.lock:
            super().tick(now)
            if self.replay_last is not None and self.mode=='replay' and not self.paused:
                self.replay_elapsed += now-self.replay_last
            self.replay_last=now
            index=int((self.replay_elapsed+1e-9)/FRAME_SECONDS)%len(self.poses)
            if self.mode=='replay':
                self.snapshot['pose']=self.expression_rig.compose(self.poses[index],self.expressions.sample(now))
                self.snapshot['label']='Recorded performance replay'
            self.snapshot['replay']=dict(frame=index,frames=len(self.poses),paused=self.paused,fps=24)

    def command(self,path,data,*,now=None):
        if not isinstance(data,dict):
            raise ValueError('Expected command object')
        with self.lock:
            if path=='/api/control' and data.get('mode')=='replay':
                if set(data)!={'mode'}:
                    raise ValueError('Replay selection accepts only mode')
                self.mode='replay'
                self.replay_elapsed=0.
                self.replay_last=None
                self.contact_pending=False
                self.paused=False
            elif path=='/api/replay':
                if not data or set(data)-{'paused','frame'}:
                    raise ValueError('Expected replay paused or frame')
                if 'paused' in data and type(data['paused']) is not bool:
                    raise ValueError('Paused must be boolean')
                frame=data.get('frame')
                if frame is not None and (type(frame) is not int or not 0 <= frame < len(self.poses)):
                    raise ValueError('Replay frame outside recording')
                if frame is not None:
                    self.replay_elapsed=frame*FRAME_SECONDS
                    self.replay_last=time.monotonic() if now is None else now
                self.paused=data.get('paused',self.paused)
            else:
                super().command(path,data,now=now)


def create_demo_server(app,host,port,character_path,panel):
    panel=validate_panel_layout(panel)
    server=make_http_server(app,host,port,character_path)
    base=server.RequestHandlerClass
    class Handler(base):
        def do_GET(self):
            path=urlsplit(self.path).path
            if path=='/':
                self.respond(200,(WEB/'panel-demo.html').read_bytes(),'text/html')
            elif path=='/api/panel-layout':
                self.respond(200,json.dumps(panel))
            elif path=='/api/demo-info':
                self.respond(200,json.dumps(dict(expressions=app.expression_rig.available,
                    recording_frames=len(app.poses),recording_fps=24,hardware_output=False)))
            else:
                super().do_GET()
    server.RequestHandlerClass=Handler
    return server


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets',type=Path,default=Path('local/panel-demo'))
    parser.add_argument('--profile',type=Path)
    parser.add_argument('--host',default='127.0.0.1')
    parser.add_argument('--port',type=int,default=8080)
    parser.add_argument('--face-id',type=int,default=0)
    parser.add_argument('--udp-port',type=int,help='Opt in to OpenSeeFace UDP; leave unset for replay only')
    parser.add_argument('--udp-host',default='127.0.0.1')
    args=parser.parse_args(argv)
    try:
        character=args.assets/'character.json'
        app=DemoApplication(args.profile or args.assets/'calibration.json',
            json.loads((args.assets/'poses.json').read_text()),args.face_id)
        app.configure_character(json.loads(character.read_text()))
        style_path=args.assets/'style.json'
        if style_path.exists():
            app.animator.style=Style(**json.loads(style_path.read_text()))
        panel=json.loads((args.assets/'panel-layout.json').read_text())
        server=create_demo_server(app,args.host,args.port,character,panel)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        parser.exit(2,f'Cannot start demo: {exc}\nIf the HTTP port is occupied, use --port 8081.\n')
    udp=None
    if args.udp_port is not None:
        try:
            udp=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            udp.bind((args.udp_host,args.udp_port));udp.settimeout(.2)
        except OSError as exc:
            if udp:udp.close()
            server.server_close()
            parser.exit(2,f'Cannot bind OpenSeeFace UDP: {exc}\nStop another receiver or choose another --udp-port.\n')
        def receive():
            while not app.stop.is_set():
                try:
                    packet,_=udp.recvfrom(65535);app.receive(packet,time.monotonic())
                except socket.timeout:
                    continue
                except OSError:
                    break
        threading.Thread(target=receive,daemon=True).start()

    def animate():
        while not app.stop.is_set():
            with app.lock:
                now=time.monotonic();app.tick(now)
            app.stop.wait(max(.001,FRAME_SECONDS-(time.monotonic()-now)))
    threading.Thread(target=animate,daemon=True).start()
    print(f'Panel demo: http://{args.host}:{server.server_address[1]}',flush=True)
    print('Recorded performance / 24 Hz controller / visual panel output only',flush=True)
    if udp:
        print(f'OpenSeeFace UDP: {args.udp_host}:{args.udp_port}; choose Live in the browser.',flush=True)
    try:
        server.serve_forever(poll_interval=.2)
    except KeyboardInterrupt:
        pass
    finally:
        app.stop.set()
        if udp:udp.close()
        server.server_close()


if __name__=='__main__':
    main()


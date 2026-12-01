"""Unpaced native renderer benchmark. Excludes ROS, browser, camera and LED I/O."""
import argparse
import json
from pathlib import Path
import time

from .expressions import ExpressionController, ExpressionRig
from .metrics import distribution, Metrics
from .model import Animator, Style, demo_controls


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    root=Path(__file__).resolve().parent.parent/'assets/current'
    parser.add_argument('--character',type=Path,default=root/'character.json')
    parser.add_argument('--style',type=Path)
    parser.add_argument('--frames',type=int,default=120)
    parser.add_argument('--warmup',type=int,default=12)
    parser.add_argument('--side-width',type=int,default=256)
    parser.add_argument('--side-height',type=int,default=144)
    parser.add_argument('--egl-platform',choices=['auto','surfaceless','default'],default='auto')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args(argv)
    if not 1<=args.frames<=10000 or not 0<=args.warmup<=1000:
        parser.error('frames must be 1..10000 and warmup 0..1000')
    from .offscreen import OffscreenRenderer
    character=json.loads(args.character.read_text())
    style_path=args.style or args.character.with_name('style.json')
    style=Style(**json.loads(style_path.read_text())) if style_path.is_file() else Style()
    animator=Animator(style);rig=ExpressionRig(character);expressions=ExpressionController(rig.available)
    controller,frames=[],[]
    with OffscreenRenderer(args.character,args.side_width,args.side_height,args.egl_platform) as renderer:
        for index in range(args.warmup+args.frames):
            if index==args.warmup:
                renderer.metrics=Metrics()
            now=index/24
            a=time.perf_counter()
            if index%24==0:
                expressions.select(rig.available[(index//24)%len(rig.available)],now)
            controls,_=demo_controls(now)
            pose=rig.compose(animator.step(controls,now),expressions.sample(now))
            b=time.perf_counter()
            renderer.render_atlas(pose)
            c=time.perf_counter()
            if index>=args.warmup:
                controller.append((b-a)*1000);frames.append((c-a)*1000)
        report=dict(workload=__doc__,graphics=renderer.info,
            side_size=[args.side_width,args.side_height],frames=args.frames,
            controller=distribution(controller),frame=distribution(frames),
            renderer=renderer.metrics.snapshot(),unpaced_fps=1000/(sum(frames)/len(frames)),
            budgets_ms={'24_fps':1000/24,'12_fps':1000/12,'6_fps':1000/6})
    text=json.dumps(report,indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text+'\n')
    print(text)


if __name__=='__main__':
    main()

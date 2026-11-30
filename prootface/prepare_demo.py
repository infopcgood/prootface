"""Prepare private demo assets for the repository's current renderer.

Reads existing private assets, writes a separate ignored working directory,
and adds a posterior-mouth correction for neutral/happy speech. No source
model or private art is downloaded or published.
"""
from copy import deepcopy
import argparse
import json
import math
from pathlib import Path
import shutil
import statistics

from .demo import validate_panel_layout
from .display_layout import validate_display_layout
from .expressions import EXPRESSIONS


def lower_mouth_corners(character,panel,rows=2.,mouth_control='layout_mouth_forward'):
    if isinstance(rows,bool) or not isinstance(rows,(int,float)) or not math.isfinite(rows) or not 0<=rows<=6:
        raise ValueError('Corner drop must be between 0 and 6 LED rows')
    panel=validate_panel_layout(panel)
    result=deepcopy(character)
    layout=validate_display_layout(result.get('display_layout'))
    if layout is None or not any(r['control']==mouth_control for r in layout['regions']):
        raise ValueError('Character needs existing mouth display-placement regions')
    active={i for name in ('open','wide','round') for i in result['targets'].get(name,{}).get('indices',[])}
    if len(active)<2:
        raise ValueError('Character needs an authored mouth basis')
    positions=result['positions'];view=result['view']
    xs=[.5-.5*(positions[3*i]/1.88*view['zoom']+view['offset'][0]) for i in active]
    rear,front=max(0.,min(xs)),min(1.,max(xs))
    pivot=rear+.65*(front-rear)
    if not 0<=rear<pivot<=1:
        raise ValueError('Mouth basis is outside the configured view')
    ys=sorted({round(p[1],4) for p in panel['positions']})
    steps=[b-a for a,b in zip(ys,ys[1:]) if b-a>1e-4]
    if not steps:
        raise ValueError('Panel needs distinct LED rows to measure corner clearance')
    row_pitch=statistics.median(steps)
    drop=rows*row_pitch/panel['fit']['mm_per_pixel']/panel['frame_size'][1]
    if drop>.25:
        raise ValueError('Requested corner drop exceeds a quarter of the view')
    profile=dict(x_range=[rear,pivot],amount=drop,
                 pose_weights={'expression_mouth_'+name:float(name in ('neutral','happy'))
                               for name in EXPRESSIONS},default=1.)
    layout['schema']=3
    for region in layout['regions']:
        if region['control']==mouth_control:
            region['corner_drop']=deepcopy(profile)
    result['display_layout']=validate_display_layout(layout)
    return result


def prepare_assets(source,output,rows=2.):
    source,output=Path(source).resolve(),Path(output).resolve()
    if source==output:
        raise ValueError('Choose a separate output directory; the source assets are preserved')
    required=('character.json','character.png','poses.json','panel-layout.json')
    missing=[name for name in required if not (source/name).is_file()]
    if missing:
        raise ValueError('Missing private demo assets: '+', '.join(missing)+
                         '. Point --assets at your existing demo assets folder.')
    character=json.loads((source/'character.json').read_text())
    panel=json.loads((source/'panel-layout.json').read_text())
    corrected=lower_mouth_corners(character,panel,rows)
    output.mkdir(parents=True,exist_ok=True)
    for name in ('character.png','poses.json','panel-layout.json','style.json'):
        if (source/name).is_file():
            shutil.copy2(source/name,output/name)
    # Replace this one field deterministically: repeated preparation never
    # stacks the corrective on top of its previous result.
    temp=output/'character.json.tmp'
    temp.write_text(json.dumps(corrected,separators=(',',':'))+'\n')
    temp.replace(output/'character.json')
    (output/'preparation.json').write_text(json.dumps(dict(
        corner_drop_LED_rows=rows,source_assets_modified=False,
        correction='neutral/happy posterior mouth only',display_layout_schema=3),indent=2)+'\n')
    return output


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets',type=Path,required=True,help='Existing private demo assets directory')
    parser.add_argument('--output',type=Path,default=Path('local/panel-demo'))
    parser.add_argument('--corner-rows',type=float,default=2.,help='Rear-corner drop in LED rows; default 2')
    args=parser.parse_args(argv)
    try:
        output=prepare_assets(args.assets,args.output,args.corner_rows)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        parser.exit(2,f'Cannot prepare demo: {exc}\n')
    print(f'Prepared private assets: {output}',flush=True)
    print(f'Run: python3 -m prootface.demo --assets \"{output}\" --port 8081',flush=True)


if __name__=='__main__':
    main()


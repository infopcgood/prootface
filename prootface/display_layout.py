"""Post-render placement of emissive regions, independent of facial deformation."""
import math
import re
from functools import lru_cache


def validate_display_layout(definition):
    if definition is None:
        return None
    if not isinstance(definition, dict) or definition.get('schema') not in (1,2,3):
        raise ValueError('Invalid display layout schema')
    regions = definition.get('regions')
    if not isinstance(regions, list) or not 1 <= len(regions) <= 16:
        raise ValueError('Display layout requires 1 to 16 regions')
    result = []
    for region in regions:
        if not isinstance(region, dict):
            raise ValueError('Invalid display region')
        rect, offset, control = region.get('rect'), region.get('offset'), region.get('control')
        if (not isinstance(rect, list) or len(rect) != 4
                or not isinstance(offset, list) or len(offset) != 2
                or any(isinstance(v, bool) or not isinstance(v, (int,float)) or not math.isfinite(v)
                       for v in rect+offset)
                or not (0 <= rect[0] < rect[2] <= 1 and 0 <= rect[1] < rect[3] <= 1)
                or any(abs(v) > 1 for v in offset)
                or not isinstance(control, str) or not re.fullmatch(r'layout_[a-z][a-z0-9_]*',control)):
            raise ValueError('Invalid display region rectangle, offset or control')
        motions = region.get('pose_offsets', {})
        if not isinstance(motions,dict) or len(motions)>16:
            raise ValueError('Invalid pose-dependent display offsets')
        if motions and definition['schema']<2:
            raise ValueError('Pose-dependent placement requires display layout schema 2')
        for channel, vector in motions.items():
            if (not isinstance(channel,str) or not re.fullmatch(r'[a-z][a-z0-9_]*',channel)
                    or not isinstance(vector,list) or len(vector)!=2
                    or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v)
                           or abs(v)>1 for v in vector)):
                raise ValueError('Invalid pose-dependent display offset')
        if any(abs(offset[k])+sum(abs(v[k]) for v in motions.values())>1 for k in range(2)):
            raise ValueError('Combined display offsets exceed one frame')
        item=dict(rect=list(rect),offset=list(offset),control=control)
        if motions:
            item['pose_offsets']={k:list(v) for k,v in motions.items()}
        corner=region.get('corner_drop')
        if corner is not None:
            if definition['schema']<3 or not isinstance(corner,dict):
                raise ValueError('Corner clearance requires display layout schema 3')
            span,amount,weights,default=(corner.get('x_range'),corner.get('amount'),
                                       corner.get('pose_weights'),corner.get('default',1.))
            if (not isinstance(span,list) or len(span)!=2
                    or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in span)
                    or not 0<=span[0]<span[1]<=1
                    or isinstance(amount,bool) or not isinstance(amount,(int,float)) or not math.isfinite(amount) or not 0<=amount<=.25
                    or isinstance(default,bool) or not isinstance(default,(int,float)) or not math.isfinite(default) or not 0<=default<=1
                    or not isinstance(weights,dict) or not weights or len(weights)>16
                    or any(not isinstance(k,str) or not re.fullmatch(r'[a-z][a-z0-9_]*',k)
                           or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1
                           for k,v in weights.items())):
                raise ValueError('Invalid corner clearance profile')
            item['corner_drop']=dict(x_range=list(span),amount=amount,pose_weights=dict(weights),default=default)
        result.append(item)
    return dict(schema=definition['schema'],regions=result)


def region_pixels(region, width, height, mirrored=False, amount=1, pose=None):
    if not math.isfinite(amount):
        raise ValueError('Non-finite display placement')
    amount = min(1.,max(0.,amount))
    x0,y0,x1,y1 = region['rect']
    dx,dy = region['offset']
    for channel, vector in region.get('pose_offsets',{}).items():
        value=(pose or {}).get(channel,0.)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
            raise ValueError('Non-finite display motion')
        value=min(1.,max(0.,value))
        dx += value*vector[0]
        dy += value*vector[1]
    if mirrored:
        x0,x1,dx = 1-x1,1-x0,-dx
    def pixel(value, extent):
        return math.floor(value*extent+.5)
    return (pixel(x0,width),pixel(y0,height),pixel(x1,width),pixel(y1,height),
            pixel(dx*amount,width),pixel(dy*amount,height))


@lru_cache(maxsize=128)
def _corner_profile(width, rear, pivot, mirrored):
    values=[]
    for x in range(width):
        canonical=width-1-x if mirrored else x
        u=(canonical+.5)/width
        t=min(1.,max(0.,(pivot-u)/(pivot-rear)))
        values.append(t*t*(3-2*t))
    return tuple(values)


def corner_column_shifts(region,width,height,mirrored=False,amount=1.,pose=None):
    """Lower the posterior columns; the anterior lip and nose stay stationary."""
    corner=region.get('corner_drop')
    if corner is None:
        return None
    pose=pose or {}
    weights=corner['pose_weights']
    strength=corner['default'] if not any(k in pose for k in weights) else 0.
    for key,gain in weights.items():
        value=pose.get(key,0.)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
            raise ValueError('Non-finite corner clearance weight')
        strength+=min(1.,max(0.,value))*gain
    if not math.isfinite(amount):
        raise ValueError('Non-finite display placement')
    magnitude=height*corner['amount']*min(1.,max(0.,amount))*min(1.,max(0.,strength))
    if magnitude<=0:
        return None
    return [math.floor(magnitude*v+.5) for v in _corner_profile(width,*corner['x_range'],mirrored)]


def apply_display_layout(atlas, definition, pose):
    """Translate original samples, erase old positions, then union emitted light.

    Layout rectangles use the first anatomical view's top-left coordinates.
    The second side reflects rectangles and offsets once. NumPy is optional
    until native pixel composition is requested. Black never covers another
    feature; the same emission-union operation is used in the browser.
    """
    import numpy as np
    if definition is None:
        return atlas
    height,total_width,channels = atlas.shape
    if total_width % 2 or channels != 3:
        raise ValueError('Expected a two-side three-channel atlas')
    width = total_width//2
    output = atlas.copy()
    for side in range(2):
        source = atlas[:,side*width:(side+1)*width]
        destination = output[:,side*width:(side+1)*width]
        regions = [(region_pixels(r,width,height,bool(side),pose.get(r['control'],1.),pose),
                    corner_column_shifts(r,width,height,bool(side),pose.get(r['control'],1.),pose))
                   for r in definition['regions']]
        for (x0,y0,x1,y1,dx,dy),_ in regions:
            destination[y0:y1,x0:x1] = 0
        for (x0,y0,x1,y1,dx,dy),columns in regions:
            if columns is not None:
                sx0,sx1=max(x0,-dx),min(x1,width-dx)
                if sx0>=sx1:
                    continue
                ys=np.arange(y0,y1)[:,None]+dy+np.asarray(columns[sx0:sx1])[None,:]
                xs=np.broadcast_to(np.arange(sx0,sx1)[None,:]+dx,ys.shape)
                valid=(ys>=0)&(ys<height)
                values=source[y0:y1,sx0:sx1][valid]
                destination[ys[valid],xs[valid]]=np.maximum(destination[ys[valid],xs[valid]],values)
                continue
            sx0,sy0 = max(x0,-dx),max(y0,-dy)
            sx1,sy1 = min(x1,width-dx),min(y1,height-dy)
            if sx0 >= sx1 or sy0 >= sy1:
                continue
            target = destination[sy0+dy:sy1+dy,sx0+dx:sx1+dx]
            np.maximum(target,source[sy0:sy1,sx0:sx1],out=target)
    return output


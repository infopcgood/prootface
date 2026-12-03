"""Post-render placement of emissive regions, independent of facial deformation."""
import math
import re
from functools import lru_cache


def _finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _number_list(value, size):
    return isinstance(value, list) and len(value) == size and all(_finite_number(v) for v in value)


def _channel_name(value):
    return isinstance(value, str) and re.fullmatch(r'[a-z][a-z0-9_]*', value) is not None


def _corner_clearance(corner, schema):
    if schema < 3 or not isinstance(corner, dict):
        raise ValueError('Corner clearance requires display layout schema 3')

    span = corner.get('x_range')
    amount = corner.get('amount')
    default = corner.get('default', 1.)
    weights = corner.get('pose_weights')
    if not (
        _number_list(span, 2) and 0 <= span[0] < span[1] <= 1
        and _finite_number(amount) and 0 <= amount <= .25
        and _finite_number(default) and 0 <= default <= 1
        and isinstance(weights, dict) and 1 <= len(weights) <= 16
        and all(_channel_name(k) and _finite_number(v) and 0 <= v <= 1 for k, v in weights.items())
    ):
        raise ValueError('Invalid corner clearance profile')
    return dict(x_range=list(span), amount=amount, pose_weights=dict(weights), default=default)


def _display_region(region, schema):
    if not isinstance(region, dict):
        raise ValueError('Invalid display region')
    rect = region.get('rect')
    offset = region.get('offset')
    control = region.get('control')
    if not (
        _number_list(rect, 4) and _number_list(offset, 2)
        and 0 <= rect[0] < rect[2] <= 1 and 0 <= rect[1] < rect[3] <= 1
        and all(abs(v) <= 1 for v in offset)
        and isinstance(control, str) and re.fullmatch(r'layout_[a-z][a-z0-9_]*', control)
    ):
        raise ValueError('Invalid display region rectangle, offset or control')

    motions = region.get('pose_offsets', {})
    if not isinstance(motions, dict) or len(motions) > 16:
        raise ValueError('Invalid pose-dependent display offsets')
    if motions and schema < 2:
        raise ValueError('Pose-dependent placement requires display layout schema 2')
    for channel, vector in motions.items():
        if not (_channel_name(channel) and _number_list(vector, 2) and all(abs(v) <= 1 for v in vector)):
            raise ValueError('Invalid pose-dependent display offset')
    for axis, base_offset in enumerate(offset):
        if abs(base_offset) + sum(abs(v[axis]) for v in motions.values()) > 1:
            raise ValueError('Combined display offsets exceed one frame')

    result = dict(rect=list(rect), offset=list(offset), control=control)
    if motions:
        result['pose_offsets'] = {k: list(v) for k, v in motions.items()}
    corner = region.get('corner_drop')
    if corner is not None:
        result['corner_drop'] = _corner_clearance(corner, schema)
    return result


def validate_display_layout(definition):
    if definition is None:
        return None
    if not isinstance(definition, dict) or definition.get('schema') not in (1, 2, 3):
        raise ValueError('Invalid display layout schema')
    regions = definition.get('regions')
    if not isinstance(regions, list) or not 1 <= len(regions) <= 16:
        raise ValueError('Display layout requires 1 to 16 regions')
    schema = definition['schema']
    return dict(schema=schema, regions=[_display_region(region, schema) for region in regions])


def region_pixels(region, width, height, mirrored=False, amount=1, pose=None):
    if not math.isfinite(amount):
        raise ValueError('Non-finite display placement')
    amount = min(1.,max(0.,amount))
    x0,y0,x1,y1 = region['rect']
    dx,dy = region['offset']
    for channel, vector in region.get('pose_offsets',{}).items():
        value=(pose or {}).get(channel,0.)
        if not _finite_number(value):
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
        if not _finite_number(value):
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


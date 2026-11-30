"""Post-render placement of emissive regions, independent of facial deformation."""
import math
import re


def validate_display_layout(definition):
    if definition is None:
        return None
    if not isinstance(definition, dict) or definition.get('schema') != 1:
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
        result.append(dict(rect=list(rect),offset=list(offset),control=control))
    return dict(schema=1,regions=result)


def region_pixels(region, width, height, mirrored=False, amount=1):
    if not math.isfinite(amount):
        raise ValueError('Non-finite display placement')
    amount = min(1.,max(0.,amount))
    x0,y0,x1,y1 = region['rect']
    dx,dy = region['offset']
    if mirrored:
        x0,x1,dx = 1-x1,1-x0,-dx
    def pixel(value, extent):
        return math.floor(value*extent+.5)
    return (pixel(x0,width),pixel(y0,height),pixel(x1,width),pixel(y1,height),
            pixel(dx*amount,width),pixel(dy*amount,height))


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
        regions = [region_pixels(r,width,height,bool(side),pose.get(r['control'],1.))
                   for r in definition['regions']]
        for x0,y0,x1,y1,dx,dy in regions:
            destination[y0:y1,x0:x1] = 0
        for x0,y0,x1,y1,dx,dy in regions:
            sx0,sy0 = max(x0,-dx),max(y0,-dy)
            sx1,sy1 = min(x1,width-dx),min(y1,height-dy)
            if sx0 >= sx1 or sy0 >= sy1:
                continue
            target = destination[sy0+dy:sy1+dy,sx0+dx:sx1+dx]
            np.maximum(target,source[sy0:sy1,sx0:sx1],out=target)
    return output


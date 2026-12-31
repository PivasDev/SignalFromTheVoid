"""Independent geometric checks on recorded camera and capsule positions."""
import math
from Path56 import gates


def crossings(samples):
    positions = [(float(row['x']), float(row['y'])) for row in samples]
    result = []
    for x, y, axis in gates('full'):
        origin = x, y
        forward, back = [], []
        for a,b in zip(positions,positions[1:]):
            if (a[axis] < origin[axis]) == (b[axis] < origin[axis]):
                continue
            t = (origin[axis]-a[axis])/(b[axis]-a[axis])
            sideways = 1-axis
            offset = a[sideways]+t*(b[sideways]-a[sideways])-origin[sideways]
            if abs(offset) > 60:
                continue  # Another door or room on the same axis.
            if abs(offset) > 26.05:
                raise ValueError(f'Jamb hit at {x},{y}, offset {offset:.3f}')
            (forward if a[axis] < b[axis] else back).append(round(offset, 3))
        if not forward or not back:
            raise ValueError(f'Incomplete round trip through {x},{y}')
        result.append(dict(door=[x,y], positive=forward, negative=back))
    return result


def line_clearance(eye, aim, projected_center=(2880.,180.)):
    direction = (aim[0]-eye[0], aim[1]-eye[1])
    length2 = sum(v*v for v in direction)
    if not length2:
        return math.dist(eye[:2], projected_center) - 34.
    t = sum((center-x)*v for center,x,v in zip(projected_center,eye,direction))/length2
    t = min(1.,max(0.,t))
    return math.dist((eye[0]+t*direction[0], eye[1]+t*direction[1]), projected_center) - 34.


def open_leaf_clearances(samples):
    # Both swing leaves open towards +X. The return slider's two leaves park
    # at Y=-600 ±93. All of these moving colliders are supplied by GTX.
    boxes = dict(gate05=(1416,1526,55,61), gate10=(3216,3326,55,61),
                 left08=(1997,2003,-723,-663), right08=(1997,2003,-537,-477))
    closest = {key:float('inf') for key in boxes}
    for row in samples:
        x, y = float(row['x']), float(row['y'])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError('Non-finite player position')
        for key,(a,b,c,d) in boxes.items():
            clearance = math.hypot(max(a-x,0.,x-b), max(c-y,0.,y-d))-34.
            if clearance < 0:
                raise ValueError(f"Open {key} clips the route at frame {row['frame']}")
            closest[key] = min(clearance, closest[key])
    return {k:round(v,3) for k,v in closest.items()}

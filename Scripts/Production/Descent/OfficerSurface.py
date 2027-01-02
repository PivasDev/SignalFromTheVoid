"""Duty Officer. Shared dyed cloth / skin / hardware atlas and weighted ring meshes."""
from math import cos, sin, tau, pi, copysign
from pathlib import Path
import struct
import zlib

import bpy
import numpy as np
from mathutils import Vector, Matrix

OUT = Path(__file__).resolve().parents[3] / 'Saved/Descent56/Officer'

# Linear diffuse values. The first four dyes match the hanging jacket in 214.
SWATCH = {
    'blue':   ((.038, .084, .095), .82, 0.),
    'edge':   ((.018, .04, .055), .87, 0.),
    'amber':  ((.397, .149, .037), .69, 0.),
    'ivory':  ((.56, .496, .338), .52, 0.),
    'trouser':((.034, .065, .082), .83, 0.),
    'rubber': ((.019, .022, .022), .69, 0.),
    'glove':  ((.08, .069, .05), .64, 0.),
    'leather':((.038, .031, .024), .44, 0.),
    'steel':  ((.42, .39, .33), .39, .94),
    'brass':  ((.49, .305, .12), .36, .86),
    'skin':   ((.373, .186, .126), .57, 0.),
    'blush':  ((.283, .091, .065), .55, 0.),
    'hair':   ((.052, .023, .012), .56, 0.),
    'cornea': ((.254, .221, .184), .26, 0.),
    'iris':   ((.028, .047, .039), .28, 0.),
    'black':  ((.007, .008, .008), .48, 0.),
}
TILE = {key: (i % 4, i // 4) for i, key in enumerate(SWATCH)}


def png(file, pixels):
    def chunk(name, body):
        return struct.pack('>I', len(body)) + name + body + struct.pack('>I', zlib.crc32(name + body))
    h, w, channels = pixels.shape
    assert channels == 3 and pixels.dtype == np.uint8
    raw = b''.join(b'\0' + row.tobytes() for row in pixels)
    file.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(raw, 3)) + chunk(b'IEND', b''))


def surfaces():
    rng = np.random.default_rng(21404)
    tile = 512
    arrays = {key: np.empty((tile*4, tile*4, 3), dtype=np.uint8) for key in ('BC', 'N', 'ORM')}
    y, x = np.mgrid[0:tile, 0:tile] * (tau / tile)
    for name, (diffuse, rough, metallic) in SWATCH.items():
        grain = rng.standard_normal(x.shape)
        bias = np.sin(12*y - 3*x) + np.cos(7*x + np.cos(9*y))
        if name in ('blue', 'edge', 'trouser', 'amber', 'ivory'):
            warp = 145*x + .37*np.sin(9*y) + .42*np.sin(17*x-5*y)
            weft = 164*y + .42*np.sin(12*x+3*y)
            twill = (.68*np.sin(warp) + .32*np.sin(weft))*(.81 + .31*np.cos(37*x+47*y))
            dye = .97 + .099*twill + .068*grain + .023*bias + .018*rng.normal(size=(1,tile))
            height = .105*twill + .031*grain
        elif name == 'hair':
            hair = np.sin(136*x + 5*np.sin(y+2*x)) + .61*np.cos(77*x + 2.4*np.cos(5*y))
            dye = .97 + .23*hair + .061*grain + .058*bias
            height = .064*hair + .022*grain
        elif metallic:
            brush = .14*rng.normal(size=(tile,1)) + .11*grain
            dye = .97 + brush + .016*bias
            height = .19*brush
        elif name in ('rubber', 'leather', 'glove'):
            nap = .43*np.sin(63*x + 2.6*np.cos(48*y)) * np.cos(89*y + 2.1*np.sin(43*x)) + .5*grain
            dye = .975 + .19*nap + .042*bias
            height = .089*nap
        else:
            dye = .978 + .042*grain + .017*bias
            height = .014*grain
        # The array origin is the upper-left corner. Its second slope points down (DirectX).
        dx = np.roll(height,1,1) - np.roll(height,-1,1)
        dy = np.roll(height,1,0) - np.roll(height,-1,0)
        normal = np.stack((dx, dy, np.ones_like(dx)), axis=2)
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        rgb = (dye[:,:,None] * np.array(diffuse)).clip(0,1)
        if name == 'skin':
            # The face has its own frontal projection. Keep the left margin
            # neutral for the throat, ears and small secondary skin patches.
            a = (x/tau-.5)*21/.834
            b = 163.2 + (.5-y/tau)*26/.834
            def spot(px,pz,rx,rz):
                return np.exp(-((abs(a)-px)/rx)**2-((b-pz)/rz)**2)
            warm = spot(4.4,159.9,2.1,1.58)+.78*spot(0,158.9,1.83,1.16)
            cool = spot(3.21,162.64,1.84,.93)+.45*spot(1.42,158.3,.52,.56)
            socket = spot(3.21,162.07,2.1,1.52) + .42*spot(3.1,161.41,2.,.44)
            lip = spot(0,155.,1.62,.39) + .4*spot(2.42,156.1,.52,.67)
            rgb *= (1-.26*cool-.20*socket-.16*lip-.14*spot(1.48,158.38,1.41,.63))[:,:,None]
            rgb *= 1 + warm[:,:,None]*np.array([.094,-.046,-.057])
            rgb *= 1 - .095*spot(4.12,160.48,1.82,.81)[:,:,None]*(grain>1.91)[:,:,None]
        srgb = np.where(rgb <= .0031308, 12.92*rgb, 1.055*rgb**(1/2.4)-.055)
        orm = np.stack((.996 + .24*np.minimum(0,height), rough + .036*grain + .012*bias,
                        np.full_like(dx, metallic)), axis=2)
        col, row = TILE[name]
        for key, pixels in [('BC',srgb), ('N',.5+.5*normal), ('ORM',orm)]:
            arrays[key][tile*row:tile*(row+1), tile*col:tile*(col+1)] = np.rint(255*pixels.clip(0,1))
    for key, pixels in arrays.items():
        png(OUT / ('T_Officer_' + key + '.png'), pixels)


def shade(mat):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    shader.location = (370,300)
    nodes['Material Output'].location = (740,300)
    def node(kind, x, y):
        obj = nodes.new('ShaderNode'+kind)
        obj.location = (x,y)
        return obj
    maps = {}
    for i, key in enumerate(('BC','ORM','N')):
        im = bpy.data.images.load(str(OUT / ('T_Officer_' + key + '.png')))
        im.colorspace_settings.name = 'sRGB' if key == 'BC' else 'Non-Color'
        src = node('TexImage', -935, 550-i*350)
        src.image = im
        maps[key] = src.outputs['Color']
    link(maps['BC'], shader.inputs['Base Color'])
    orm = node('SeparateColor',-510,200)
    link(maps['ORM'], orm.inputs[0])
    link(orm.outputs[1],shader.inputs['Roughness'])
    link(orm.outputs[2],shader.inputs['Metallic'])
    spl = node('SeparateColor',-510,-150)
    link(maps['N'], spl.inputs[0])
    flip = node('Math',-320,-380)
    flip.operation = 'SUBTRACT'
    flip.inputs[0].default_value = 1.
    link(spl.outputs[1],flip.inputs[1])
    combine = node('CombineColor',-110,-150)
    for i, p in enumerate((spl.outputs[0],flip.outputs[0],spl.outputs[2])):
        link(p,combine.inputs[i])
    normal = node('NormalMap', 90,-150)
    link(combine.outputs[0],normal.inputs['Color'])
    link(normal.outputs[0],shader.inputs['Normal'])


def power(x,p):
    return copysign(abs(x)**p, x) if abs(x)>1e-8 else 0.


def mix(one,two,alpha):
    alpha = min(1.,max(0.,alpha))
    if alpha == 0:
        return one
    if alpha == 1:
        return two
    return {one: 1-alpha, two: alpha}


def oval(center, rx, ry, n, p=1., basis=None):
    c = Vector(center)
    b = basis or Matrix.Identity(3)
    return [c + b @ Vector((rx*power(cos(tau*i/n),p),ry*power(sin(tau*i/n),p),0)) for i in range(n)]


class Form:
    """One indexed skinned mesh per LOD. All geometry is in centimetres."""
    def __init__(self,lod):
        self.low = bool(lod)
        self.verts, self.faces, self.uv, self.smooth, self.weights = [], [], [], [], []
        self.shoulder = []
        self.sole = {}
        self.parts = {}

    def n(self, high, low):
        return low if self.low else high

    def vertex(self, point, weight):
        i = len(self.verts)
        self.verts.append(Vector(point))
        if callable(weight):
            weight = weight(Vector(point))
        if isinstance(weight,str):
            weight = {weight:1.}
        assert 1 <= len(weight) <= 4 and abs(1-sum(weight.values())) < 1e-5 and min(weight.values())>0
        self.weights.append(weight)
        return i

    def triangle(self, indices, coords, color, smooth=True):
        self.faces.append(indices)
        # Repeated swatches, 42 px gutters. Different materials never share a UV island.
        col, row = TILE[color]
        if color == 'skin':
            coords = [(.035+.066*u,v) for u,v in coords]
        self.uv.extend([((col+.083+.834*u)*.25, 1-(row+.917-.834*v)*.25) for u,v in coords])
        self.smooth.append(smooth)

    def shell(self,rings,colors,weight,soft=True):
        colors = [colors]*(len(rings)-1) if isinstance(colors,str) else colors
        assert len(colors)==len(rings)-1 and len(rings)>1
        n = len(rings[0])
        last = []
        for j, points in enumerate(rings):
            assert len(points)==n
            ring = [self.vertex(p,weight) for p in points]
            if j:
                for i in range(n):
                    k = (i+1)%n
                    a,b,c,d = last[i],last[k],ring[k],ring[i]
                    u,v,U,V = i/n,(j-1)/len(colors),(i+1)/n,j/len(colors)
                    color = colors[j-1]
                    self.triangle((a,b,c),((u,v),(U,v),(U,V)),color,soft)
                    self.triangle((a,c,d),((u,v),(U,V),(u,V)),color,soft)
            if j==0 or j==len(colors):
                middle = self.vertex(sum((Vector(p) for p in points),Vector())/n, weight)
                for i in range(n):
                    a,b = (i,i+1) if j else (i+1,i)
                    uv = [(0.5+.49*cos(tau*m/n),0.5+.49*sin(tau*m/n)) for m in (a,b)]
                    self.triangle((ring[a%n],ring[b%n],middle),uv+[(.5,.5)],colors[j-1 if j else 0],False)
            last = ring

    def tube(self, points, radii, color, bone, n=None):
        pts = [Vector(v) for v in points]
        if isinstance(radii,(float,int)):
            radii = [radii]*len(pts)
        assert len(pts)==len(radii)
        rings = []
        e = (pts[1]-pts[0]).orthogonal().normalized()
        for i,p in enumerate(pts):
            direction = (pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            v = direction.cross(e).normalized()
            e = v.cross(direction).normalized()
            basis = Matrix((e,v,direction)).transposed()
            rings.append(oval(p,radii[i],radii[i],n or self.n(8,5),basis=basis))
        self.shell(rings,color,bone)

    def box(self, center, size, color, bone, radius=.18, rot=None):
        basis = rot or Matrix.Identity(3)
        w,d,h = (v*.5 for v in size)
        r = min(radius,w*.72,d*.72,h*.72)
        rings = []
        sections = [(-h,r*.34),(h,r*.34)] if self.low or not radius else [(-h,r),(-h+r,0),(h-r,0),(h,r)]
        for z, inset in sections:
            x,y = w-inset,d-inset
            b = max(.01,min(r*1.1,x*.63,y*.63))
            xy = [(x,-y+b),(x,y-b),(x-b,y),(-x+b,y),(-x,y-b),(-x,-y+b),(-x+b,-y),(x-b,-y)]
            if self.low or not radius:
                xy = [(x,-y),(x,y),(-x,y),(-x,-y)]
            rings.append([Vector(center) + basis@Vector((a,b,z)) for a,b in xy])
        self.shell(rings,color,bone,False)

    def bead(self, center, radii, color, bone, n=None, steps=None, rot=None):
        n = n or self.n(12,8)
        m = steps or self.n(7,4)
        basis = rot or Matrix.Identity(3)
        x,y,z = radii
        rings = []
        for i in range(m):
            t = pi*(.045+.91*i/(m-1)-.5)
            p = Vector(center)+basis@Vector((0,0,z*sin(t)))
            rings.append(oval(p,x*cos(t),y*cos(t),n,basis=basis))
        self.shell(rings,color,bone)

    def build(self, rig, mat):
        name = 'SK_Officer' + ('_LOD1' if self.low else '')
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        mesh.update()
        assert not mesh.validate(), name
        mesh.uv_layers.new(name='Surface').data.foreach_set('uv',np.asarray(self.uv,np.float32).reshape(-1))
        mesh.polygons.foreach_set('use_smooth',np.asarray(self.smooth,dtype=bool))
        obj = bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = rig
        obj.modifiers.new('Skin','ARMATURE').object = rig
        obj.data.materials.append(mat)
        for bone in rig.data.bones:
            obj.vertex_groups.new(name=bone.name)
        for i, weights in enumerate(self.weights):
            for key, w in weights.items():
                obj.vertex_groups[key].add([i],w,'REPLACE')
        return obj

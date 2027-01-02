"""Pattern pieces and the grip around the D-17 in its own local frame."""
from math import cos,sin,pi,tau
from mathutils import Vector as V, Matrix
from OfficerSurface import mix, oval

BONES=[('root',None,(0,0,0),(0,0,1))]
WRISTS={'L':(-8.98,-1.23,-10.51),'R':(12.51,-7.70,-10.41)}
for side,start,end in (('L',WRISTS['L'],(-7.3,.44,-3.76)),('R',WRISTS['R'],(8.86,-4.76,-4.63))):
    BONES.extend([('wrist_'+side,'root',start,end),
                  ('sleeve_'+side,'wrist_'+side,start,(start[0]*1.35,start[1]-10,start[2]-7)),
                  ('grip_'+side,'wrist_'+side,end,(end[0],end[1],end[2]+2))])


BASE_BONES=tuple(BONES)


def rounded(m,path,rx,ry,col,weights,ref=(0,1,0),n=18,p=.88,fold=0.):
    """Sweep an oval with a transported frame to keep the thumb and sleeve seams straight."""
    centers=[V(pt) for pt in path]
    rings=[]
    e=V(ref)
    for i,origin in enumerate(centers):
        axis=(centers[min(i+1,len(path)-1)]-centers[max(0,i-1)]).normalized()
        v=axis.cross(e).normalized()
        e=v.cross(axis).normalized()
        assert e.length>.99
        ring=oval(origin,rx[i],ry[i],n,p,Matrix((e,v,axis)).transposed())
        if fold:
            for j,pos in enumerate(ring):
                a=tau*j/n
                pos+=(pos-origin)*fold*(sin(a*5+i)+.7*cos(a*7-i*.62))
        rings.append(ring)
    m.shell(rings,col,weights)
    return rings


def finger(m,side,kind,path,radii,tip='pad',width=1.,seam=False):
    base=kind+'_'+side
    last=kind+'Tip_'+side
    pivot=len(path)//2
    pts=[V(pt) for pt in path]
    BONES.extend([(base,'grip_'+side,pts[0],pts[pivot]),(last,base,pts[pivot],pts[-1])])
    direction=(pts[pivot+1]-pts[pivot-1]).normalized()
    def weight(p):
        return mix(base,last,.55+.58*(p-pts[pivot]).dot(direction))
    colors=['pigskin']*(len(path)-1)
    colors[pivot-1]='welt'
    colors[-3:]=[tip]*3
    rings=rounded(m,path,radii,[r*width for r in radii],colors,weight,ref=(0,0,1),n=14,p=.90)
    if seam:
        for i in (0,7):
            points=[row[i] for row in rings[1:-1]]
            m.tube(points,.044,'welt',weight,6)
            for k,(a,b) in enumerate(zip(points,points[1:])):
                if k%2==0:
                    m.tube([a.lerp(b,.21),a.lerp(b,.79)],.052,'thread',weight,5)
    m.label(base)


def support(m):
    # The palm runs up the left edge. Four fingers curl around the painted back.
    path=[WRISTS['L'],(-8.55,-.76,-9.6),(-8.08,-.32,-8.7),(-7.71,.04,-7.3),
          (-7.39,.18,-5.62),(-7.27,.41,-3.7),(-7.14,.67,-2.14),(-6.97,.94,-.63),
          (-6.77,1.3,.46),(-6.46,1.64,.97),(-6.24,2.01,1.25)]
    def hand(v):
        return mix('wrist_L','grip_L',(v.z+6.)*.29)
    rounded(m,path,[2.46,2.73,2.86,3.04,3.23,3.21,3.09,2.78,2.01,1.39,.77],
        [2.67,2.59,2.42,2.17,2.10,2.01,1.92,1.78,1.54,1.19,.96],
        ['palm','welt','palm','pigskin','pigskin','pigskin','pigskin','pigskin','welt','palm'],
        hand,n=24,p=.9,fold=.012)
    # Padded thenar patch, gusset under the thumb, and double stitched side.
    m.bead((-7.36,-1.12,-4.46),(1.89,2.28,3.69),'palm',hand,18,9,Matrix.Rotation(.1,3,'Y'))
    m.tube([(-9.45,-1.05,-8.64),(-9.33,-1.15,-7.2),(-9.18,-1.32,-5.75),
            (-9.07,-1.32,-4.1),(-8.84,-1.1,-2.32),(-8.37,-.79,-.67)],.139,'welt',hand,8)
    m.label('leftPalm')
    for j,(kind,top,length,r) in enumerate((('index',.78,7.99,1.),('middle',-1.18,8.43,1.03),
                                           ('ring',-3.18,7.91,.96),('little',-4.97,6.53,.81))):
        tip=-6.22+length
        points=[(-7.23,1.44,top-.8),(-6.96,2.55,top-.24),(-6.21,3.29,top),
                (-5.35,3.58,top+.15),(-4.21,3.71,top+.26),(-3.74,3.73,top+.28),
                (-2.82,3.68,top+.22),(tip-1.58,3.6,top+.15),(tip-.72,3.40,top+.03),
                (tip-.29,3.34,top-.07),(tip,3.37,top-.14)]
        finger(m,'L',kind,points,[x*r for x in (1.13,1.18,1.13,1.,.992,1.,.931,.872,.81,.65,.36)],'grip',.95)
    finger(m,'L','thumb',[(-7.65,-1.45,-5.1),(-7.44,-2.47,-4.07),(-7.03,-2.89,-3.06),
            (-6.71,-3.10,-2.18),(-6.24,-3.10,-1.41),(-5.91,-3.01,-.87),
            (-5.58,-2.93,-.33),(-5.09,-2.84,.25),(-4.72,-2.67,.61),
            (-4.51,-2.56,.90),(-4.41,-2.46,1.11)],
           [1.61,1.64,1.49,1.34,1.25,1.19,1.16,1.22,1.12,.91,.56],'grip',.9,True)


def operate(m):
    # The working grip is authored against the two opposing edges of the knurl.
    # The rest of the hand stays behind the tips, clear of the second display.
    path=[WRISTS['R'],(11.98,-7.11,-9.78),(11.52,-6.61,-8.91),
          (10.91,-6.04,-7.76),(10.16,-5.36,-6.47),(9.5,-4.77,-5.51),
          (8.65,-4.23,-4.52),(8.05,-3.86,-3.85),(7.67,-3.58,-3.43)]
    def hand(v):
        return mix('wrist_R','grip_R',(v.z+9.)*.23)
    rings=rounded(m,path,[2.37,2.51,2.49,2.34,2.17,2.,1.78,1.44,.95],
                  [2.89,3.32,3.67,4.02,4.2,4.11,4.08,3.61,2.79],
                  ['palm','welt','pigskin','pigskin','pigskin','palm','palm','welt'],
                  hand,n=24,p=.77,fold=.008)
    m.bead((9.12,-5.71,-5.91),(2.72,1.69,2.48),'palm',hand,18,9)
    m.tube([row[12] for row in rings],.091,'welt',hand)
    m.label('rightPalm')
    # Folded remaining three fingers are staggered in depth and length.
    for i,(name,offset,radius) in enumerate((('middle',0,1.01),('ring',1.72,.94),('little',3.31,.84))):
        x,z=8.74+.37*i,-3.22-offset
        path=[(x+1.24,-4.32,z-.52),(x+.51,-4.46,z+.06),(x-.26,-4.39,z+.37),
              (x-1.11,-4.6,z+.51),(x-1.78,-4.32,z+.31),(x-2.09,-4.16,z-.06),
              (x-1.87,-3.98,z-.57),(x-1.01,-3.85,z-.91),(x+.17,-3.85,z-1.13),
              (x+.62,-3.79,z-1.42),(x+.85,-3.76,z-1.61)]
        finger(m,'R',name,path,[radius*x for x in (1.14,1.17,1.13,1.04,1.,1.02,.92,.89,.84,.72,.44)],'palm')
    finger(m,'R','index',[(9.04,-4.1,-2.51),(7.98,-3.73,-1.62),(7.04,-3.47,-.62),
        (6.12,-3.18,.03),(5.63,-3.08,.31),(4.79,-2.99,.53),(4.17,-2.98,.52),
        (3.60,-2.90,.32),(3.10,-2.81,.01),(2.77,-2.64,-.42),(2.54,-2.61,-.77)],
        [1.32,1.27,1.12,1.03,1.04,1.02,.97,.94,.88,.729,.40],'grip',.94,True)
    finger(m,'R','thumb',[(9.78,-6.23,-6.59),(8.26,-6.34,-5.94),(6.75,-6.10,-5.18),
        (5.66,-5.83,-4.89),(4.77,-5.37,-4.72),(3.90,-4.93,-4.66),(3.01,-4.31,-4.54),
        (2.31,-3.86,-4.39),(1.92,-3.36,-4.18),(1.51,-2.86,-3.79),(1.36,-2.51,-3.53)],
        [1.84,1.83,1.68,1.51,1.34,1.23,1.26,1.19,1.03,.86,.54],'grip',.95,True)


def sleeve(m,key):
    s=-1 if key=='L' else 1
    base=V(WRISTS[key])
    axis=V((.47*s,-.62,-.69)).normalized()
    def arm(p):
        return mix('wrist_'+key,'sleeve_'+key,(p-base).dot(axis)/5.)
    sizes=[(-1.6,2.7),(-1.31,3.37),(-1.18,3.72),(-.83,3.8),(.42,3.76),
           (.61,3.8),(.84,3.96),(1.05,3.94),(1.32,3.82),(2.,3.84),(2.32,3.68),
           (2.46,3.53),(2.65,3.65),(2.94,3.63),(3.36,3.64),(3.74,4.14),(4.15,4.32),
           (4.72,4.25),(5.09,4.81),(5.64,4.9),(5.97,4.49),(6.37,4.37),(6.91,4.61),
           (8.39,4.58),(9.12,4.83),(10.03,4.94),(11.74,4.85),(12.48,4.6),
           (13.05,4.32),(13.65,4.92),(14.56,5.08),(15.01,4.74),(16.47,5.03),(18.93,5.23),
           (20.1,5.13),(22.,5.46),(25,5.61),(29,5.76)]
    colors=['palm','welt','pigskin','pigskin','welt','oil','palm','palm','palm','welt','pad',
            'knit','knit','knit','knit','knit','band','twill','twill','twill','band','band',
            'safety','reflect','safety']+['twill']*(len(sizes)-26)
    rings=rounded(m,[base+axis*d for d,_ in sizes],[r*.89 for d,r in sizes],
                  [r*1.04 for d,r in sizes],colors,arm,n=24,p=.9,fold=.02)
    # Piping and individual tacks at the folded hem. Short tab with a press stud.
    for ring in (rings[3],rings[9]):
        for i in range(24):
            p,q=ring[i],ring[(i+1)%24]
            m.tube([p.lerp(q,.12),p.lerp(q,.81)],.047,'thread',arm,5)
    normal=axis.cross(V((0.,-1.,0.))).cross(axis).normalized()
    mat=Matrix((normal.cross(axis),normal,axis)).transposed()
    center=base+axis*1.23+normal*3.59
    m.box(center,(3.84,.49,1.9),'palm',arm,.19,mat)
    m.box(center+normal*.29,(3.52,.17,1.53),'tab',arm,.077,mat)
    m.tube([center+normal*.38,center+normal*.57],.67,'gunmetal',arm,20)
    m.tube([center+normal*.56,center+normal*.68],.52,'brass',arm,20)
    m.label('sleeve_'+key)

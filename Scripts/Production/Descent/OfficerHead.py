"""Original officer portrait, including headset, facial relief and paired lids."""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Matrix, Vector

from OfficerBody import turn
from OfficerSurface import mix, oval, TILE


# (height, half width, front, back). The lower jaw ends ahead of the neck.
PROFILE = [
    (151.8,1.53,-8.60,-5.7), (152.2,2.77,-9.6,-2.61), (152.92,3.98,-10.05,.32),
    (153.67,4.78,-10.21,2.88), (154.33,5.25,-10.02,4.15), (154.95,5.56,-9.92,4.93),
    (155.55,5.77,-9.97,5.51), (156.2,5.92,-10.04,6.11), (156.8,6.13,-10.10,6.69),
    (157.4,6.33,-10.1,7.19), (158.1,6.58,-10.10,7.71), (158.46,6.73,-10.12,8.05),
    (158.8,6.86,-10.13,8.3), (159.22,7.01,-10.1,8.51), (159.7,7.17,-10.09,8.7),
    (160.25,7.31,-10.02,8.85), (160.85,7.44,-9.98,8.99), (161.47,7.53,-9.93,9.1),
    (162.1,7.58,-9.91,9.14), (162.66,7.6,-9.98,9.2), (163.21,7.6,-10.05,9.27),
    (163.82,7.57,-10.16,9.29), (164.5,7.56,-10.25,9.28), (165.32,7.55,-10.22,9.17),
    (166.19,7.54,-10.15,9.01), (167.1,7.45,-10,8.78), (168.1,7.27,-9.71,8.61),
    (169.1,7.04,-9.22,8.24), (170.1,6.61,-8.61,7.86), (171.3,5.89,-7.75,7.24),
    (172.7,4.71,-6.31,5.93), (173.73,3.4,-4.41,4.45), (174.4,1.78,-2,2.67),
    (174.71,.41,-.49,.57)
]


def profile(z):
    for a,b in zip(PROFILE, PROFILE[1:]):
        if z <= b[0]:
            f = (z-a[0])/(b[0]-a[0])
            return tuple(x+(y-x)*f for x,y in zip(a[1:],b[1:]))
    return PROFILE[-1][1:]


def relief(x,z):
    # Positive is towards the viewer. Keep the nose continuous with the
    # forehead, as the same height field positions the brows, lids and lips.
    def g(cx,cz,rx,rz):
        return exp(-((abs(x)-cx)/rx)**2-((z-cz)/rz)**2)
    return (.53*g(3.92,160.41,1.87,1.52) - .59*g(3.3,162.67,2.14,1.17)
            + .36*g(2.82,164.07,1.91,.73) + .21*g(.52,163.67,.88,1.41)
            + .96*g(0,161.26,.83,2.19) + 1.27*g(0,159.42,1.02,1.71)
            + 1.03*g(0,159.18,1.12,.64) + .96*g(1.16,158.86,.57,.6)
            - .43*g(.96,158.46,.44,.28) + .42*g(0,158.26,.41,.42)
            + .36*g(0,156.93,2.17,1.17) + .15*g(.36,157.35,.24,.68)
            + .16*g(0,155.99,1.69,.67) - .19*g(0,154.84,1.65,.53)
            + .17*g(0,153.55,1.94,.83) - .17*g(2.65,156.56,.64,.65))


def face(x,z):
    r, front, back = profile(z)
    f = sqrt(max(0.,1-(x/r)**2))
    return (front+back)*.5 - (back-front)*.5*f**.83 - relief(x,z)*min(1.,f*3)


def skin(m):
    m.shell([oval((0,y,z),rx,ry,m.n(22,12)) for z,y,rx,ry in
             [(144.2,0,6.1,5.88),(148.1,.1,5.78,5.42),(151.,-.08,5.09,5.11),
              (153.8,-.25,4.82,4.94),(156.5,-.35,5.,5.46),(159.2,-.54,5.04,5.47)]],
            'skin',lambda v:mix('neck','head',(v.z-151.2)/5.2))
    rings = []
    n = m.n(64,36)
    for j,(z,rx,front,back) in enumerate(PROFILE):
        if m.low and j in (1,4,7,9,11,15,17,20,23,26,28,31):
            continue
        ring = []
        for i in range(n):
            t = i*tau/n
            t -= .52*sin(t)
            x = rx*sin(t)
            y = face(x,z) if cos(t)>=0 else (front+back)*.5 + .5*(back-front)*cos(t+pi)
            ring.append((x,y,z))
        rings.append(ring)
    start = len(m.faces)
    m.shell(rings,'skin','head')
    col,row = TILE['skin']
    for i,tri in enumerate(m.faces[start:],start):
        if max(m.verts[k].y for k in tri) < -2:
            for j,k in enumerate(tri):
                p=m.verts[k]
                m.uv[i*3+j] = ((col+.5+.834*p.x/21)*.25,1-(row+.5-.834*(p.z-163.2)/26)*.25)


def ribbon(m, grid, color, weight):
    """A forward-facing patch, increasing in X along each row and Z up the columns."""
    ny,nx = len(grid)-1,len(grid[0])-1
    prev = None
    for j,row in enumerate(grid):
        ring = [m.vertex(p,weight) for p in row]
        if prev is not None:
            for i in range(nx):
                a,b,c,d = prev[i],prev[i+1],ring[i+1],ring[i]
                u,v,U,V = i/nx,(j-1)/ny,(i+1)/nx,j/ny
                m.triangle((a,b,c),((u,v),(U,v),(U,V)),color)
                m.triangle((a,c,d),((u,v),(U,V),(u,V)),color)
        prev = ring


def eye(m,s,side):
    lid = 'lid'+side
    cx = s*3.13
    cz = 162.46 + .035*s
    def point(dx,dz,extra=0.):
        x,z = cx+dx,cz+dz+.066*s*dx
        dome = .56*(1-(dx/1.49)**2) - .224*dz*dz
        return (x, face(x,z)-.057-dome-extra, z)
    # Almond-shaped opening, iris and pupil bounded by both lids.
    n = m.n(16,10)
    delta = [1.49*(2*i/n-1) for i in range(n+1)]
    def opening(dx):
        return max(.014,1-(dx/1.493)**2)**.76
    def globe(x,t):
        return point(x,opening(x)*t)
    ribbon(m, [[globe(x,t) for x in delta] for t in [-.392,-.21,0,.24,.53]],'cornea','head')
    for radius,color,d in [(.569,'iris',.022),(.257,'black',.041)]:
        def lens(x,v):
            half = sqrt(max(.002,radius*radius-x*x))
            low = max(-.39*opening(x),.032-half)
            top = min(.53*opening(x),.032+half)
            return point(x,.5*(low+top+v*(top-low)),d)
        count = m.n(12,8)
        ribbon(m,[[lens(radius*sin(pi*(i/count-.5)),v) for i in range(count+1)]
                  for v in [-1.,-.51,0,.51,1.]],color,'head')

    def lower(x,a):
        return point(x,-.402*opening(x)+a,.048+.26*a)
    ribbon(m,[[lower(x,a) for x in delta] for a in [-.36,-.092,0]],'skin','head')
    # The upper lid closes with its lash line, both anchored at the canthi.
    def influence(p):
        return mix('head',lid,opening(p.x-cx)*min(1,(cz+1.39-p.z)/.61))
    def upper(x,a):
        return point(x,.524*opening(x)+a,.079+.5*a-.48*a*a)
    ribbon(m,[[upper(x,a) for x in delta] for a in [0,.16,.43,.83,1.1]],'skin',influence)
    ribbon(m,[[point(x,.524*opening(x)+a,.107+.47*a) for x in delta]
              for a in (-.032,.073)],'hair',influence)
    # The brow has a soft inner rise and tapered outer tail.
    brow = []
    for dx,h,r in [(-1.85,1.58,.08),(-1.57,1.72,.23),(-.83,1.88,.27),(.12,1.99,.26),
                   (.92,2.03,.22),(1.6,1.94,.16),(2.09,1.57,.087),(2.47,1.29,.025)]:
        x = cx+s*dx
        z = cz+h+.084*s
        brow.append(((x,face(x,z)-.026,z),r))
    m.tube([p for p,r in brow],[r for p,r in brow],'hair','head',m.n(8,5))


def mouth(m):
    # A quiet, level expression. The boom obscures the right corner.
    def lip(x,v):
        falloff = max(.01,1-(x/2.39)**2)**.73
        arc = exp(-((abs(x)-.54)/.49)**2)
        seam = 156.08 + .064*arc + .083*(x/2.39)**2+.027*x
        z = seam + (.437+.108*arc if v>0 else .533)*v*falloff
        curve = .33+.12*sin(abs(v)*pi)-.39*abs(v)**2
        return (x,face(x,z)-.027-curve*falloff,z)
    n = m.n(18,10)
    for heights in ([-1,-.68,-.22,-.045],[.045,.23,.69,1]):
        ribbon(m, [[lip(2.39*(2*i/n-1),v) for i in range(n+1)] for v in heights],'blush','head')
    m.tube([lip(2.41*(2*i/n-1),0) for i in range(n+1)],.045,'hair','head',m.n(6,4))
    for s in (-1,1):
        m.bead((.94*s,face(.94,158.48)-.095,158.48),(.375,.166,.142),'blush','head',
               m.n(9,6),m.n(5,3),turn('Y',-.28*s))


def hair(m):
    # Sweep back from a shallow off-centre part and gather at the nape.
    rings=[]
    n = m.n(40,24)
    levels = m.n(12,8)
    for j in range(levels):
        v = j/(levels-1)
        ring=[]
        for i in range(n):
            t = tau*i/n
            q = cos(t)
            line = (161.48+6.85*q - .83*exp(-((sin(t)-.21)/.26)**2)*max(0.,q)
                    + .78*cos(4*t+.17) + .32*sin(t*3))
            z = line+(174.99-line)*v
            xr,yf,yb = profile(min(174.62,z-.37))
            phase = sin(t*17+2.72*v-.7*sin(t*3))+ .54*sin(t*9+4*v)
            fullness = (.67+.15*phase)*sqrt(1.05-v)
            x = (xr+fullness)*sin(t)
            y = .5*(yf+yb)-(.5*(yb-yf)+fullness)*(q if q<0 else q**.79)
            ring.append((x,y,z))
        rings.append(ring)
    m.shell(rings,'hair','head')
    m.bead((0,8.51,158.51),(5.14,3.81,4.96),'hair','head',m.n(24,14),m.n(12,7))
    m.tube([(-2.87,9.35,160.84),(-1.17,11.86,160.77),(1.15,12.12,160.47),
            (3.99,10.36,160.01)],.38,'edge','head',m.n(8,5))
    for s in (-1,1):
        m.tube([(s*6.86,-3.35,160.03),(s*7.12,-4.45,162.18),
                (s*6.91,-5.71,164.74),(s*5.61,-7.35,166.81),
                (s*3.61,-8.86,167.68),(1.31,-9.61,168.23)],
               [.064,.37,.54,.67,.61,.22],'hair','head',m.n(8,6))
    if not m.low:
        for i in range(5):
            f = i*.22
            pts = [(1.73,-9.82+f*.23,167.71+f*.62),(-.66,-10.31+.3*f,167.52+1.31*f),
                   (-2.93,-10.22+.58*f,167.02+f*1.16),(-4.84,-8.94+.56*f,166.71+f*1.28),
                   (-6.75,-6.42+.41*f,166.27+f*1.14),(-7.74,-3.72,165.44+f*1.13)]
            m.tube(pts,[.046,.18,.22,.21,.21,.11],'hair','head',6)


def headset(m):
    def band(y,width,h,z,color,n):
        rings=[]
        for i in range(n+1):
            t = pi*i/n
            c,k = cos(t),sin(t)
            basis = Matrix(((c,0,k),(0,1,0),(-k,0,c))).transposed()
            rings.append(oval((9.18*c,y,163.+z*k),h,width,m.n(10,6),.61,basis))
        m.shell(rings,color,'head')
    band(.51,1.88,.61,12.39,'rubber',m.n(26,16))
    for s in (-1,1):
        basis = turn('Y',s*pi/2)
        def cup(sections,color,n):
            rings = [oval((x*s,.09,161.12),h,w,n,.76,basis) for x,h,w in sections]
            m.shell(rings,color,'head')
        cup([(6.61,3.6,2.75),(7.22,5.15,3.91),(8.44,5.28,4.01),(9.05,4.97,3.77)],
            'leather',m.n(22,14))
        cup([(8.5,4.77,3.79),(9.03,4.95,3.91),(9.24,4.92,3.89),(9.42,4.93,3.86),
             (10.45,4.61,3.51),(11.09,4.04,3.12),(11.22,3.56,2.81)],
            ['rubber','amber','rubber','edge','edge','rubber'],m.n(22,14))
        m.box((s*9.39,.31,166.1),(1.37,2.57,4.74),'rubber','head',.28)
        m.box((s*11.28,.13,161.3),(.91,2.26,5.8),'leather','head',.21)
        m.tube([(s*9.8,.22,167.32),(s*10.4,.22,165.74),(s*11.54,.22,164.12),
                (s*11.78,.22,161.32)],.32,'steel','head',m.n(8,5))
        m.tube([(11.21*s,.17,161.42),(12.47*s,.17,161.42)],[1.16,.93],'rubber','head',m.n(14,8))
        m.tube([(12.44*s,.17,161.42),(12.56*s,.17,161.42)],.44,'brass','head',m.n(10,6))
        if not m.low:
            for i in range(4):
                m.box((s*11.16,-1.62,160.31+.55*i),(.21,1.26,.18),'black','head',0)
            m.tube([(s*9.08,.12,168.05),(s*9.47,.12,168.05)],.48,'brass','head')
    m.tube([(-10.89,-1.92,158.94),(-11.49,-3.27,158.48),(-11.16,-6.87,157.19),
            (-9.09,-9.89,156.88),(-6.07,-11.89,156.91),(-3.92,-12.56,156.94)],
           [.84,.57,.39,.39,.43,.6],'leather','head',m.n(10,6))
    rot = turn('Z',-.165)
    m.box((-2.54,-12.61,156.86),(5.67,3.24,3.95),'rubber','head',1.31,rot)
    m.box((-2.71,-14.03,156.93),(4.33,.79,2.87),'leather','head',.37,rot)
    for i in range(m.n(5,3)):
        m.box((-2.8,-14.46,155.93+i*m.n(.48,.91)),(3.25,.25,.19),'black','head',0,rot)
    m.box((-4.86,-13.75,156.92),(.42,.46,1.72),'amber','head',.07,rot)


def portrait(m):
    skin(m)
    eye(m,-1,'_r')
    eye(m,1,'_l')
    mouth(m)
    hair(m)
    headset(m)

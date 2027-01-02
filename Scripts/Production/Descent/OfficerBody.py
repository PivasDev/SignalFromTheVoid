"""Duty Officer. Cut patterns and accessories. Front is -Y, +Z is up."""
from math import sin, cos, tau, exp
from mathutils import Vector, Matrix
from OfficerSurface import mix, oval, power


def turn(axis, angle):
    return Matrix.Rotation(angle,3,axis)


def torso(m):
    def spine(p):
        z = p.z
        if z < 113:
            return mix('pelvis','spine',(z-96)/16)
        return mix('spine','chest',(z-113)/15)

    # Hem, gathered waist, chest with two rows of reflective tape, sloped shoulder seam.
    sections = [(85,18.3,12.4,1),(85.7,18.65,12.65,1),(88.5,18.7,12.6,1),(90,18.4,12.1,1),
                (94,18.3,12.1,.7),(96,18.5,12,.6),(98,17.1,11.3,.5),(101,16.9,11.5,.4),
                (104,17,11.55,.3),(105.4,18.4,12.4,.2),(107,18.3,12.2,0),(110,17,11.4,0),
                (113,17.3,11.55,-.2),(116,17.65,12.2,-.4),(119,18.05,12.5,-.4),
                (122,18.1,12.9,-.6),(125,18.3,13.2,-.6),(128,18.4,13.2,-.45),
                (129,18.6,13.1,-.35),(132.8,18.7,12.9,-.22),(133.8,18.73,12.7,-.19),
                (137.7,18.4,11.8,0),(139,18.35,11.2,0),(142.4,17.6,10.1,.2),
                (144.3,16.2,9.3,.2),(146.4,11.8,8.2,.25),(148.3,7.1,6.1,.25)]
    rings, colors, placket = [], [], []
    count = m.n(44,28)
    for z,rx,ry,cy in sections:
        ring=[]
        for i in range(count):
            t = i*tau/count
            c,s = cos(t),sin(t)
            gather = exp(-((z-108)/8)**2) + .4*exp(-((z-91)/7)**2)
            pleat = (sin(10*t+.11*z)+.61*cos(15*t-.115*z))*(.29+gather*.26)*(.36+.67*abs(c))
            fold = gather * cos(.91*z+2.7*c+1.6*sin(3*t))*.57
            x = power(c,.83)*(rx+pleat+fold)
            y = cy+power(s,.78)*(ry+pleat+fold)
            h = z + (.21*sin(4*t+.2)+.32*cos(3*t-.1*z))*(1+gather)
            ring.append(Vector((x,y,h)))
        if rings:
            colors.append('ivory' if z in (129,133.8) else 'amber' if z in (132.8,137.7)
                          else 'edge' if z <= 85.7 else 'blue')
        rings.append(ring)
        placket.append(Vector((0,ring[3*count//4].y-.13,z)))
    m.shell(rings,colors,spine)
    # Lapped front, matte brass press studs and bound edges.
    m.tube(placket,.93,'edge',spine,m.n(9,6))
    if not m.low:
        m.tube([(x+.84,y-.37,z) for x,y,z in placket],.15,'blue',spine,6)
    for i in (2,4,10,13,16,19,22,24):
        x,y,z = placket[i]
        m.tube([(0,y-.76,z),(0,y-1.11,z)],[.56,.48],'brass',spine,m.n(10,6))
    # Standing collar with rolled facing. Two turned down points leave a notch under the chin.
    m.shell([oval((0,.1,z),x,y,m.n(28,16),.88) for z,x,y in
             [(144,9,7.5),(147,9.1,7.8),(150.75,8.1,7.16),(151.1,7.9,7.1),(151.24,7.05,6.5)]],
            ['edge','blue','edge','edge'],'chest')
    for s in (-1,1):
        collar = []
        for z, x, y, w, d in [(139.4,9.8,-10,.42,.49),(143,7.6,-9.41,3.8,1.28),
                              (146,5.75,-8.15,4.6,1.38),(150.5,4.7,-6.18,3.6,1.21)]:
            collar.append(oval((s*x,y,z),w,d,m.n(12,8),.64,turn('Z',s*.34)))
        m.shell(collar,'blue','chest')
        m.tube([(s*1.6,-8,150.3),(s*2.7,-10.65,146),(s*6,-11.4,142.5),
                (s*9.7,-10.53,139.5)],.19,'edge','chest')
        # Upper pocket follows chest curvature. Its lower edge carries the pass on one side.
        basis = turn('Z',s*.285)
        pocket = Vector((s*9,-11.76,119.9))
        def patch(offset,size,color,r=.19):
            m.box(pocket+basis@Vector(offset),size,color,spine,r,basis)
        patch((0,0,0),(11.95,2.52,13.3),'blue',.35)
        patch((0,-.7,4.76),(12.48,2.54,4.23),'edge',.37)
        patch((0,-2.05,4.3),(1.2,.26,1.18),'brass')
        if s>0:
            # Laminate in a metal clip. Printed bars and a miniature portrait without player-facing text.
            patch((.13,-1.84,-1.2),(8.85,.61,6.5),'rubber')
            patch((.13,-2.23,-1.2),(8.44,.22,6.1),'ivory')
            patch((.13,-2.38,1.25),(8.36,.1,1.18),'amber',0)
            patch((0,-2.45,2.6),(1.4,.54,3.36),'steel')
            patch((-2.4,-2.38,-1.33),(2.38,.13,3.03),'blue',0)
            if not m.low:
                patch((-2.41,-2.5,-1),(1.04,.15,1.33),'ivory',0)
                patch((-2.41,-2.51,-2.45),(1.86,.13,.61),'ivory',0)
                for k, w in enumerate((3.86,2.16,3.45)):
                    patch((-.62+w/2,-2.39,-.27-.64*k),(w,.12,.27),'edge',0)
                for k in range(11):
                    patch((-.54+k*.36,-2.42,-3),(.11+.074*(k%3),.12,.93),'black',0)
        else:
            # Remote speaker mic, worn grille and PTT bar.
            patch((0,-2.12,.7),(6.1,3.4,8.5),'rubber',.58)
            patch((0,-3.84,1.17),(5.16,.65,6.83),'leather',.32)
            patch((-3.1,-2.02,.92),(.42,1.63,3.81),'amber')
            for k in range(m.n(7,4)):
                patch((0,-4.21,3.4-k*m.n(.68,1.23)),(3.9,.27,.25),'black',0)
            patch((-1.63,-4.04,-1.84),(.69,.45,.48),'amber')
            # The plug at the back of the shoulder disappears under the collar.
            points = [(-9.7,-14,124.1),(-10,-13.5,129),(-11.1,-12,136),(-12,-9,142),
                      (-12,-6.5,145.5),(-11.6,-2.6,147),(-10.7,1.1,147.9),(-9.1,4.23,148)]
            m.tube(points,.44,'rubber','chest')
            if not m.low:
                for i in range(13):
                    p = Vector(points[1]).lerp(Vector(points[2]),i/13)
                    m.tube([p,p+Vector((-.04,.04,.21))],.56,'leather','chest',7)
        # Angled hip pocket with bound mouth below the belt.
        m.box((s*10.4,-10.11,93.2),(10.7,1.77,3.27),'edge',spine,.45,
              turn('Z',.39*s) @ turn('Y',-.36*s))
    belt = [oval((0,.4,z),rx,ry,m.n(40,20),.77) for z,rx,ry in
            [(98.68,17.8,12.02),(99.11,18,12.27),(103.8,18,12.27),(104.14,17.8,12.02)]]
    m.shell(belt,['leather','rubber','leather'],spine)
    m.box((0,-12.55,101.4),(8.3,2.1,5.34),'steel',spine,.35)
    m.box((0,-13.56,101.4),(6.72,.47,3.83),'rubber',spine)
    m.box((-1.33,-13.8,101.4),(2.12,.25,3.97),'steel',spine)
    for s in (-1,1):
        m.box((s*7.9,-11.4,101.2),(2.21,1.2,6.75),'blue',spine,.19,turn('Z',s*.24))
        m.box((s*11.4,10.5,101.2),(2.21,1.38,6.75),'blue',spine,.19,turn('Z',-s*.42))


def leg(m,s,side):
    thigh,calf,foot = [k+side for k in ('thigh','calf','foot')]
    def weights(p):
        if p.z<23:
            return mix(foot,calf,(p.z-12)/8)
        if p.z<78:
            return mix(calf,thigh,(p.z-44.5)/10)
        return mix(thigh,'pelvis',(p.z-78)/10)
    # Relaxed knees in bind pose. Trousers are tucked into reinforced ankle boots.
    levels = [(14,9.6,0,5.7,6),(17,9.6,.1,6.4,6.5),(19,9.6,.1,7.48,7.23),(20.5,9.6,0,7.25,7.53),
              (22,9.6,0,6.62,6.83),(24,9.55,.1,6.8,7.4),(29,9.56,.11,6.97,7.77),
              (34,9.53,0,7.17,8.25),(39,9.5,-.9,7.05,8.11),(44,9.5,-2,7,7.66),
              (46,9.5,-2.4,7.26,7.98),(48,9.5,-2.8,7.57,8.49),(50,9.5,-2.93,7.57,8.47),
              (52,9.5,-2.78,7.45,8.17),(54,9.49,-2.52,7.65,8.26),(58,9.37,-2,7.8,8.83),
              (62,9.28,-1.63,8.08,9.43),(68,9.16,-1.1,8.26,9.83),(73,9.02,-.64,8.63,10.2),
              (77,8.82,-.26,8.69,10.39),(81,8.7,.32,8.85,10.54),(85,8.29,.47,8.72,10.13),
              (90,8.14,.63,8.39,9.76),(95,8.11,.63,8.23,9.52)]
    count = m.n(24,16)
    rings = []
    seam=[]
    for z,cx,cy,rx,ry in levels:
        ring=[]
        for i in range(count):
            t = tau*i/count
            c = cos(t)
            gather = exp(-((z-20)/5)**2) + exp(-((z-49)/7)**2)*(.72+.46*sin(t))
            crease = sin(.91*z + 1.7*c + .45*s)*.61*gather
            fold = (.23*sin(7*t+z*.088+s) + .13*cos(4*t+.17*z)) + crease
            h = z+(.23+gather*.46)*sin(2*t+.03*z+2*s)
            ring.append((s*cx+(rx+fold)*power(c,.91),cy+(ry+fold)*power(sin(t),.84),h))
        rings.append(ring)
        seam.append(ring[0 if s==1 else count//2])
    m.shell(rings,'trouser',weights)
    if not m.low:
        m.tube(seam,.19,'edge',weights,6)
    m.box((s*16.95,-.14,68),(2.45,12.42,14.23),'trouser',thigh,.63)
    m.box((s*17.84,-.14,73.64),(1.67,12.69,4.26),'edge',thigh,.41)
    m.box((s*18.6,0,73.64),(.33,2.64,1.35),'blue',thigh)
    # Rubber outsole: the two extreme tread points are used by the rocker and contact test.
    start = len(m.verts)
    n = m.n(24,16)
    def boot(z, front, back, w):
        ring = []
        for i in range(n):
            t = tau*i/n
            v = power(sin(t),.68)
            x = s*9.6 + power(cos(t),.68)*w*(1-.092*v) + s*.37*v
            ring.append((x,(front+back)*.5+(back-front)*.5*v,z))
        return ring
    m.shell([boot(*v) for v in [(0,-20,7,5.54),(.53,-20,7,5.87),(2.41,-20,7,6.02),
            (2.76,-19.74,6.96,5.89),(3.48,-19.61,6.86,5.7)]],['black','rubber','black','leather'],foot)
    m.sole[side]=list(range(start,start+n))
    m.shell([boot(*v) for v in [(2.64,-19.6,6.89,5.73),(4.5,-19.14,6.65,5.65),(6.53,-18.54,6.48,5.67),
            (7.51,-16.39,6.42,5.55),(8.61,-12.35,6.25,5.3),(10.7,-8.18,5.93,5.23),
            (13.7,-6.9,5.71,5.38),(16.3,-6.74,5.64,5.63),(17.12,-6.44,5.6,5.64)]],
            ['leather','leather','rubber','leather','leather','leather','edge','rubber'],weights)
    for i in range(m.n(5,3)):
        u = i/(4 if not m.low else 2)
        y = -11.9 + 4.29*(1-(1-u)**3)
        z = 9.25+u*5.7
        m.tube([(s*9.6-3.68,y+1,z),(s*9.6,y-.29,z+.21),(s*9.6+3.68,y+1,z+.42)],
               .24,'rubber',weights,m.n(7,5))
    if not m.low:
        for i in range(7):
            y = -15+i*3.03
            x = s*(9.6+5.88-.043*(y+6))
            m.box((x,y,1.18),(.4,1.27,1.5),'black',foot,0)


def arm(m,s,side):
    upper,fore = [k+side for k in ('upperarm','forearm')]
    def weights(p):
        if p.z<128:
            return mix(fore,upper,(p.z-106)/10)
        # Yoke stays anchored at the base of the neck while the sleeve lifts.
        return mix(upper,'chest',min((p.z-133)/10,(19.9-s*p.x)/7.6)*.88)
    levels = [(84,24,-4.6,4.71),(85,24,-4.39,4.89),(88,24,-3.76,4.89),(89,24,-3.6,5.8),
              (90.2,24,-3.4,5.73),(91.2,24,-3.1,5.8),(93.55,24,-2.68,5.87),(95,24,-2.32,5.91),
              (100,23.91,-1.5,6.2),(105,23.77,-.32,6.26),(107.3,23.59,.18,6.36),
              (109.3,23.28,.6,6.3),(111,23,1,6.48),(113,22.64,.94,6.53),(115,22.4,.77,6.4),
              (118,21.8,.66,6.43),(122,21.14,.55,6.64),(126,20.56,.4,6.69),(128,20.17,.31,6.66),
              (129,20,.26,6.73),(132.8,19.4,.23,6.79),(133.8,19.21,.17,6.76),
              (137.7,18.53,.1,6.68),(140,18,0,6.18),(142,17.54,0,5.72),
              (144,16.7,.04,4.91),(145.59,15.34,.1,3.37),(146.48,14,.2,1.67)]
    rings,colors = [],[]
    n = m.n(24,12)
    for z,cx,cy,r in levels:
        ring = []
        for i in range(n):
            t = i*tau/n
            gather = exp(-((z-112)/6)**2)+.4*exp(-((z-91)/4)**2)
            crease = sin(z*.89 + 1.7*sin(t) + .5*s)*(.18+.59*gather)
            spread = r + (.22*sin(5*t+.11*z+s) + .18*cos(9*t-.17*z) + crease)*min(1,(z-84)/6)
            x = s*cx + .94*spread*cos(t)
            if z>=137.7:
                x = s*(cx+(24-cx)*(1 if z<141 else .88 if z<143 else .68 if z<145 else .28)*s*cos(t))
            h = z + (.14+.43*gather)*cos(3*t-.04*z) - .42*s*cos(t)
            ring.append((x,cy+1.21*spread*sin(t),h))
        if z==140:
            # The first ring has an extra centre vertex for its bottom cap.
            m.shoulder.append(len(m.verts)+len(rings)*n+1+(0 if s==1 else n//2))
        if rings:
            colors.append('edge' if z<=88 else 'ivory' if z in (91.2,129,133.8)
                          else 'amber' if z in (93.55,132.8,137.7) else 'blue')
        rings.append(ring)
    m.shell(rings,colors,weights)
    m.tube([(s*24,-9.21,86.23),(s*24,-10.37,86.23)],.68,'brass',weights,m.n(10,6))
    if not m.low:
        seam=[r[0 if s==1 else n//2] for r in rings[1:19]]
        m.tube(seam,.14,'edge',weights,5)
    glove(m,s,side)


def glove(m,s,side):
    hand,knuckle,thumb = [name+side for name in ('hand','fingers','thumb')]
    def w(p):
        if p.z>84:
            return mix(hand,'forearm'+side,(p.z-84)/4)
        return mix(hand,knuckle,(77.-p.z)/3.)
    # Palm plane is YZ, with the thumb towards -Y and the palm pointing towards the thigh.
    def p(i,j,z):
        return (s*(24-i),-4.39+j,z)
    m.shell([oval(p(x,y,z),a,b,m.n(14,8),.82) for z,x,y,a,b in
             [(75.1,.52,-1.54,1.56,3.81),(76.7,.23,-1.36,1.88,4.31),
              (79.54,.12,-.86,2.17,4.39),(82,.18,-.34,2,3.69),
              (83.8,.21,0,2.39,3.28),(86,.04,0,2.61,3.56),(88,.03,0,2.68,3.71)]],
            ['leather','glove','glove','glove','leather','rubber'],w)
    # Separate tapered fingers, an opposed thumb, reinforcement across the knuckles.
    for i, length in enumerate((7.75,8.36,7.69,6.14)):
        y = -4.64+2.03*i
        r = (1.018,1.07,1.,.89)[i]
        centers=[]
        for frac,offset,scale in [(1,.95,.45),(.93,.8,.83),(.66,.62,.92),(.54,.56,1),
                                  (.24,.48,.94),(0,.38,1.03)]:
            if m.low and frac in (.24,.54):
                continue
            centers.append(oval(p(offset, y+.18*frac*frac*(i-1.5)-.69*frac,76.4-length*frac),
                                r*scale,r*.94*scale,m.n(8,6)))
        m.shell(centers,(['leather','glove','glove'] if m.low else
                         ['leather','leather','glove','glove','glove']),w)
        if not m.low:
            # Palm reinforcement on the second phalanx with a break at the joint.
            m.tube([p(1.2,y-.26,76.4-length*.3),p(1.27,y-.32,76.4-length*.47)],
                   [.38*r,.33*r],'leather',w,6)
    m.tube([p(.65,-3.19,80.95),p(1.47,-4.21,79.8),p(2.07,-5.58,78.5),
            p(2.66,-6.41,76.48),p(2.82,-6.83,75.44),p(2.89,-6.91,75.12)],
           [1.71,1.66,1.46,1.21,.99,.57],'glove',lambda v:mix(hand,thumb,(81.-v.z)/2.8),m.n(9,6))
    for j in range(3):
        m.tube([p(1.82,-3.3+2.03*j,78.85),p(2.13,-2.62+2.03*j,80.8)],
               [.33,.36],'leather',hand,m.n(7,5))
    m.box(p(-1.73,-1.09,78.32),(.72,7.36,2.88),'leather',hand,.23)
    if not m.low:
        for k in range(3):
            m.box(p(-2.09,-3.11+2*k,78.41),(.31,.43,2.11),'glove',hand,.08)

"""One map for the B07–B11 return, junction and living quarters."""
from collections import Counter
import unreal as u

import Comms56
import Thread56


class Room:
    def __init__(self, b, name, prefix, kit):
        self.b, self.name, self.prefix, self.kit = b, name, prefix, kit
        self.counts = Counter()

    def label(self, key):
        self.counts[key] += 1
        return f'{self.prefix}_{key}_{self.counts[key]:02}'

    def mod(self, key, x, y, z=0, yaw=0, variants=None, scale=None, tag='', moving=False, solid=None):
        b = self.b
        tags = [key, 'Transit'] + ([tag] if tag else [])
        a = b.tr(self.label(key), key, (x, y, z), yaw, False if moving else solid, self.name, tags, moving)
        if scale:
            a.set_actor_scale3d(b.vec(*scale))
        c = a.static_mesh_component
        c.set_receives_decals(key in ('Wall180', 'Floor', 'Join', 'Observation', 'Portal'))
        for src, dst in (variants or {}).items():
            slot = c.get_material_index('MI_'+src)
            assert slot >= 0
            c.set_material(slot, b.asset(b.TRANSIT+'/Materials/MI_'+dst))
        return a

    def prop(self, key, xyz, yaw=0, solid=False, tag='', moving=False, hidden=False, scale=None, shadow=None):
        assert not (solid and moving)
        a = self.b.static(self.label(key), self.kit+'/Meshes/SM_'+key, xyz, yaw, solid, tag,
                          self.name, solid if shadow is None else shadow, moving)
        if scale:
            a.set_actor_scale3d(self.b.vec(*scale))
        if hidden:
            a.set_actor_hidden_in_game(True)
        a.static_mesh_component.set_receives_decals(False)
        return a

    def fit(self, name, xyz, sizes, material='Iron', solid=False, yaw=0, tag='', shadow=True, moving=False):
        return self.b.box(self.label(name), xyz, sizes, self.b.POST+'/Materials/MI_'+material,
                          solid, tag, self.name, yaw, shadow, moving)

    def wall(self, x, y, yaw, skirt=True):
        self.mod('Wall180', x, y, yaw=yaw)
        dx, dy = {0:(10,0), 90:(0,10), 180:(-10,0), -90:(0,-10)}[yaw]
        if skirt:
            self.mod('Skirt200', x+dx, y+dy, yaw=yaw, solid=False)

    def tile(self, x, y, depth=200):
        for key,z in (('Floor',0),('Ceiling',320)):
            self.mod(key, x, y, z, scale=(1.,depth/200,1.))

    def opening(self, x, y, yaw):
        for key,z in (('Portal',0),('Jamb',0),('Sill',-1.5)):
            self.mod(key, x, y, z, yaw)
        for side in (-61.5,61.5):
            self.fit('Jamb liner',(x,y+side,110),(19.8,3,220),solid=True)
        self.fit('Head liner',(x,y,221),(19.8,126,2),solid=True)

    def mark(self, key, xyz, yaw, sx, sy, pitch=-90, priority=1):
        a = self.b.spawn(u.DecalActor, xyz, self.label(key), folder=self.name+'/Marks',
                         rot=u.Rotator(yaw=yaw,pitch=pitch))
        c = a.get_component_by_class(u.DecalComponent)
        c.set_editor_properties(dict(decal_material=self.b.asset(self.b.TRANSIT+'/Materials/MI_'+key),
            decal_size=u.Vector(2,sx,sy),fade_screen_size=.0005,sort_order=priority))

    def lamp(self, key, pos, cd, tint, reach, aim=None, rect=None, cone=64., shadow=False, spec=.32,
             radius=9., group='Day'):
        return self.b.light(self.label(key), pos, cd, tint, reach, aim, rect, shadow, group, radius, spec, cone)


COOL = (.52, .787, .881)
WARM = (1., .616, .305)
AMBER = (1., .322, .082)


def counter(b):
    r = Room(b, 'B03 Checkpoint/Return 214', 'B03', Comms56.DEST)
    x, y, z = 1142, -239, 102.03
    r.prop('ReturnSlot', (x,y,z), solid=True, tag='TrayFrame')
    r.prop('SlotPane', (x,y+8.81,z+13.82), tag='TrayGlass')
    r.prop('SlotInsert', (x,y+1.93,z+7.13), tag='TrayInsert', moving=True)
    for name in ('BandClosed','BandOpen'):
        r.prop(name, (x+6.6,y+10.33,z+9.84), tag=name, moving=True, hidden=name == 'BandOpen')
    r.prop('BadgeCopy', (x,y+5.51,z+13.85), tag='Duplicate471', moving=True, hidden=True)
    r.prop('BadgeFirst', (760.89,169,126.72), 90, tag='Original471', moving=True)
    r.lamp('Inside slot', (x-2,y+7.37,z+17.6), .047, (1.,.86,.62), 25, radius=1.84,
           group='Permanent', spec=.08)


def exchange(b):
    r = Room(b, 'B07 Communications', 'TX', Comms56.DEST)
    mod, mark, prop, lamp = r.mod, r.mark, r.prop, r.lamp
    for x in range(2100,3000,200):
        for y in range(-800,0,200):
            r.tile(x,y)
        r.wall(x,-900,90)
        if x != 2700:
            mod('Skirt200',x,-110,yaw=-90,solid=False)
    for x in range(2000,3100,200):
        mod('Join',x,-900)
    for x in (2000,3000):
        for y in (-700,-500,-300):
            mod('Join',x,y)
    for y in (-800,-600,-400,-200):
        r.wall(3000,y,180)
    for y in (-800,-400,-200):
        r.wall(2000,y,0)
    r.opening(2000,-600,0)
    # Match the two 60 cm panels and the ±93 cm pockets of ASFVChapterSlide.
    # Their single movement axis is Y. The core owns the two blocking shapes.
    for sign, tag in ((-1,'Left08'), (1,'Right08')):
        mod('Leaf',1996,-600+sign*93-30,yaw=0,scale=(.98,60/124.9,.98),tag=tag,moving=True)
    mod('FeedBox',2011,-702,140.5,0,scale=(.83,.77,.71),tag='Release08',solid=False)
    prop('ExchangeSign',(2011.28,-351,178),-90)
    prop('OfficeSign',(2300,-888.76,234))
    prop('PostSign',(2011.28,-600,250),-90)
    for y,key in zip((-360,-460,-560,-660,-760),('LineCross','LineRack','LineSpare','LineCross','LineRack')):
        prop(key,(2928,y,0),90,True)
    for x in (2120,2220,2320,2420):
        mod('Relay',x,-119,0,-90,{'Signal':'Black'} if x==2120 else {'Coat':'Moss'})
    for x,key in zip((2526,2620,2714,2808),('LineRack','LineCross','LineRack','LineSpare')):
        prop(key,(x,-829,0),0,True)
    for x in (2120,2909):
        mod('Inspection',x,-890,136,90)
    prop('DispatchDesk',(2300,-811,0),solid=True)
    prop('Teleprinter',(2300,-811,84),solid=True,tag='Terminal214')
    prop('ReportRibbon',(2300,-811,126),tag='Report471',moving=True,hidden=True,scale=(21/40,1.,15/37))
    for x in (2110,2310,2510):
        for y in (-196,-804):
            for key in ('Tray','Bundle','Tie'):
                mod(key,x,y,260)
    for y in (-210,-410,-610,-810):
        for key in ('Tray','Bundle','Tie'):
            mod(key,2892,y,260,-90)
        mod('Duct200',2660,y,260,-90)
        mod('Trapeze',2660,y+42,260,-90)
    for x in (2160,2420):
        for key in ('Box','Drop'):
            mod(key,x,-110,290,-90)
    for x in (2160,2525):
        for key in ('Box','Drop'):
            mod(key,x,-890,290,90)
    for x in (2250,2540):
        mod('Fluorescent',x,-440,320,90,tag='Day')
    mod('GuardLamp',2010,-762,182,tag='ReserveLamp')
    mod('Fluorescent',2812,-664,320,90,tag='Day')
    mod('Grille',2010,-763,56)
    mod('FeedBox',2556,-110,143,-90)
    mod('Conduit',2556,-110,143,-90)
    mark('Wheelmark',(2577,-554,0),-72,303,116,priority=0)
    mark('Line',(2804,-492,0),0,271,62,priority=2)
    mark('Line',(2420,-703,0),90,346,62,priority=2)
    mark('Seep',(2183,-365,0),26,196,107)
    mark('Seep',(2741,-703,0),-28,176,94)
    mark('Seep',(2254,-827,0),-4,164,92)
    mark('Chip',(2010,-322,42),180,136,36,0,2)
    mark('Chip',(2647,-890,139),-90,170,54,0,2)
    mark('Chip',(2990,-241,56),0,140,51,0)
    lamp('WorkA',(2250,-440,271),39,COOL,467,(2150,-416,8),(110,19),shadow=True)
    lamp('WorkB',(2540,-440,271),54,(.63,.829,.847),525,(2580,-537,10),(109,19),shadow=True)
    lamp('Switches',(2720,-668,271),49,(.67,.841,.884),394,(2690,-835,129),(108,20),shadow=True)
    lamp('Switch bounce',(2711,-547,142),35,COOL,412,radius=36,spec=.25)
    lamp('Cable run',(2577,-681,131),14,(.721,.771,.733),291,radius=25,spec=.15)
    lamp('Entry',(2572,-197,134),27,(.513,.804,.843),379,radius=26)
    lamp('Report key',(2300,-785,184),19,(1.,.719,.428),204,(2300,-809,113),(96,12),
         shadow=True,spec=.79,group='Permanent')
    lamp('Report bounce',(2300,-689,134),17,WARM,335,radius=27,spec=.12,group='Permanent')
    lamp('Report wall',(2346,-753,213),24,WARM,294,(2318,-879,231),cone=63,spec=.14,group='Permanent')
    lamp('Exchange door',(2184,-315,199),18,(.86,.75,.53),285,(2011,-352,176),cone=52,spec=.16,group='Permanent')
    lamp('Release switch',(2155,-653,178),12,(.862,.791,.563),258,(2012,-703,136),cone=56,spec=.19,group='Permanent')
    lamp('Exit',(2039,-726,179),11,AMBER,251,radius=9,group='Night')
    lamp('Exit type',(2140,-566,183),21,WARM,294,(2000,-606,241),cone=52,spec=.27,group='Permanent')
    lamp('Amber spill',(2678,-309,160),19,(.534,.707,.836),441,radius=36,spec=.14,group='Night')
    lamp('Archive',(2648,-651,200),24,(.539,.74,.91),409,(2786,-826,120),(91,48),group='Night')


def loop(b):
    r = Room(b, 'B08 Return', 'RT', Comms56.DEST)
    mod, prop, lamp = r.mod, r.prop, r.lamp
    for x in (1500,1700,1900):
        for y in (-675,-525):
            r.tile(x,y,150)
        for y,yaw in ((-750,90),(-450,-90)):
            r.wall(x,y,yaw)
        for key in ('Tray','Tie','Bundle'):
            mod(key,x,-488,260)
        for z in (214,251):
            mod('Pipe200',x,-720,z)
            mod('Saddle',x,-720,z)
            if x < 1900:
                mod('Flange200',x+100,-720,z)
    for x in (1600,1800):
        for y in (-750,-450):
            mod('Join',x,y)
    r.opening(1400,-600,180)
    for x,yaw in ((1410,0),(1990,180)):
        for y in (-709,-491):
            mod('Skirt80',x,y,0,yaw,solid=False)
    mod('GuardLamp',1410,-709,191,0,tag='ReserveLamp')
    mod('GuardLamp',1990,-493,175,180,tag='ReserveLamp')
    mod('Grille',1570,-460,51,-90)
    for x in (1550,1840):
        mod('Fluorescent',x,-600,320,tag='Day')
    mod('Inspection',1832,-460,139,-90)
    mod('Grille',1832,-460,57,-90)
    for key in ('FeedBox','Conduit'):
        mod(key,1550,-740,127,90)
    prop('Shortcut',(1721,-738.7,156),0)
    prop('ReturnSign',(1411.28,-600,249),-90)
    r.mark('Wheelmark',(1700,-605,0),93,243,62,priority=0)
    r.mark('Line',(1695,-598,0),90,264,60,priority=2)
    r.mark('Seep',(1584,-524,0),21,151,72)
    r.mark('Chip',(1560,-740,39),-90,116,43,0,2)
    r.mark('Chip',(1890,-460,42),90,84,48,0,2)
    lamp('West',(1550,-600,268),41,(.797,.885,.856),375,(1512,-599,13),(110,17),shadow=True)
    lamp('East',(1840,-600,268),37,(.724,.804,.815),364,(1860,-594,13),(110,17),shadow=True)
    lamp('Work light',(1711,-582,155),14,(.88,.762,.512),297,radius=29,spec=.2,group='Permanent')
    lamp('Post passage',(1490,-618,214),11,(.98,.658,.349),199,(1413,-604,246),cone=57,group='Permanent')
    lamp('Door bounce',(1438,-687,192),9,AMBER,231,radius=15,group='Night')
    lamp('Back track',(1925,-532,164),12,COOL,244,radius=24,group='Night')


def junction(b):
    cls=b.assets.load_blueprint_class(b.BASE+'/Officer/BP_Duty')
    officer=b.spawn(cls,(2880,180,0),'Duty officer','Duty01',-90,'B09 Junction')
    uniform,=officer.get_components_by_class(b.u.SkeletalMeshComponent)
    assert uniform.get_skinned_asset().get_name()=='SK_Officer'
    assert uniform.get_collision_enabled()==b.u.CollisionEnabled.NO_COLLISION
    r = Room(b, 'B09 Junction', 'JN', Thread56.DEST)
    mod, prop, lamp = r.mod, r.prop, r.lamp
    for x, name, tag in ((2880,'PostCall','OperatorA'),(3000,'StaffLine','OperatorB')):
        r.fit('Post', (x,270,90), (50,21,180), 'Iron', True)
        r.fit('Pedestal', (x,264,7), (58,26,14), 'Olive', True)
        r.fit('Toe', (x,255,41), (42,4,43), 'Olive', True)
        for dx in (-15,15):
            r.fit('Batten', (x+dx,251,43), (1.72,2.38,29), 'Steel')
        prop(name,(x,255,135),180,True,tag)
        lamp(name,(x,143,189),3.7 if x==2880 else 10.,(.93,.75,.51) if x==2880 else (.51,.768,.832),
             218,(x,247,134),cone=43,spec=.23,group='Permanent')
    # The second use point of ASFVChapterLine sits 38 cm below the socket.
    r.fit('Selector plate', (3000,251,94), (34,8,14), 'Steel', True)
    r.fit('Selector guide', (3000,246,94), (29,3,8.5), 'Rubber')
    for s in (-1,1):
        r.fit('Selector index', (3000+s*10,244,94), (2,1.3,5.1), 'Ivory')
    r.fit('Selector', (2995,242.6,94), (9,5.64,7.37), 'Oxblood', tag='Selector', moving=True)
    r.fit('Selector stripe', (2995,239.7,94), (1.7,.34,4.2), 'Ivory', tag='SelectorIndex', moving=True)
    mod('FeedBox',3190,-78,134,180,scale=(.29,.34,.52),tag='Release10',solid=False)
    mod('FeedBox',3210,-78,134,0,scale=(.37,.34,.52),tag='Return10',solid=False)
    prop('Drive',(3187.8,0,226.25),90)
    prop('InnerGate',(3212.4,0,249),-90)
    lamp('Upper gate',(3056,-14,218),32,WARM,240,(3192,0,141),cone=44,shadow=True,group='Permanent')
    lamp('Line return',(3040,94,187),19,COOL,282,radius=28,group='Night')
    r.mark('Wheelmark',(3058,16,0),0,141,55)


def lock(b):
    r = Room(b, 'B10 Air lock', 'NX', Thread56.DEST)
    mod, prop, lamp = r.mod, r.prop, r.lamp
    for x in (3300,3500):
        for y in (0,200):
            r.tile(x,y)
        r.wall(x,-100,90)
        r.wall(x,300,-90)
        for key in ('Tray','Bundle','Tie'):
            mod(key,x,235,255)
    for x in (3400,3600):
        for y in (-100,300):
            mod('Join',x,y)
    r.opening(3600,0,180)
    mod('Join',3600,100)
    for y in (200,-200):
        r.wall(3600,y,180,skirt=False)
    mod('Join',3600,-300)
    mod('Leaf',3612,-68.7,0,-90,{'Coat':'Moss'},tag='Door214',moving=True)
    mod('Lever',3722,-68.7,99,-90,tag='Handle214',moving=True)
    mod('Skirt200',3590,200,0,180,solid=False)
    mod('Skirt200',3210,200,0,0,solid=False)
    mod('Fluorescent',3400,24,320,tag='Day')
    mod('GuardLamp',3590,93,207,180,tag='ReserveLamp')
    mod('GuardLamp',3414,-90,172,90,tag='ReserveLamp')
    mod('Inspection',3450,290,137,-90)
    mod('Grille',3450,290,57,-90)
    mod('Danger',3344,290,144,-90)
    mod('Diagram',3307,-90,152,90)
    prop('CabinTerminal',(3585.5,179,144),90,True)
    prop('Housing',(3400,288.6,230),180)
    prop('Admitted',(3587.3,0,254),90)
    prop('FlatNumber',(3587.4,173,201.3),90)
    lamp('Green door',(3400,33,273),49,(.52,.864,.808),389,(3434,0,50),(88,24),shadow=True)
    lamp('Console',(3487,107,186),19,WARM,256,(3590,170,146),cone=49,group='Permanent')
    lamp('Incoming',(3380,107,153),20,COOL,302,radius=17)
    lamp('Over door',(3492,0,232),22,(.89,.792,.598),181,(3588,0,252),cone=55,group='Permanent')
    lamp('Red side',(3414,-61,175),8,AMBER,237,radius=14,group='Night')
    lamp('Inner switch',(3337,21,183),12,(.66,.86,.88),229,(3211,-75,129),cone=52,group='Permanent')
    r.mark('Wheelmark',(3461,53,0),0,149,55)
    r.mark('Seep',(3341,191,0),10,122,102)
    r.mark('Chip',(3421,-90,48),90,139,51,0)
    r.mark('Chip',(3590,171,69),180,127,80,0)


def housing(b):
    r = Room(b, 'B11 Room 214', 'HS', Thread56.DEST)
    prop = r.prop

    def lamp(*args, **kwargs):
        return r.lamp(*args, group='Permanent', **kwargs)

    home = prop('Flat214',(3920,0,0),solid=True).static_mesh_component
    ceiling = home.get_material_index('MI_Plaster')
    assert ceiling >= 0
    home.set_material(ceiling,b.asset(Thread56.MATS+'/MI_Paperwall'))
    prop('BookRail',(4065,-277,165),solid=True)
    prop('SingleBed',(4080,-222,0),solid=True)
    prop('NightStand',(4198,-126,0),90,True)
    prop('Bedside',(4198,-126,60),90,True)
    prop('NightWindow',(3791,-286.9,0),solid=True)
    prop('Wardrobe',(4112,250,0),180,True)
    prop('Carpet',(3896,6,.02),shadow=False)
    prop('HallBench',(3678,203,0),-90,True)
    prop('WritingTable',(3883,246,0),180,True)
    prop('WritingChair',(3908,174,0),157,True)
    prop('DutyJacket',(4211.3,-63,151),90,True)
    prop('Request214',(4227.42,72,151),90,True)
    prop('PictureLight',(4229.7,2,229),90,shadow=True)
    # The occupancy control has its own wall riser. Keep its face just
    # behind the chapter exit target and in sight of a crouched player.
    r.fit('Service chase',(4221,0,145),(18,50,73),'Oak',True)
    r.fit('Back plate',(4213,0,145),(6,50,68),'Iron',True)
    prop('EndCall',(4211,0,148),90,True,'CloseRequest',scale=(.74,1.,1.))
    lamp('Final key',(4189,7,224),36,(1.,.705,.412),235,(4214,5,142),(85,12),shadow=True)
    lamp('Final bounce',(4107,4,162),24,WARM,290,radius=28,spec=.11)
    lamp('Cove',(4180,7,242),8,(1.,.601,.277),150,(4227,9,224),cone=65,spec=.15)
    lamp('Shade',(4188,-123,83),11,(1.,.485,.18),196,radius=11,spec=.21)
    lamp('Travel',(4100,-32,102),8,WARM,191,(4209,-59,108),cone=60,spec=.2,shadow=True)
    lamp('Books',(3995,-161,201),11,(.986,.725,.464),226,(4065,-266,177),cone=55,spec=.2)
    lamp('Bed',(4124,-147,94),9,(1.,.603,.29),229,(4084,-220,61),cone=63,spec=.17)
    lamp('Bulb',(3920,0,212),38,WARM,408,(3920,-4,40),(36,35),shadow=True)
    lamp('Ceiling',(3915,0,229),23,WARM,331,(3916,0,281),cone=73,spec=.1)
    lamp('Curtains',(3789,-238,177),58,(.371,.583,.83),452,(3920,114,111),(146,128),shadow=True)
    lamp('Room return',(3877,23,125),23,(.96,.79,.64),410,radius=33,spec=.1)
    lamp('Hall bounce',(3655,132,142),13,COOL,211,radius=26,spec=.1)
    lamp('Writing spot',(3886,143,197),22,(.94,.691,.416),277,(3884,249,73),(84,27),shadow=True,spec=.21)
    lamp('Paper return',(3862,176,132),8,(.73,.807,.871),243,radius=33,spec=.17)
    lamp('Boot rack',(3730,104,181),13,(.93,.655,.448),218,(3677,208,64),cone=54,spec=.18)
    lamp('Home spill',(3630,6,171),28,(1.,.61,.337),337,(3444,0,6),(90,72),spec=.18)


def place(b):
    for section in (counter, exchange, loop, junction, lock, housing):
        section(b)
        print('SFV56 complete', section.__name__)

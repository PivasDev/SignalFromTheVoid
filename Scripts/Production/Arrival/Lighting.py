"""Practical sources and local bounce. No sky, auto-exposure or global fallback."""
def rig(lamp,spawn,u):
    cold=(.63,.823,.963)
    work=(.77,.879,.855)
    brass=(1,.562,.255)
    alarm=(1,.156,.033)
    def fill(name,p,cd,col,radius,size=36,spec=.16,group='Day'):
        lamp(name,p,cd,col,radius,size=size,spec=spec,group=group)
    for i,s in enumerate([-1,1]):
        lamp('Cage '+str(i),(-8,133*s,240),66 if i else 59,work if i else cold,431,(45,120*s,0),(23,129),True)
    fill('Cage ceiling',(-16,2,184),23,cold,412)
    fill('Fascia',(88,6,133),20,cold,357,49,.19)
    fill('Console',(121,111,142),3.55,brass,106,16,.38)
    fill('Back',(-114,22,112),17,(.6,.74,.754),358)
    for i,(x,z,cd,col) in enumerate([(280,271,74,cold),(484,271,85,work),(685,256,73,cold),
            (952,265,89,cold),(1250,272,63,work),(1618,247,136,cold)]):
        lamp('Threshold '+str(i),(x,0 if i<3 else -48,z),cd,col,480,(x-24,7,0),(121,20),True,spec=.14 if i==0 else .78)
    fill('Vent',(47,-58,228),19,cold,402,42,.24)
    fill('Entry sign',(689,8,215),11,(.78,.885,.9),221,24,.08)
    fill('Exit side',(307,-12,151),19,cold,381)
    fill('Stand',(406,-174,177),17,(1.,.68,.391),297,37,.29)
    fill('Platform',(506,95,131),26,cold,432)
    fill('Clearance',(679,15,130),21,work,385)
    fill('Enamel',(722,-144,180),10,brass,254,27,.38)
    fill('Sash',(744,-400,189),28,brass,403,23,.42)
    lamp('Lamp shade',(1118,-433,139),28,brass,247,(1085,-442,81),shadow=True,size=5,cone=70)
    fill('Paper',(1074,-413,123),12,brass,274,24)
    fill('Lamp bounce',(1099,-419,139),5,brass,173,17,.27)
    fill('Scope',(900,-419,123),2.65,(.08,1.,.46),158,17,.24,'Line')
    fill('Office',(1001,-454,200),36,brass,421,27,.21)
    fill('Window',(1075,-174,154),14,brass,285,41,.31)
    fill('Post tiles',(1108,-37,91),26,(.58,.63,.66),567)
    fill('Post ceiling',(1074,112,173),28,cold,584)
    fill('Post return',(1309,-141,173),18,work,319)
    for x in (1900,2300,2700,3100,3470):
        lamp('TR '+str(x),(x,0,270),109,cold,468,(x,30,40),(20,112))
    fill('End',(3508,0,148),41,brass,281,24,.39)
    for i,(p,t) in enumerate([((147,-145,189),(-18,95,56)),((146,144,188),(-62,-71,44)),
                                    ((247,195,185),(633,-77,82)),((747,-188,186),(346,110,68)),
                                    ((843,104,199),(1120,-190,123)),((1360,-87,200),(971,156,115))]):
        lamp('Reserve '+str(i),p,76 if i<2 else 123,alarm,513 if i<2 else 678,t,shadow=True,group='Night',size=9,cone=81)
        fill('Lens '+str(i),p,9,alarm,196,8,.86,'Night')
    for name,p,cd,col,r in [('Lift',(38,6,109),17,(.91,.414,.223),422),('Rail',(-94,0,179),9,cold,324),
          ('Step',(268,-7,136),18,(.29,.6,.81),391),('Deck',(535,-4,88),17,(.97,.359,.13),450),
          ('Meter',(717,19,161),12,(.32,.62,.85),332),('Office',(994,-425,140),21,(.21,.63,.55),359),
          ('Post',(1034,60,116),26,(.72,.424,.25),615),('Far',(1576,23,174),37,cold,478),('Deep',(2376,13,171),29,cold,540),('Shutter',(3462,2,164),27,alarm,393)]:
        fill('Battery '+name,p,cd,col,r,32,.22,'Night')
    post=spawn(u.PostProcessVolume,(200,0,160),'Exposure')
    settings=u.PostProcessSettings()
    for key,value in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,
        auto_exposure_bias=-2.62,vignette_intensity=.29,bloom_intensity=.52,
        # Screen-relative AO grew across the gaps between the spokes with distance.
        # Keep the contact scale fixed in cm and leave indirect light in the recesses.
        ambient_occlusion_radius_in_ws=True,ambient_occlusion_radius=45.,ambient_occlusion_intensity=.82,
        ambient_occlusion_power=1.6,ambient_occlusion_bias=2.1,ambient_occlusion_mip_blend=.5,
        ambient_occlusion_quality=85.,motion_blur_amount=0.,film_toe=.49,film_slope=.848).items():
        settings.set_editor_property('override_'+key,True)
        settings.set_editor_property(key,value)
    post.set_editor_properties(dict(unbound=True,settings=settings))

"""Editable UE masters. All texture samples and controls are regular parameter nodes.
Small Custom expressions keep the arithmetic grouped by physical purpose.
"""
import unreal as u
mel=u.MaterialEditingLibrary
lib=u.EditorAssetLibrary
T=u.AssetToolsHelpers.get_asset_tools()
sampler={'BC':'COLOR','ORM':'MASKS','N':'NORMAL','M':'MASKS'}
titles={'Wash':'PaintedConcrete','Tile':'Tile','Cast':'OldConcrete','Polymer':'Polymer',
        'Metal':'Metal','Glass':'Glass','Light':'Light','Print':'Index','Decal':'Stencil','Contact':'FloorContact','Lite':'GlassLite'}
decals={
    'Rust':('Leak',(1,0,0),(.083,.032,.012),.64,.48),
    'Seep':('Leak',(0,1,0),(.046,.043,.030),.17,.38),
    'Chip':('Leak',(0,0,1),(.34,.27,.166),.81,.77),
    'Line':('Lane',(1,0,0),(.591,.315,.044),.52,.88),
    'Wheelmark':('Lane',(0,1,0),(.018,.014,.011),.238,.36),
    'Arrow':('Lane',(0,0,1),(.61,.388,.089),.49,.92)
}


def asset(folder,name,kind,factory):
    path=folder+'/'+name
    if lib.does_asset_exist(path): return lib.load_asset(path)
    return T.create_asset(name,folder,kind,factory())


class Graph:
    def __init__(self,folder,key,textures):
        self.m=asset(folder,'M_'+titles[key],u.Material,u.MaterialFactoryNew)
        mel.delete_all_material_expressions(self.m)
        self.textures=textures
        self.controls={}
        self.seq=0

    def node(self,kind,x,y,**params):
        n=mel.create_material_expression(self.m,getattr(u,'MaterialExpression'+kind),x,y)
        assert n,kind
        if params: n.set_editor_properties(params)
        return n

    def parameter(self,name,v,x,y,group='Finish'):
        if name in self.controls: return self.controls[name]
        vector=isinstance(v,tuple)
        n=self.node('VectorParameter' if vector else 'ScalarParameter',x,y,
                    default_value=u.LinearColor(*v,1.) if vector else float(v),
                    parameter_name=name,group=group,sort_priority=self.seq)
        self.seq+=1
        self.controls[name]=n
        return n

    def connect(self,start,node,pin):
        if isinstance(start,tuple): obj,output=start
        else: obj,output=start,''
        assert mel.connect_material_expressions(obj,output,node,pin),(self.m.get_name(),obj.get_name(),node.get_name(),pin,output)

    def sample(self,name,field,suffix,x,y,uv=None):
        s=self.node('TextureSampleParameter2D',x,y,parameter_name=name,
                    texture=self.textures[field][suffix],group='Maps',
                    sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+sampler[suffix]))
        if uv: self.connect(uv,s,'UVs')
        return s

    def fn(self,name,x,y,dim,code,**nodes):
        pins=[]
        for k in nodes:
            pin=u.CustomInput()
            pin.set_editor_property('input_name',k)
            pins.append(pin)
        expr=self.node('Custom',x,y,inputs=pins,code=code,description=name,
                       output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(dim)))
        for k,value in nodes.items(): self.connect(value,expr,k)
        return expr

    def apply(self,**pinout):
        for name,value in pinout.items():
            if isinstance(value,tuple): obj,output=value
            else: obj,output=value,''
            assert mel.connect_material_property(obj,output,getattr(u.MaterialProperty,'MP_'+name)),name
        assert lib.save_loaded_asset(self.m,False)
        return self.m


def master(folder,key,textures):
    g=Graph(folder,key,textures)
    lite=key=='Lite'
    if lite: key='Glass'
    p=g.parameter
    fn=g.fn
    if key=='Light':
        color=p('Tint',(1,1,1),-960,-200)
        power=p('Glow',5,-940,120)
        e=fn('Luminous diffuser',-466,277,3,'return Dye * Power;',Dye=color,Power=power)
        return g.apply(BASE_COLOR=color,EMISSIVE_COLOR=e,ROUGHNESS=p('Roughness',.36,-479,85))
    if key=='Contact':
        g.m.set_editor_properties(dict(material_domain=u.MaterialDomain.MD_DEFERRED_DECAL,blend_mode=u.BlendMode.BLEND_TRANSLUCENT))
        uv=fn('Room XY in centimetres',-1738,-45,2,'return (WorldP.xy-Center.xy)/max(Extent.xy,1.)+.5;',
              WorldP=g.node('WorldPosition',-2375,-251),Center=p('Center',(900,200,0),-2375,95),Extent=p('Extent',(2048,1024,0),-2375,410))
        opacity=fn('Baked contact',-594,166,1,'return saturate(Shade.r*Density);',
                Shade=g.sample('Contact','Transit','M',-1227,0,uv),Density=p('Density',.72,-1190,560))
        return g.apply(BASE_COLOR=p('Tint',(.008,.007,.006),-587,-180),OPACITY=opacity)
    if key=='Decal':
        g.m.set_editor_properties(dict(material_domain=u.MaterialDomain.MD_DEFERRED_DECAL,blend_mode=u.BlendMode.BLEND_TRANSLUCENT))
        uv=fn('U along Y, V down',-1810,-26,2,'return float2(UV.y,1.-UV.x);',UV=g.node('TextureCoordinate',-2250,-30,coordinate_index=0))
        alpha=fn('One channel per mark',-570,142,1,'return saturate(dot(Pattern, Channel)*Density);',
                Pattern=g.sample('Pattern','Leak','M',-1240,0,uv),
                Channel=p('Channel',(1.,0.,0.),-1240,395),Density=p('Density',.8,-1240,627))
        alpha=fn('Vary mineral marks by drainage',-129,485,1,
                 'return saturate(Alpha*(1.+Erosion*(Field.g+.32*Field.b-.62)));',Alpha=alpha,
                 Field=g.sample('Scatter','Aging','M',-916,899,fn('Map across panels',-1812,889,2,
                 'return float2(P.x+.69*P.y,P.z-.83*P.y)/371.;',P=g.node('WorldPosition',-2294,833))),
                 Erosion=p('Erosion',.9,-684,1444))
        return g.apply(BASE_COLOR=p('Tint',(.2,.12,.07),-614,-150),ROUGHNESS=p('Roughness',.52,-600,0),OPACITY=alpha)
    field={'Metal':'Steel','Polymer':'Rubber','Print':'Index','Glass':'Pane'}.get(key,key)
    uv=g.node('TextureCoordinate',-2620,-560,coordinate_index=0)
    pos=g.node('WorldPosition',-2865,107)
    if key in ['Wash','Tile','Cast']:
        world={'Wash':'float2(P.x+P.y,-P.z)','Tile':'float2(P.x,P.y)','Cast':'float2(P.x,P.y)'}[key]
        if key=='Cast':
            # Use the mesh UV on columns, beams and soffits. Macro coverage stays continuous.
            pass
        else:
            uv=fn('Centimetres to repeat',-2200,-596,2,f'return {world} / max(Span, 1.);',
                P=pos,Span=p('Span',320 if key=='Wash' else 200,-2650,-220,'Scale'))
    if key not in ('Wash','Tile','Print','Glass'):
        uv=fn('Pattern scale',-2250,-562,2,'return UV*Tile;',UV=uv,Tile=p('Repeat',1.,-2610,-357,'Scale'))
    bc=g.sample('Base',field,'BC',-1690,-1310,uv)
    orm=g.sample('ORM',field,'ORM',-1700,88,uv)
    base_n=g.sample('Normal',field,'N',-1690,604,uv)
    tint=p('Tint',(1,1,1),-1250,-1510)
    rough=p('RoughnessBias',0.,-1220,313)
    normal_scale=p('Relief',1.,-1030,753)
    color=fn('Linear tint',-996,-1180,3,'return Base * Dye;',Base=bc,Dye=tint)
    normal=fn('Normal strength',-472,657,3,'return normalize(float3(N.xy*Gain,N.z));',N=base_n,Gain=normal_scale)
    gloss=fn('Surface finish',-564,266,1,'return clamp(R+Bias,.06,.98);',R=(orm,'G'),Bias=rough)
    metal=(orm,'B')
    if key=='Glass':
        g.m.set_editor_properties(dict(blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
            translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE if lite else u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING))
        dirt=g.sample('Dust',field,'M',-1494,-621,uv)
        opacity=fn('Seals and dried cleaner',-462,-420,1,'return saturate(Minimum + Film * Streak.r);',
                   Minimum=p('Opacity',.055,-870,-840),Film=p('Film',.48,-923,-640),Streak=dirt)
        return g.apply(BASE_COLOR=color,ROUGHNESS=gloss,NORMAL=normal,OPACITY=opacity)
    if key=='Print':
        letters=g.sample('Letters','Pane','M',-1536,-649,uv)
        color=fn('Localised legend',-461,-811,3,'return lerp(Dye, float3(.79,.724,.54), saturate(Overlay.r * Enabled));',
                 Dye=color,Overlay=letters,Enabled=p('LettersActive',0.,-933,-476))
    if key not in ('Glass','Print'):
        local=fn('Micro tile',-2100,1012,2,'return UV * DetailScale;',
                 UV=uv,DetailScale=p('DetailScale',7.,-2397,1305,'Scale'))
        micro=g.sample('Detail','Pores','N',-1659,993,local)
        normal=fn('Whiteout detail',-136,905,3,
            'return normalize(float3(N.xy + Micro.xy * Strength, max(.12,N.z * lerp(1.,Micro.z,Strength))));',
            N=normal,Micro=micro,Strength=p('DetailStrength',.2,-896,1190))
    if key in ('Metal','Cast','Tile','Wash'):
        xform={'Tile':'float2(P.x,P.y)','Wash':'float2(P.x+P.y,-P.z)'}.get(key,'float2(P.x+P.y*.53,P.z+P.y*.84)')
        spread=fn('Independent wear coordinates',-2192,-179,2,'return '+xform+' / max(Period, 1.);',
                P=pos,Period=p('Period',997.,-2667,420,'Scale'))
        age=g.sample('Aging','Aging','M',-1680,-404,spread)
        wear=p('Wear',.85,-1399,-882)
        if key=='Wash':
            strata=g.sample('Strata','Wash','M',-1700,-857,uv)
            mask=fn('Gravity, old paint, kick height',-1034,-498,3,
                '''float spall=saturate((Weather.r+.38*Band.g-.963)*18.)*Band.r;
                float dirt=saturate((Weather.g-.20)*1.51)*(.18+.82*Band.b);
                float salt=saturate((Weather.b-.38)*1.5)*Band.g;
                return saturate(float3(spall,dirt,salt)*Intensity);''',Band=strata,Weather=age,Intensity=wear)
            color=fn('Exposed plaster and runoff',-453,-872,3,
                    '''float3 scuff=lerp(BC,float3(.374,.302,.197),Mask.r);
                    float seam=min(heights.y,1.-heights.y);
                    return scuff*(1.-.33*exp(-seam*17.))*(1.-.56*Mask.g-.19*Mask.b)*lerp(1.,float3(.83,.67,.46),Mask.g);''',
                    BC=color,Mask=mask,heights=fn('Finish bands',-1022,-1112,2,'return frac(UV);',UV=uv))
            gloss=fn('Damp sheen',-168,163,1,'return clamp(R+.28*Mask.r-.145*Mask.g+.11*Mask.b,.12,.95);',R=gloss,Mask=mask)
        if key=='Tile':
            m=fn('Different firing batches',-1013,-536,3,
                '''float2 cell=floor(P.xy / 20.);
                float seed=frac(52.982*frac(dot(cell,float2(.06711,.005837))));
                float glaze=smoothstep(.27,.86,Weather.b);
                return float3(seed,glaze*Intensity,Weather.r);''',P=pos,Weather=age,Intensity=wear)
            color=fn('Tile body',-502,-918,3,'return BC*(.88+.25*Batch.x)*(1.-.18*Batch.y);',BC=color,Batch=m)
            gloss=fn('Traffic polish',-150,58,1,'return clamp(R-.132*Batch.y-.032*Batch.z,.12,.94);',R=gloss,Batch=m)
        if key=='Cast':
            color=fn('Variation in formwork',-478,-741,3,'return BC*(1.-Intensity*.43*(Weather.g+Weather.b-.62));',
                     BC=color,Intensity=wear,Weather=age)
        if key=='Metal':
            edge=g.node('VertexColor',-1520,-686)
            m=fn('Paint loss at bevels and dust on top',-915,-496,3,
                '''float wear=smoothstep(.41,.88,Weather.r+.10*Weather.g)*Edge.r;
                float dust=saturate(Edge.g*.49*Weather.b);
                return float3(wear,dust,Weather.g)*Intensity;''',Edge=edge,Weather=age,Intensity=wear)
            color=fn('Rubbed steel',-443,-812,3,
                'return lerp(BC,float3(.328,.308,.265),Mask.r*.85)*(.986-.13*Mask.b)+Mask.g*float3(.047,.038,.03);',
                BC=color,Mask=m)
            metal=fn('Exposed substrate',-398,-293,1,'return saturate(max(Factor*M,Mask.r*.81)-.46*Mask.g);',
                    Factor=p('MetalScale',1,-835,-129),M=metal,Mask=m)
            gloss=fn('Dust and polish',-201,369,1,'return clamp(R-.126*Mask.r+.25*Mask.g,.083,.98);',R=gloss,Mask=m)
    return g.apply(BASE_COLOR=color,ROUGHNESS=gloss,METALLIC=metal,NORMAL=normal,AMBIENT_OCCLUSION=(orm,'R'))


def build(base,spec,textures):
    folder=base+'/Materials'
    parents={k:master(folder,k,textures) for k in titles}
    entries={}
    def instance(name,key,settings,maps):
        mi=asset(folder,'MI_'+name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
        mel.set_material_instance_parent(mi,parents[key])
        for k,q in settings.items():
            if type(q) in (list,tuple):
                ok=mel.set_material_instance_vector_parameter_value(mi,k,u.LinearColor(*q,1))
            else:
                ok=mel.set_material_instance_scalar_parameter_value(mi,k,q)
            assert ok,(name,k,q)
        for k,(source,suffix) in maps.items():
            assert mel.set_material_instance_texture_parameter_value(mi,k,textures[source][suffix]),(name,k)
        mel.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
        entries[name]=dict(parent=parents[key].get_name(),values=settings,
                           maps={k:'T_'+source+'_'+suffix for k,(source,suffix) in maps.items()})
    for name,mat in spec['materials'].items():
        key,kind=mat['shader'],mat['source']
        options=dict(Tint=mat['tint'])
        maps={}
        if key=='Light':
            options['Glow']=mat['glow']
        else:
            options['RoughnessBias']=mat['roughness']
            options['Relief']=.73 if key in ('Glass','Metal','Wash') else .89
            maps=dict(Base=(kind,'BC'),ORM=(kind,'ORM'),Normal=(kind,'N'))
            if key not in ('Glass','Print'):
                options['DetailStrength']=mat['detail']
                options['DetailScale']=spec['fields'][kind]['span']/20
                maps['Detail']=('Pores','N')
            if key=='Glass':
                options.update(Opacity=.048,Film=.424)
                maps['Dust']=(kind,'M')
            if key in ('Tile','Wash','Metal','Cast'):
                options.update(Wear=mat['wear'],Period=997 if key!='Metal' else 157)
                maps['Aging']=('Aging','M')
            if key=='Wash': maps['Strata']=(kind,'M')
            if key=='Metal': options['MetalScale']=mat['metal']
        instance(name,key,options,maps)
        if key=='Glass': instance('PaneLite','Lite',options,maps)
    for name,(kind,channel,tint,r,alpha) in decals.items():
        instance(name,'Decal',dict(Tint=tint,Roughness=r,Density=alpha,Channel=channel,Erosion=1.44 if kind=='Leak' else .6),
                 dict(Pattern=(kind,'M'),Scatter=('Aging','M')))
    instance('Ground','Contact',dict(Tint=(.008,.007,.006),Center=(900,200,0),Extent=(2048,1024,0),Density=.76),
             dict(Contact=('Transit','M')))
    return entries

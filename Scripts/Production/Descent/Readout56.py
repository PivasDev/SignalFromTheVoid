"""Two parameter-driven LCD windows. All characters are cells drawn from FText.
No timers, random sources, tuning rules or saved state live in these materials.
"""
import json
import math
import unreal as u
import Rig56 as r
import Stencils56
from VectorArt56 import ATLAS, PIVOTS

KIT='Vector'
DEST=r.path_for(KIT)
SLOTS=['M_Vector','M_VectorInk','MI_VectorLive','MI_VectorMemo']

# The top row selects a mode word. The middle shows channel and session m:ss.
# The lower pair of rails shares the same time base on the two windows. Offsets
# are supplied by the presenter, in [0,1] of the clip, or -1 for no onset.
LCD=r"""
float2 uv = saturate(UV);
float digit = -1;
float2 glyphPos = 0;
float stretch = 1;
float channel = clamp(floor(Channel + .5), 0, 99);
float minutes = fmod(floor(Seconds/60),10);
float seconds = fmod(floor(Seconds),60);
float valid = step(.5, channel);
float ink = 0;
if (uv.y < .235)
{
    digit = Memo > .5 ? (valid > .5 ? 29 : 31) : (32 + clamp(floor(Mode+.5),0,2));
    glyphPos = (uv-float2(.03,.012))/float2(.94,.215);
    stretch = Memo > .5 ? 1 : .79;
}
else if (uv.y < .63)
{
    if (uv.x < .51)
    {
        int col = (uv.x < .265) ? 0 : 1;
        digit = valid > .5 ? (16+(col==0 ? floor(channel/10) : fmod(channel,10))) : 27;
        glyphPos = (uv-float2(.034+col*.232,.224))/float2(.228,.427);
        stretch = .169;
    }
    else if (valid>.5 && uv.x>=.523 && uv.x<.963)
    {
        float col = floor((uv.x-.523)/.11);
        digit = col < 1 ? 16+minutes : (col<2 ? 26 : (col<3 ? 16+floor(seconds*.1) : 16+fmod(seconds,10)));
        glyphPos=(uv-float2(.523+.11*col,.40))/float2(.11,.205);
        stretch=.175;
        float band = floor((uv.x-.53)*18.);
        ink = step(.53,uv.x)*step(uv.x,.97)*step(.27,uv.y)*step(uv.y,.351)*
              step(.14,frac((uv.x-.53)*18.))*lerp(.19,1.,step(band+.48,PowerLevel*8.));
    }
}
else
{
    float dx = abs(uv.x-.5);
    float dy = abs(uv.y-.791);
    float p = (uv.x-.07)/.86;
    float4 a = abs(PulsesA-p);
    float4 b = abs(PulsesB-p);
    float4 pair = min(a,b);
    float gap = min(min(pair.x,pair.y),min(pair.z,pair.w));
    float bars = step(dy, .147) * (1.-smoothstep(.012,.024,gap))*valid;
    float ticks = step(dy,.044)*step(.82,frac(p*12.));
    ink = step(dx,.442) * max(max(.31*ticks,bars),step(dy,.012)*.59);
}
if (digit >= 0. && all(glyphPos>=0.) && all(glyphPos<=1.))
{
    float2 cell = float2(fmod(digit,4.),floor(digit/4.));
    float2 coord=(cell+float2(.5+(glyphPos.x-.5)*stretch,glyphPos.y))/float2(4,16);
    ink=max(ink, Texture2DSampleLevel(Glyph,GlyphSampler,coord,0.0).r);
}
float3 light = lerp(float3(.33,.86,.55),float3(1.,.607,.203),Memo);
float fade = .90+.10*saturate(uv.y*8.) - .09*saturate((abs(uv.x-.5)-.44)*16.);
float3 glass = float3(.005,.009,.007);
return glass + Lit*fade*light*(.052+6.21*ink);
"""


def display(texture):
    mat=r.material(KIT,'M_VectorLCD')
    settings=[('UV',r.node(mat,'TextureCoordinate',-1050,-470)),
              ('Glyph',r.node(mat,'TextureObjectParameter',-1050,-302,parameter_name='Atlas',texture=texture,
                              sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS))]
    params={'Lit':0.,'Memo':0.,'Channel':0.,'Seconds':0.,'PowerLevel':0.,'Mode':0.}
    for i,(name,default) in enumerate(params.items()):
        settings.append((name,r.node(mat,'ScalarParameter',-1040,25+i*164,parameter_name=name,default_value=default)))
    for i,name in enumerate(('PulsesA','PulsesB')):
        item=r.node(mat,'VectorParameter',-1040,1040+i*328,parameter_name=name,
                    default_value=u.LinearColor(-1,-1,-1,-1))
        # VectorParameter's default output is RGB. Reunite its fourth component.
        values=r.node(mat,'AppendVector',-740,1040+i*328)
        r.connect(item,'A',values)
        r.connect(item,'B',values,'A')
        settings.append((name,values))
    inputs=[]
    for name,_ in settings:
        pin=u.CustomInput()
        pin.set_editor_property('input_name',name)
        inputs.append(pin)
    panel=r.node(mat,'Custom',-443,17,inputs=inputs,code=LCD,description='D17 glass',
                 output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
    for name,src in settings:
        r.connect(src,name,panel)
    assert r.mel.connect_material_property(panel,'',r.prop.MP_EMISSIVE_COLOR)
    for i,(prop,val) in enumerate(((r.prop.MP_SPECULAR,.17),(r.prop.MP_ROUGHNESS,.275))):
        assert r.mel.connect_material_property(r.node(mat,'Constant',-236,-284+i*132,r=val),'',prop)
    glass=r.node(mat,'Constant3Vector',-274,-471,constant=u.LinearColor(.01,.021,.015,1.))
    assert r.mel.connect_material_property(glass,'',r.prop.MP_BASE_COLOR)
    r.finish(mat)
    return [r.instance(KIT,name,mat,dict(Memo=i,Lit=0.)) for i,name in enumerate(SLOTS[2:])]


def verify():
    spec=json.loads((r.OUT/KIT/'Vector.json').read_text(encoding='utf8'))
    assert spec['tri']<=16000 and spec['slots']==SLOTS and abs(spec['dialDiameter']-3)<.001
    assert spec['windows']==[[3.8,3.]]*2 and list(spec['size'])==[10,5,18]
    poses=r.verify(KIT,SLOTS,spec['size'])
    assert set(poses)==set(PIVOTS)
    for name,(x,y,z) in PIVOTS.items():
        assert math.dist(poses[name].translation.to_tuple(),(x,-y,z))<.001,name
    for i,name in enumerate(SLOTS[2:]):
        mi=r.asset(DEST+'/Materials/'+name)
        assert r.mel.get_material_instance_scalar_parameter_value(mi,'Lit')==0.
        assert r.mel.get_material_instance_scalar_parameter_value(mi,'Memo')==i
    print('SFV56 PASS Vector',len(poses),'bones',len(ATLAS),'labels')


def bake(world,font,lettering,atlas,step):
    if step=='vector-check':
        verify()
        return
    if step=='vector-mesh':
        r.import_mesh(KIT,[r.asset(DEST+'/Materials/'+name) for name in SLOTS])
        verify()
        return
    if step=='vector-lcd':
        display(r.asset(DEST+'/Textures/T_VectorLabels_M'))
        verify()
        return
    texts=lettering((ATLAS,))
    tex=atlas(world,DEST+'/Textures/T_VectorLabels_M',ATLAS,texts,font)
    ink=r.finish(Stencils56.material(tex,'M_VectorInk',DEST+'/Materials',(.84,.72,.48)))
    body=r.skin(KIT,r.palette(KIT))
    r.import_mesh(KIT,[body,ink,*display(tex)])
    verify()

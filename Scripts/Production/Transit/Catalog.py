"""Offline JSON data as a local script, so file:// works on both development hosts."""
import json
from Run import ART,DOC
from Delivery import read,write
from collections import Counter
CHECK=DOC/'Checks'
def generate():
    spec=read(ART/'Modules.json')
    layout=read(ART/'Layout.json')
    ue=read(CHECK/'UnrealCheck.json')
    rules=read(CHECK/'Intersections.json')
    fr=read(CHECK/'Capture.json')
    mat=read(ART/'Instances.json')
    out=dict(groups=spec['groups'],items=[],fields={},instances=mat,usage=layout['counts'],images={})
    for key,item in spec['assets'].items():
        ueItem=ue['meshes'][key]
        img=DOC/'Plates'/(key+'.png')
        assert img.stat().st_size>1000
        item['sockets']={k:[round(n,3) for n in v] for k,v in item['sockets'].items()}
        info=dict(key=key,count=layout['counts'].get(key,0),dim=[round(b-a,2) for a,b in zip(*ueItem['size'])],
            lod=[l['tri'] for l in ueItem['lods']],slots=item['lods'][0]['slots'],
            **{k:item[k] for k in ('group','purpose','title','sockets','pivot','step')},
            lm=ueItem['lightmap'],change=round(ueItem['screens'][-1],4),blocks=ueItem['collision'])
        out['items'].append(info)
    data=out['items']
    for name in ('Wash','Cast','Steel','Coat','Tile','Rubber','Pane','Resin','Cord'):
        meta=spec['materials'][name]
        out['fields'][name]=dict(title=meta['label'],span=spec['fields'][name]['span'],parent=mat[name]['parent'],
            maps={ch:'T_'+name+'_'+ch for ch in spec['fields'][name]['maps']},
            variants=[k for k,m in mat.items() if m['maps'].get('Base')=='T_'+name+'_BC'])
    for key,records in fr.items():
        out['images'][key]={k:r['path'] for k,r in records.items() if 'path' in r}
    def totals(limit):
        return dict(library=sum(x['lod'][limit] for x in data),
                    corridor=sum(x['lod'][limit]*x['count'] for x in data),
                    sections=sum(len(ue['meshes'][x['key']]['lods'][limit]['sections'])*x['count'] for x in data))
    def memory(r):
        # The estimate assumes BC1 for opaque RGB/masks, BC5 for normals, all mip levels.
        w,h=r['size']
        count=0
        while True:
            count+=((w+3)//4)*((h+3)//4)*(16 if r['compression']=='TC_NORMALMAP' else 8)
            if max(w,h)==1: return count
            w,h=max(1,w//2),max(1,h//2)
    metrics=dict(groups=dict(Counter(x['group'] for x in data)),units='cm',collision=sum(x['blocks'] for x in data),
        points=sum(len(x['sockets']) for x in data),interactions=len(rules['controls']),checks=rules['partitionsAndJoints'],
        anchors=rules['anchors'],largestBoundsError=max(x['boundsError'] for x in ue['meshes'].values()),
        materials=len(ue['materials']),instances=len(mat),textures=len(ue['textures']),
        estimateAllMipsMiB=round(sum(map(memory,ue['textures'].values()))/1048576,3),
        all=totals(0),far=totals(-1),slots=max(len(x['slots']) for x in data),
        models=len(data),lod1=sum(len(x['lod'])>1 for x in data),objects=sum(layout['counts'].values()),
        decals=len(layout['decals']),lights=len(read(ART/'Lights.json')),gauge=rules['gauge'])
    write(CHECK/'Summary.json',metrics)
    out['summary']=metrics
    out['performance']={}
    if (CHECK/'Performance.json').is_file():
        for key,entry in read(CHECK/'Performance.json').items():
            out['performance'][key]=[entry['fps'],entry['wall']['p95'],entry['gpu']['p95'],entry['vram']['max'],entry['overbudget']['max']]
    script='const TRANSIT = '+json.dumps(out,ensure_ascii=False,separators=(',',':'))+';\n'
    (DOC/'TransitData.js').write_text(script,encoding='utf8',newline='\n')
    print('Transit',metrics)
if __name__=='__main__': generate()

"""Promote exactly the reviewed modules, not an entire working directory."""
import json,shutil
from Run import ROOT,LAB,ART,DOC,REL,sha,guard


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')


def copy(p,q):
    assert p.is_file() and not p.is_symlink()
    q.parent.mkdir(parents=True,exist_ok=True)
    if p.suffix=='.json' and q.is_relative_to(ART):
        # Hash the same bytes that survive a Git checkout on either platform.
        canonical=p.read_bytes().replace(b'\r\n',b'\n')
        if not q.exists() or q.read_bytes()!=canonical:
            q.write_bytes(canonical)
        assert q.read_bytes()==canonical and read(q)==read(p)
    else:
        if not q.exists() or sha(p)!=sha(q): shutil.copyfile(p,q)
        assert sha(p)==sha(q)


def deliver():
    guard()
    spec=read(LAB/'Modules.json')
    mods=spec['assets']
    ue=read(LAB/'UnrealCheck.json')
    mesh=read(LAB/'BlenderCheck.json')
    layout=read(LAB/'Layout.json')
    placed=read(LAB/'Placed.json')
    seams=read(LAB/'Intersections.json')
    assert not mesh['failures'] and not seams['issues'] and not seams['coincident']
    assert set(mods)==set(ue['meshes']) and set(layout['counts'])==set(mods)-{'Metre'}
    assert len(layout['items'])==len(placed['actors'])==seams['objects']
    assert sorted('MI_'+r['key'] for r in layout['decals'])==sorted(placed['marks'])
    assert read(LAB/'Contact/Bake.json')['layout']==sha(LAB/'Layout.json')
    assert read(LAB/'Contact/Bake.json')['sha256']==sha(LAB/'Contact/T_Transit_M.png')
    for name in ['TransitKit.blend','TransitHall.blend','Modules.json','Layout.json','Instances.json',
                 'Lights.json','Textures/Faces.json','Textures/Surfaces.json','Contact/Bake.json','Contact/T_Transit_M.png']:
        copy(LAB/name,ART/name)
    for key,asset in mods.items():
        for i,_ in enumerate(asset['lods']):
            name='SM_'+key+('_LOD1' if i else '')
            assert name in mesh['objects']
            f='FBX/'+name+'.fbx'
            copy(LAB/f,ART/f)
        f='Plates/'+key+'.png'
        copy(LAB/f,DOC/f)
    for k,field in spec['fields'].items():
        for channel,m in field['maps'].items():
            f='Textures/T_'+k+'_'+channel+'.png'
            assert sha(LAB/f)==m['sha256']
            copy(LAB/f,ART/f)
    expected={'Maps/L_TransitTest.umap'}
    expected.update('Meshes/SM_'+k+'.uasset' for k in mods)
    expected.update('Textures/'+k+'.uasset' for k in ue['textures'])
    expected.update('Materials/'+k+'.uasset' for k in (*ue['materials'],*ue['instances']))
    for f in sorted(expected):
        copy(LAB/REL/f,ART/'Unreal59'/REL/f)
    for folder in (LAB/REL,ART/'Unreal59'/REL):
        actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
        assert actual==expected,actual^expected
    checks=DOC/'Checks'
    for f in ['UnrealCheck.json','BlenderCheck.json','Intersections.json','Placed.json']:
        copy(LAB/f,checks/f)
    info={p.relative_to(ART).as_posix():sha(p) for p in sorted(ART.rglob('*')) if p.is_file() and p.name not in ('.gitattributes','Manifest.json')}
    write(ART/'Manifest.json',dict(source='SFV-017 / 018 / 019',owner='RTX 5070',
        project='Signal From The Void',branch='feature/production-environment',
        base='3a46e54d514e8d1b8c76f79068d189d0d35d3e69',requirements='ac16bcdd4e38d528f59daa21db8a69845b9f3440',
        engine=ue['engine'],units='cm',blender='5.3.1',files=info))
    print('Transit',len(info),'files,',len(expected),'packages')
if __name__=='__main__': deliver()

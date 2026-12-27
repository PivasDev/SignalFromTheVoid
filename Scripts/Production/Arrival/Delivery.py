"""Publish only generated source assets and audited lab content locally. No network operations."""
import hashlib,subprocess,shutil
from Run import ART,DOC,HERE,ROOT,LAB,REL,BASE,CORE,read,write,sha,guard

def copy(p,q):
    q.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(p,q)
    assert sha(p)==sha(q)
def check_contracts():
    seen={}
    for filename in ['Interaction/SFVInteraction.h','Interaction/SFVUsePoint.cpp','Interaction/SFVUsePoint.h','Production/Interaction/SFVAction.h']:
        ref='Source/SignalFromTheVoid/Private/'+filename
        src=subprocess.check_output(['git','show',CORE+':'+ref],cwd=ROOT)
        local=(LAB/'Source/Arrival01'/filename.split('/')[-1]).read_bytes()
        normalized=local.replace(b'\r\n',b'\n')
        assert normalized==src.replace(b'\r\n',b'\n'),filename
        seen[filename]=hashlib.sha256(normalized).hexdigest()
    return seen
def build():
    guard()
    ART.mkdir(exist_ok=True)
    verified=read(LAB/'Verified.json')
    models=read(LAB/'Modules.json')['assets']
    layout=read(LAB/'Layout.json')
    assert set(verified['meshes'])==set(models) and verified['points']==layout['points']
    assert verified['actors']==len(layout['items'])
    assert 'ARRIVAL packed '+str(verified['actors'])+' ' in (LAB/'assemble.log').read_text(errors='replace')
    for key in ('Arrival01.blend','Layout.json','Lights.json','Modules.json'):copy(LAB/key,ART/key)
    for model,m in models.items():
        for lod in range(len(m['lods'])):
            f='FBX/SM_'+model+('_LOD1' if lod else '')+'.fbx'
            copy(LAB/f,ART/f)
    for p in sorted((LAB/'Textures').glob('*')):
        if p.suffix in ('.png','.json'):copy(p,ART/'Textures'/p.name)
    types={'SM':'StaticMesh','MI':'MaterialInstanceConstant','T':'Texture2D','L':'World'}
    listing=['Package,Class,LicenseId']
    for p in sorted((LAB/REL).rglob('*')):
        if p.is_file():
            assert p.suffix in ('.uasset','.umap')
            copy(p,ART/'Unreal59'/p.relative_to(LAB))
            cls=types[p.stem.split('_')[0]]
            listing.append(','.join([BASE+'/'+p.relative_to(LAB/REL).with_suffix('').as_posix(),cls,'SFV-020' if cls=='StaticMesh' else 'SFV-022' if cls=='World' else 'SFV-021']))
    assert len(listing)==69
    (ART/'Packages.csv').write_text('\n'.join(listing)+'\n',newline='\n')
    checks=DOC/'Checks'
    copy(LAB/'Verified.json',checks/'Verified.json')
    assert not read(LAB/'Clearance.json')['contacts']
    copy(LAB/'Clearance.json',checks/'Clearance.json')
    inputs=check_contracts()
    deps={}
    for name in ['Transit','Checkpoint','Arrival']:
        folder=ART.parent/name/'Unreal59'
        for p in sorted(folder.rglob('*')):
            if p.is_file() and (p.suffix!='.umap' or name=='Arrival'):
                key=p.relative_to(folder).as_posix()
                assert sha(p)==sha(LAB/key),key
                deps[key]=sha(p)
    files={p.relative_to(ART).as_posix():sha(p) for p in sorted(ART.rglob('*')) if p.is_file() and p.name!='Manifest.json'}
    write(ART/'Manifest.json',dict(core=CORE,contracts=inputs,environmentBase='c24523d',engine=verified['engine'],
          materials='Transit + Post01 + Arrival',packages=deps,files=files))
    print('ARRIVAL handoff',len(files),len(deps),'checked files and packages')
if __name__=='__main__':build()

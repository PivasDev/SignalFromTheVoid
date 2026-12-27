"""Unreal Python commandlet entry point. Never open or mutate the game project."""
import json,sys,os
from pathlib import Path
import unreal as u
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from Run import PROJECT,LAB,REL,MAP,guard
guard()
actual=Path(u.Paths.convert_relative_path_to_full(u.Paths.get_project_file_path())).resolve()
assert actual==PROJECT and u.SystemLibrary.get_engine_version().startswith('5.9.')
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_content_dir())).resolve()==LAB/'Content'
base='/Game/'+REL.relative_to('Content').as_posix()
step=os.environ['TRANSIT_STEP']
modules=json.loads((LAB/'Modules.json').read_text(encoding='utf8'))
reader=u.get_default_object(u.StaticMeshEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
lib=u.EditorAssetLibrary
load=lib.load_asset
save=lib.save_loaded_asset
if step=='api':
    report={}
    for typ in ['StaticMesh','StaticMeshEditorSubsystem','StaticMeshSocket','StaticMeshComponent','MaterialExpressionVectorParameter','MaterialExpressionWorldPosition','MaterialExpressionTextureSampleParameter2D','MaterialExpressionVertexColor','MaterialExpressionCustom','MaterialExpressionTextureObjectParameter','MaterialExpressionComponentMask','MaterialExpressionAppendVector','MaterialExpressionConstant3Vector','MaterialExpressionCustomPrimitiveData','MaterialExpressionTextureCoordinate','MaterialExpressionScalarParameter','Material','DecalComponent','EditorLevelLibrary','FbxStaticMeshImportData','StaticMeshSourceModel','StaticMeshLODSettings','NavigationSystemV1','EditorLoadingAndSavingUtils','NavMeshBoundsVolume','Actor','MaterialExpressionMaterialFunctionCall']:
        t=getattr(u,typ,None)
        report[typ]=None if not t else dict(properties=t.__doc__,methods={k:(getattr(t,k).__doc__ or '')[:420] for k in dir(t) if any(s in k for s in ('socket','primitive_data','lod','uv','build','navi','mesh','custom','volume','decal'))})
    (LAB/'Api.json').write_text(json.dumps(report,indent=2))
else:
    import hashlib
    baked=json.loads((LAB/'Contact/Bake.json').read_text())
    assert baked['layout']==hashlib.sha256((LAB/'Layout.json').read_bytes()).hexdigest(),'Bake contacts for this layout first'
    assert baked['sha256']==hashlib.sha256((LAB/'Contact/T_Transit_M.png').read_bytes()).hexdigest()
    modules['fields']['Transit']=dict(span=2048,maps=dict(M=baked))
    from UnrealKit import process
    if step in ('verify','relink'):
        u.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([base],True)
    process(step,base,modules)

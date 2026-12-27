using UnrealBuildTool;

public class Transit01EditorTarget : TargetRules
{
    public Transit01EditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Transit01");
    }
}

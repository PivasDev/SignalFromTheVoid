using UnrealBuildTool;

public class Arrival01EditorTarget : TargetRules
{
    public Arrival01EditorTarget(TargetInfo target) : base(target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Arrival01");
    }
}

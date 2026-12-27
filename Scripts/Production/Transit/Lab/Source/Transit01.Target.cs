using UnrealBuildTool;

public class Transit01Target : TargetRules
{
    public Transit01Target(TargetInfo target) : base(target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Transit01");
    }
}

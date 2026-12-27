using UnrealBuildTool;

public class Arrival01Target : TargetRules
{
    public Arrival01Target(TargetInfo target) : base(target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Arrival01");
    }
}

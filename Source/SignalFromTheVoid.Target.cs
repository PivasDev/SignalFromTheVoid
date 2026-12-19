using UnrealBuildTool;

public class SignalFromTheVoidTarget : TargetRules
{
    public SignalFromTheVoidTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_6;
        ExtraModuleNames.Add("SignalFromTheVoid");
    }
}

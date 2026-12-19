using UnrealBuildTool;

public class SignalFromTheVoidEditorTarget : TargetRules
{
    public SignalFromTheVoidEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V5;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_6;
        ExtraModuleNames.Add("SignalFromTheVoid");
    }
}

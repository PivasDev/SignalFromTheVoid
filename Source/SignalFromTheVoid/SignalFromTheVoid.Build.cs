using UnrealBuildTool;

public class SignalFromTheVoid : ModuleRules
{
    public SignalFromTheVoid(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "AIModule", "AssetRegistry" });
        if (Target.Configuration == UnrealTargetConfiguration.Development)
        {
            // Timing and texture counters for the rendered lab benchmark.
            PrivateDependencyModuleNames.AddRange(new[] { "RenderCore", "RHI" });
        }
        if (Target.bBuildEditor)
        {
            // Only the isolated navigation test builds temporary Recast data.
            PrivateDependencyModuleNames.Add("NavigationSystem");
        }
    }
}

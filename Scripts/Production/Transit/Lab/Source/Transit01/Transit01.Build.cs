using UnrealBuildTool;

public class Transit01 : ModuleRules
{
    public Transit01(ReadOnlyTargetRules target) : base(target)
    {
        if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");
        PrivateDependencyModuleNames.AddRange(new[] { "Slate", "SlateCore" });
        if (Target.Platform == UnrealTargetPlatform.Win64) PublicSystemLibraries.Add("dxgi.lib");
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "RHI", "RenderCore", "NavigationSystem", "AIModule" });
    }
}

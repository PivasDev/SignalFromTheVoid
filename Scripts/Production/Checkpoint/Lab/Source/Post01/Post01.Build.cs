using UnrealBuildTool;

public class Post01 : ModuleRules
{
    public Post01(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "RHI", "RenderCore" });
    }
}

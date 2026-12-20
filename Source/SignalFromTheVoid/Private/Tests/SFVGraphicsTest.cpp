#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "Graphics/SFVGraphicsSubsystem.h"
#include "Engine/GameInstance.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVGraphicsTest, "SFV.Prototype.Graphics",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVGraphicsTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    auto* Graphics = World->GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>();
    const auto Before = Scalability::GetQualityLevels();
    auto Low = Graphics->Preset(ESFVGraphicsPreset::Economy);
    auto High = Graphics->Preset(ESFVGraphicsPreset::High);
    TestFalse(TEXT("Reject invalid timeout"), Graphics->Preview(Low, -1.f));
    TestTrue(TEXT("Preview economy"), Graphics->Preview(Low));
    const auto Economy = Scalability::GetQualityLevels();
    TestTrue(TEXT("Lower screen scale and shadows"), Economy.ResolutionQuality == 85.f && Economy.ShadowQuality == 0);
    TestTrue(TEXT("Preview next without accepting"), Graphics->Preview(High));
    TestTrue(TEXT("Quality switched"), Scalability::GetQualityLevels().ShadowQuality == 2);
    Graphics->Revert();
    TestTrue(TEXT("Restores entire starting profile"), Scalability::GetQualityLevels() == Before);
    Low.Shadows = -10;
    Low.ResolutionPercent = 152.f;
    Graphics->Preview(Low);
    Graphics->Confirm();
    TestFalse(TEXT("Confirmation ends preview"), Graphics->IsPreviewing());
    const auto Confirmed = Scalability::GetQualityLevels();
    TestTrue(TEXT("Validated custom profile"), Confirmed.ShadowQuality == 0 && Confirmed.ResolutionQuality == 100.f);
    Graphics->Preview(High, .25f);
    AddCommand(new FDelayedFunctionLatentCommand([this, Before, Confirmed, Weak = MakeWeakObjectPtr(Graphics)]()
    {
        TestTrue(TEXT("Timeout restores last confirmed settings"),
            Weak.IsValid() && !Weak->IsPreviewing() && Scalability::GetQualityLevels() == Confirmed);
        if (Weak.IsValid()) Weak->Revert();
        Scalability::SetQualityLevels(Before);
    }, .7f));
    return true;
}

#endif

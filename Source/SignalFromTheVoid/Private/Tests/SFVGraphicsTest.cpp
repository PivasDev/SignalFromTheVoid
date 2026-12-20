#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "Graphics/SFVGraphicsSubsystem.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "UnrealClient.h"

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

    // Exercise the player bindings as well as the subsystem. A press and a
    // release must land on different input frames, even on a slow GPU.
    const auto Owner = MakeWeakObjectPtr(World->GetFirstPlayerController());
    const auto Key = [Owner](FKey Button, bool bDown)
    {
        if (Owner.IsValid()) Owner->InputKey(FInputKeyEventArgs::CreateSimulated(Button,
            bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    const auto Weak = MakeWeakObjectPtr(Graphics);
    AddCommand(new FDelayedFunctionLatentCommand([Key]() { Key(EKeys::F6, true); }, .15f));
    AddCommand(new FDelayedFunctionLatentCommand([this, Key, Weak]()
    {
        Key(EKeys::F6, false);
        TestTrue(TEXT("F6 opens preview"), Weak.IsValid() && Weak->IsPreviewing());
        if (FParse::Param(FCommandLine::Get(), TEXT("SFVScreenshots")))
            FScreenshotRequest::RequestScreenshot(TEXT("ProfilePrompt.png"), false, false);
    }, .2f));
    AddCommand(new FDelayedFunctionLatentCommand([Key]() { Key(EKeys::F8, true); }, .2f));
    AddCommand(new FDelayedFunctionLatentCommand([this, Key, Weak, Before]()
    {
        Key(EKeys::F8, false);
        TestTrue(TEXT("F8 cancels preview"), Weak.IsValid() && !Weak->IsPreviewing()
            && Scalability::GetQualityLevels() == Before);
        Key(EKeys::F6, true);
    }, .2f));
    AddCommand(new FDelayedFunctionLatentCommand([this, Key, Weak]()
    {
        Key(EKeys::F6, false);
        TestTrue(TEXT("Second preview"), Weak.IsValid() && Weak->IsPreviewing());
        Key(EKeys::F7, true);
    }, .2f));
    AddCommand(new FDelayedFunctionLatentCommand([this, Key, Weak, Before]()
    {
        Key(EKeys::F7, false);
        TestTrue(TEXT("F7 accepts preview"), Weak.IsValid() && !Weak->IsPreviewing());
        if (Weak.IsValid()) Weak->Revert();
        Scalability::SetQualityLevels(Before);
    }, .2f));
    return true;
}

#endif

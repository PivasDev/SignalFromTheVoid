#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVViewfinderTest, "SFV.Prototype.Viewfinder",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVViewfinderTest::RunTest(const FString& Parameters)
{
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* PC = World ? Cast<ASFVPlayerController>(World->GetFirstPlayerController()) : nullptr;
    auto* Pawn = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    auto* Lens = Pawn ? Pawn->FindComponentByClass<UCameraComponent>() : nullptr;
    if (!TestNotNull(TEXT("Possessed camera"), Lens)) return false;
    const auto Player = MakeWeakObjectPtr(Pawn);
    const bool bInitialLight = Pawn->IsFlashlightOn();
    const float Walk = Pawn->GetCharacterMovement()->MaxWalkSpeed;
    const float FOV = Lens->FieldOfView;
    const auto Key = [Owner = MakeWeakObjectPtr(PC)](FKey Button, bool bDown)
    {
        if (Owner.IsValid()) Owner->InputKey(FInputKeyEventArgs::CreateSimulated(Button,
            bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    const auto After = [this, Player](TFunction<void()> Action, float Delay = .22f)
    {
        AddCommand(new FDelayedFunctionLatentCommand([this, Player, Action = MoveTemp(Action)]()
        {
            if (Player.IsValid()) Action();
            else AddError(TEXT("Lost player during viewfinder test."));
        }, Delay));
    };
    const auto Capture = [](const TCHAR* Name)
    {
        if (FParse::Param(FCommandLine::Get(), TEXT("SFVScreenshots")))
            FScreenshotRequest::RequestScreenshot(Name, false, false);
    };

    After([Key]() { Key(EKeys::C, true); });
    After([this, Player, Key, Lens, FOV]()
    {
        TestTrue(TEXT("C raises the camera"), Player->IsCamcorderRaised() && !Player->IsNightVisionOn()
            && Lens->FieldOfView < FOV);
        Key(EKeys::C, false);
        Key(EKeys::LeftMouseButton, true);
    });
    After([this, Player, Key, Lens]()
    {
        TestTrue(TEXT("Hold to zoom"), Player->GetZoom() > .5f && Lens->FieldOfView < 60.f);
        Key(EKeys::LeftMouseButton, false);
        Key(EKeys::N, true);
    }, .45f);
    After([this, Player, Key, Lens, Capture]()
    {
        TestTrue(TEXT("IR illuminator replaces the visible light"), Player->IsNightVisionOn()
            && !Player->IsFlashlightOn() && Lens->PostProcessBlendWeight > .75f);
        TestTrue(TEXT("Battery drains and zoom releases"), Player->GetBattery() < 1.f && Player->GetZoom() < .2f);
        Capture(TEXT("RelayIR.png"));
        Key(EKeys::N, false);
        Key(EKeys::C, true);
    }, .65f);
    After([this, Player, Key]()
    {
        TestFalse(TEXT("Lowering camera turns IR off"), Player->IsCamcorderRaised() || Player->IsNightVisionOn());
        Key(EKeys::C, false);
        Key(EKeys::N, true);
    });
    After([this, Player, Key]()
    {
        TestTrue(TEXT("N raises the camera directly"), Player->IsCamcorderRaised() && Player->IsNightVisionOn());
        Key(EKeys::N, false);
        Key(EKeys::F, true);
        Key(EKeys::LeftShift, true);
    });
    After([this, Player, Walk, Key]()
    {
        TestTrue(TEXT("F restores the visible beam"), Player->IsFlashlightOn() && !Player->IsNightVisionOn());
        TestTrue(TEXT("Shift permits faster movement"), Player->GetCharacterMovement()->MaxWalkSpeed > Walk);
        Key(EKeys::F, false);
        Key(EKeys::C, true);
        Key(EKeys::LeftControl, true);
    });
    After([this, Player, Walk, Key]()
    {
        TestTrue(TEXT("Quiet walk overrides sprint"), Player->IsSneaking()
            && Player->GetCharacterMovement()->MaxWalkSpeed < Walk);
        Key(EKeys::C, false);
        Key(EKeys::LeftControl, false);
        Key(EKeys::LeftShift, false);
    });
    After([this, Player, bInitialLight, Walk, Lens, FOV]()
    {
        Player->SetFlashlightOn(bInitialLight);
        TestTrue(TEXT("Returns to normal movement and view"), !Player->IsCamcorderRaised()
            && !Player->IsSneaking() && Player->GetCharacterMovement()->MaxWalkSpeed == Walk
            && FMath::IsNearlyEqual(Lens->FieldOfView, FOV, .2f));
    }, .55f);
    return true;
}

#endif

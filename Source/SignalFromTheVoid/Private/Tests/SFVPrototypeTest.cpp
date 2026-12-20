#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVPrototypeTest, "SFV.Prototype.Controls",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVPrototypeTest::RunTest(const FString& Parameters)
{
    UWorld* World = GEngine->GetCurrentPlayWorld();
    if (!World || !World->GetMapName().EndsWith(TEXT("L_Relay")))
    {
        AddError(TEXT("Run this test in L_Relay using -game."));
        return false;
    }

    auto* PC = Cast<ASFVPlayerController>(World->GetFirstPlayerController());
    auto* Player = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    if (!TestNotNull(TEXT("Possessed SFV character"), Player))
    {
        return false;
    }
    auto* Camera = Player->FindComponentByClass<UCameraComponent>();
    auto* Lamp = Player->FindComponentByClass<USpotLightComponent>();
    if (!TestNotNull(TEXT("Camera"), Camera) || !TestNotNull(TEXT("Spotlight"), Lamp))
    {
        return false;
    }

    // Send events to this game controller only. Never inject mouse or keyboard events into Windows.
    const auto Key = [PC](FKey Button, bool bDown)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    const auto Capture = [](const TCHAR* Name)
    {
        if (FParse::Param(FCommandLine::Get(), TEXT("SFVScreenshots")))
        {
            FScreenshotRequest::RequestScreenshot(Name, false, false);
        }
    };

    const FVector Origin = Player->GetActorLocation();
    const FRotator InitialView = PC->GetControlRotation();
    // Each direction starts on the same clear floor. Time spent holding W/D
    // can vary by several frames on a slow GPU and must not affect later tests.
    const auto ResetPosition = [Player, Origin]()
    {
        Player->GetCharacterMovement()->StopMovementImmediately();
        Player->SetActorLocation(Origin, false, nullptr, ETeleportType::TeleportPhysics);
    };
    TestTrue(TEXT("Spawn on floor"), Player->GetCharacterMovement()->IsMovingOnGround());
    TestTrue(TEXT("First-person view"), PC->PlayerCameraManager->GetCameraLocation().Equals(Camera->GetComponentLocation(), 1.f));
    // Sweep above the floor skin along the route from 01 to the closed shutter in 02.
    FHitResult Hit;
    const FVector Start = Origin + FVector(0, 0, 5);
    World->SweepSingleByChannel(Hit, Start, Start + FVector(2200, 0, 0), FQuat::Identity,
        ECC_Pawn, Player->GetCapsuleComponent()->GetCollisionShape(), FCollisionQueryParams(NAME_None, false, Player));
    TestTrue(TEXT("Both doorways passable, far wall solid"), Hit.bBlockingHit && Hit.Distance > 1900 && Hit.Distance < 2000);
    TestTrue(TEXT("Initial light"), Lamp->IsVisible());
    FSFVPlayerSettings Alternate;
    Alternate.WalkSpeed = 205.f;
    Alternate.FieldOfView = 200.f;
    Alternate.NearBeam = 24.f;
    Player->ApplySettings(Alternate);
    TestEqual(TEXT("Profile speed"), Player->GetCharacterMovement()->MaxWalkSpeed, 205.f);
    TestEqual(TEXT("Safe FOV"), Camera->FieldOfView, 120.f);
    Player->UpdateInspectionLight(true, 1.f);
    TestEqual(TEXT("Profile inspection"), Lamp->Intensity, 24.f);
    Player->SetFlashlightOn(false);
    Player->ApplySettings({});
    TestFalse(TEXT("Profile preserves switch"), Player->IsFlashlightOn());
    Player->SetFlashlightOn(true);
    // A screenshot or a long render frame can consume a fixed wall-clock delay
    // before CharacterMovement has stepped. Require the displacement itself.
    const auto CheckMotion = [this, Player, Origin](const TCHAR* Label, TFunction<bool(FVector)> Reached)
    {
        AddCommand(new FFunctionLatentCommand([this, Player, Origin, Label, Reached, Start = -1.]() mutable
        {
            const double Now = FPlatformTime::Seconds();
            if (Start < 0.) Start = Now;
            const FVector Offset = Player->GetActorLocation() - Origin;
            if (!Reached(Offset) && Now - Start < 3.) return false;
            AddInfo(FString::Printf(TEXT("%s: %s cm"), Label, *Offset.ToString()));
            TestTrue(Label, Reached(Offset));
            return true;
        }));
    };
    Capture(TEXT("RelayOn.png"));
    AddCommand(new FDelayedFunctionLatentCommand([Key]() { Key(EKeys::F, true); }, 0.4f));
    AddCommand(new FDelayedFunctionLatentCommand([this, Lamp, Key, Capture]()
    {
        TestFalse(TEXT("Holding F switches off once"), Lamp->IsVisible());
        Capture(TEXT("RelayOff.png"));
        Key(EKeys::F, false);
        Key(EKeys::W, true);
    }, 0.4f));
    CheckMotion(TEXT("W moves forward"), [](FVector Delta) { return Delta.X > 20.; });
    AddCommand(new FDelayedFunctionLatentCommand([Key, ResetPosition]()
    {
        Key(EKeys::W, false);
        ResetPosition();
        Key(EKeys::D, true);
        Key(EKeys::F, true);
    }));
    CheckMotion(TEXT("D strafes right"), [](FVector Delta) { return Delta.Y > 20.; });
    AddCommand(new FDelayedFunctionLatentCommand([this, Lamp, Key, ResetPosition]()
    {
        Key(EKeys::D, false);
        Key(EKeys::F, false);
        TestTrue(TEXT("Second press restores light"), Lamp->IsVisible());
        ResetPosition();
        Key(EKeys::A, true);
        Key(EKeys::S, true);
    }));
    CheckMotion(TEXT("S and A move back and left"), [](FVector Delta) { return Delta.X < -20. && Delta.Y < -20.; });
    AddCommand(new FDelayedFunctionLatentCommand([this, PC, Player, Key]()
    {
        Key(EKeys::A, false);
        Key(EKeys::S, false);
        TestTrue(TEXT("Diagonal speed capped"), Player->GetVelocity().Size2D() <= Player->GetCharacterMovement()->MaxWalkSpeed + 1);
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, 30.f, 1));
        // Viewport MouseY is positive when the mouse moves up.
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, 20.f, 1));
    }));
    AddCommand(new FDelayedFunctionLatentCommand([this, Camera, Lamp, PC, InitialView, ResetPosition]()
    {
        const FRotator View = Camera->GetComponentRotation();
        AddInfo(FString::Printf(TEXT("Camera response: %s"), *View.ToString()));
        TestTrue(TEXT("Mouse applies sensitivity once"), FMath::IsNearlyEqual(View.Yaw, 3.6, 0.05)
            && FMath::IsNearlyEqual(View.Pitch, 2.4, 0.05));
        TestTrue(TEXT("Beam follows camera"), Lamp->GetForwardVector().Equals(Camera->GetForwardVector(), 0.001));
        ResetPosition();
        PC->SetControlRotation(InitialView);
    }, 0.25f));
    return true;
}

#endif

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/Engine.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "Signal/SFVReceiverComponent.h"
#include "Engine/GameInstance.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVWitnessTest, "SFV.Prototype.Witness",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSFVWitnessTest::RunTest(const FString& Parameters)
{
#if WITH_EDITOR
    // Let UnrealEd create a PIE world only in our unattended test process.
    if (GIsEditor && FApp::IsUnattended() && !GEngine->GetCurrentPlayWorld())
    {
        if (!AutomationOpenMap(TEXT("/Game/SFV/Maps/L_Relay")))
        {
            AddError(TEXT("L_Relay PIE launch failed."));
            return false;
        }
    }
#endif
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    auto* PC = World ? Cast<ASFVPlayerController>(World->GetFirstPlayerController()) : nullptr;
    auto* Pawn = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    auto* Receiver = PC ? PC->FindComponentByClass<USFVReceiverComponent>() : nullptr;
    if (!Pawn || !Receiver || !Receiver->IsReady())
    {
        AddError(TEXT("Run in a fresh L_Relay play session."));
        return false;
    }

    // Test the production mapping, focus traces, camera and game clock. No OS input.
    const auto Wait = [this, Owner = MakeWeakObjectPtr(PC), Player = MakeWeakObjectPtr(Pawn),
        Device = MakeWeakObjectPtr(Receiver)](float Seconds, TFunction<void()> Task)
    {
        AddCommand(new FDelayedFunctionLatentCommand([this, Owner, Player, Device, Task = MoveTemp(Task)]()
        {
            if (Owner.IsValid() && Player.IsValid() && Device.IsValid()) Task();
            else AddError(TEXT("Test play session ended before the last input."));
        }, Seconds));
    };
    const auto Tap = [Wait, PC](FKey Key)
    {
        Wait(.1f, [PC, Key]() { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Pressed, 1.f)); });
        Wait(.1f, [PC, Key]() { PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, IE_Released, 0.f)); });
    };
    const auto Capture = [](const TCHAR* Name)
    {
        if (FParse::Param(FCommandLine::Get(), TEXT("SFVScreenshots")))
            FScreenshotRequest::RequestScreenshot(Name, false, false);
    };
    const auto Visit = [PC, Pawn](FVector Location, FVector Target)
    {
        Pawn->GetCharacterMovement()->StopMovementImmediately();
        Pawn->SetActorLocation(Location);
        PC->SetControlRotation((Target - Pawn->GetPawnViewLocation()).Rotation());
    };
    const auto Intake = [Visit]() { Visit({352, 88, 94}, {449, 160, 153}); };
    const auto Phase = [this, Receiver](ESFVPhase Expected)
    {
        TestEqual(TEXT("Episode phase"), int32(Receiver->GetSession().GetPhase()), int32(Expected));
    };

    Wait(.3f, [Visit]() { Visit({0, 0, 94}, {449, 160, 153}); });
    Tap(EKeys::E);
    Wait(.1f, [Phase]() { Phase(ESFVPhase::Seal); });
    Wait(.1f, Intake);
    Tap(EKeys::E);
    Tap(EKeys::RightMouseButton);
    Tap(EKeys::MouseScrollDown);
    Tap(EKeys::Down);
    Tap(EKeys::R);
    Wait(.3f, [this, Receiver, Phase, Capture]()
    {
        Phase(ESFVPhase::Transmit);
        TestTrue(TEXT("Seal recorded in 01"), Receiver->GetSession().Recorded() == ESFVRhythm::ShortShortLong);
        Capture(TEXT("WitnessSeal.png"));
    });
    Wait(.3f, [Visit]() { Visit({1840, -115, 94}, {1984, -169, 153}); });
    Tap(EKeys::MouseScrollUp);
    for (int32 I = 0; I < 3; ++I) Tap(EKeys::Up);
    Wait(.3f, [this, Receiver, Capture]()
    {
        TestTrue(TEXT("Different live and saved rhythms"), Receiver->GetSession().Live() == ESFVRhythm::LongShortShort);
        TestTrue(TEXT("Direction at archive"), FMath::Abs(Receiver->GetBearing()) < 2.f);
        Capture(TEXT("WitnessArchive.png"));
    });
    Tap(EKeys::E);
    Wait(.1f, [Visit, Phase]()
    {
        Phase(ESFVPhase::Pending);
        Visit({0, 0, 94}, {449, 160, 153});
    });
    Wait(2.f, [PC, Phase]()
    {
        Phase(ESFVPhase::Pending);
        PC->SetControlRotation(FRotator(0, 180, 0));
    });
    Wait(2.4f, [Phase, Intake]()
    {
        Phase(ESFVPhase::Compare);
        Intake();
    });
    Wait(.45f, [Capture]() { Capture(TEXT("WitnessReturn.png")); });
    for (int32 I = 0; I < 2; ++I) Tap(EKeys::Down);
    Tap(EKeys::E);
    Wait(.2f, [this, Receiver, Phase, Capture]()
    {
        Phase(ESFVPhase::Compare);
        TestTrue(TEXT("Stale carrier rejected"), Receiver->GetSession().Remaining() > 0.f);
        Capture(TEXT("WitnessMismatch.png"));
    });
    for (int32 I = 0; I < 4; ++I) Tap(EKeys::Up);
    Wait(2.5f, []() {});
    Tap(EKeys::E);
    Wait(.3f, [Phase, Capture]()
    {
        Phase(ESFVPhase::Silence);
        Capture(TEXT("WitnessSearch.png"));
    });
    Tap(EKeys::RightMouseButton);
    Wait(.2f, [Phase]() { Phase(ESFVPhase::Silence); });
    Tap(EKeys::F);
    Wait(.4f, [this, PC, Phase, Capture]()
    {
        Phase(ESFVPhase::Complete);
        const auto* Story = PC->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
        TestTrue(TEXT("Episode facts"), Story->Has(TEXT("Relay.Transmitted"))
            && Story->Has(TEXT("Relay.Shifted")) && Story->Has(TEXT("Relay.Complete")));
        Capture(TEXT("WitnessEnd.png"));
    });
    Tap(EKeys::F);
    Wait(.25f, [this, Pawn]() { TestTrue(TEXT("Light still operable"), Pawn->IsFlashlightOn()); });
    return true;
}

#endif

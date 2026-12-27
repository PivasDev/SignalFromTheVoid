#if WITH_DEV_AUTOMATION_TESTS

#include "AI/SFVWatchman.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Player/SFVCharacter.h"
#include "Player/SFVPlayerController.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Interaction/SFVControl.h"
#include "Production/Lab/SFVLabMode.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"
#include "Production/Power/SFVPowerPanel.h"
#include "Production/SFVProductionMode.h"
#include "Production/UI/SFVProductionHUD.h"
#include "Signal/SFVReceiverComponent.h"
#include "Signal/SFVRelayPanel.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVLabTest, "SFV.Production.Lab",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSFVLabTest::RunTest(const FString& Parameters)
{
    FString UserDir;
    if (!FParse::Param(FCommandLine::Get(), TEXT("SFVLabQA"))
        || !FParse::Value(FCommandLine::Get(), TEXT("UserDir="), UserDir) || UserDir.IsEmpty())
    {
        AddError(TEXT("Run separately with -SFVLabQA and an isolated -UserDir."));
        return false;
    }
#if WITH_EDITOR
    if (GIsEditor && FApp::IsUnattended() && !GEngine->GetCurrentPlayWorld()
        && !AutomationOpenMap(TEXT("/Engine/Maps/Entry")))
    {
        AddError(TEXT("Entry PIE launch failed."));
        return false;
    }
#endif
    auto* World = AutomationCommon::GetAnyGameWorld();
    if (!TestTrue(TEXT("Lab world"), World && World->GetAuthGameMode<ASFVLabMode>()
        && (World->WorldType == EWorldType::Game || World->WorldType == EWorldType::PIE))) return false;
    auto* Run = World->GetGameState<ASFVRunState>();
    auto* Lab = World->GetAuthGameMode<ASFVLabMode>();
    auto* Panel = Lab->Panel.Get();
    auto* Door = Lab->Door.Get();
    if (!TestTrue(TEXT("Equipment starts unpowered"), Panel && Door && !Panel->IsMainOn()
        && !Panel->IsTripped() && !Door->IsOpen() && !Door->IsPowered())) return false;
    auto* PC = Cast<ASFVOperator>(World->GetFirstPlayerController());
    auto* Player = PC ? PC->GetPawn<ASFVExplorer>() : nullptr;
    auto* Story = World->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    auto* Use = World->GetSubsystem<USFVInteractionSubsystem>();
    if (!TestTrue(TEXT("Production session"), Run && Run->Phase == ESFVRunPhase::Playing
        && Run->ChapterId == TEXT("Lab") && Player && PC->GetHUD<ASFVLabHUD>() && Story && Use)) return false;

    ASFVControl* Release = nullptr;
    ASFVControl* Route = nullptr;
    int32 Count = 0;
    for (TActorIterator<AActor> It(World); It; ++It)
    {
        if (It->IsA<ASFVCharacter>() || It->IsA<ASFVPlayerController>() || It->IsA<ASFVRelayPanel>() || It->IsA<ASFVWatchman>()
            || It->FindComponentByClass<USFVReceiverComponent>())
            AddError(FString::Printf(TEXT("Prototype actor in lab: %s"), *It->GetName()));
        if (auto* Control = Cast<ASFVControl>(*It))
        {
            ++Count;
            if (Control->State->PersistentId == TEXT("Lab.Release")) Release = Control;
            if (Control->State->PersistentId == TEXT("Lab.Route")) Route = Control;
        }
    }
    if (!TestTrue(TEXT("Exactly two named controls"), Count == 2 && Release && Route)) return false;
    if (!TestTrue(TEXT("Fresh lab"), !Release->IsActive() && !Route->IsActive()
        && !Story->Has(TEXT("Lab.Release")) && !Story->Has(TEXT("Lab.Route")))) return false;

    const auto Wait = [this, Owner = MakeWeakObjectPtr(PC), Pawn = MakeWeakObjectPtr(Player),
        State = MakeWeakObjectPtr(Run), First = MakeWeakObjectPtr(Release), Second = MakeWeakObjectPtr(Route)]
        (float Seconds, TFunction<void()> Task)
    {
        // Door travel and holds consume simulated seconds. A slow render or a window losing
        // focus must not release E before the game has processed the requested duration.
        AddCommand(new FFunctionLatentCommand([this, Owner, Pawn, State, First, Second, Seconds,
            Task = MoveTemp(Task), Start = -1.]() mutable
        {
            if (!Owner.IsValid() || !Pawn.IsValid() || Owner->GetPawn() != Pawn.Get()
                || !State.IsValid() || !First.IsValid() || !Second.IsValid())
            {
                AddError(TEXT("Lab session ended before input sequence completed."));
                return true;
            }
            const double Now = Owner->GetWorld()->GetUnpausedTimeSeconds();
            if (Start < 0.) Start = Now;
            if (Now - Start < Seconds) return false;
            Task();
            return true;
        }));
    };
    const auto Input = [PC](FKey Key, bool bDown)
    {
        if (Key == EKeys::E)
            UE_LOG(LogTemp, Display, TEXT("SFV_LAB_USE down=%d game=%.3f hold=%.3f pressed=%d point=%s"),
                bDown, PC->GetWorld()->GetTimeSeconds(), PC->HoldFraction(), PC->IsInputKeyDown(Key),
                *GetNameSafe(PC->GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(PC)));
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    const auto Tap = [Wait, Input](FKey Key, float Duration = .1f)
    {
        Wait(.12f, [Input, Key]() { Input(Key, true); });
        Wait(Duration, [Input, Key]() { Input(Key, false); });
    };
    const auto Capture = [](const TCHAR* Name)
    {
        if (FParse::Param(FCommandLine::Get(), TEXT("SFVScreenshots")))
            FScreenshotRequest::RequestScreenshot(Name, false, false);
    };
    const auto Aim = [PC, Player](ASFVControl* Control)
    {
        PC->SetControlRotation((Control->Point->GetComponentLocation() - Player->GetPawnViewLocation()).Rotation());
    };
    const auto Visit = [PC, Player](double X)
    {
        Player->GetCharacterMovement()->StopMovementImmediately();
        Player->SetActorLocation(FVector(X, 0, 92));
        PC->SetControlRotation(FRotator::ZeroRotator);
    };
    const auto CheckActive = [this, Release, Route, Story]()
    {
        TestTrue(TEXT("Both controls active"), Release->IsActive() && Route->IsActive());
        TestTrue(TEXT("Both facts present"), Story->Has(TEXT("Lab.Release")) && Story->Has(TEXT("Lab.Route")));
    };
    const auto Restore = [this, Wait, Tap, CheckActive, Use, PC, Player, Route, Capture, Door, Panel]()
    {
        Tap(EKeys::F9);
        Wait(.35f, [this, CheckActive, Use, PC, Player, Route, Capture, Door, Panel]()
        {
            CheckActive();
            TestTrue(TEXT("Quick restored position and view"), Player->GetActorLocation().Size2D() < 5.
                && Use->Resolve(PC) == Route->Point);
            if (FParse::Param(FCommandLine::Get(), TEXT("SFVLegacyLab")))
                TestTrue(TEXT("Legacy Quick starts with safe equipment defaults"), !Panel->IsMainOn()
                    && Panel->GetDemand() == 0 && !Door->IsOpen() && !Door->IsPowered());
            else
                TestTrue(TEXT("Quick restores supply, strike and leaf"), Panel->HasLightPower()
                    && !Panel->HasCommsPower() && Door->IsPowered() && Door->IsOpen());
            Capture(TEXT("LabRestored.png"));
        });
        Wait(.3f, []() {});
    };

    Wait(.4f, [this, Use, PC, Player, Release, Capture]()
    {
        TestTrue(TEXT("Facing release at entry"), Use->Resolve(PC) == Release->Point);
        TestTrue(TEXT("Standing camera and collision contract"),
            Player->GetCapsuleComponent()->GetUnscaledCapsuleRadius() == 34.f
            && Player->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() == 88.f
            && FMath::IsNearlyEqual(Player->GetCamera()->GetRelativeLocation().Z, 72.));
        Capture(TEXT("LabEntry.png"));
    });
    if (FParse::Param(FCommandLine::Get(), TEXT("SFVContinue")))
    {
        Wait(.2f, [Visit]() { Visit(-250.); });
        Restore();
        return true;
    }
    if (UGameplayStatics::DoesSaveGameExist(TEXT("SFV_Production_Quick_A"), 0)
        || UGameplayStatics::DoesSaveGameExist(TEXT("SFV_Production_Quick_B"), 0))
    {
        AddError(TEXT("Quick already exists. Use a fresh -UserDir or -SFVContinue."));
        return false;
    }

    Wait(.25f, [Visit]() { Visit(-170.); });
    for (const FKey& Key : {EKeys::W, EKeys::S, EKeys::A, EKeys::D})
    {
        const FVector Direction = Key == EKeys::W ? FVector::ForwardVector : Key == EKeys::S ? -FVector::ForwardVector
            : Key == EKeys::D ? FVector::RightVector : -FVector::RightVector;
        Wait(.15f, [Input, Key]() { Input(Key, true); });
        Wait(.22f, [this, Player, Direction, Key, Input]()
        {
            TestTrue(Key.ToString() + TEXT(" moves in expected direction"), Player->GetVelocity().Dot(Direction) > 50.);
            Input(Key, false);
        });
    }
    Wait(.2f, [Input]() { Input(EKeys::LeftAlt, true); });
    Wait(.2f, [this, Input, Player]()
    {
        TestTrue(TEXT("Alt crouch"), Player->IsCrouched());
        TestTrue(TEXT("Crouching camera and collision contract"),
            Player->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() == 56.f
            && FMath::IsNearlyEqual(Player->GetCamera()->GetRelativeLocation().Z, 44.));
        Input(EKeys::LeftAlt, false);
    });
    Wait(.2f, [this, Visit, Player, Input]()
    {
        TestFalse(TEXT("Standing again"), Player->IsCrouched());
        Visit(-250.);
        Input(EKeys::LeftShift, true);
        Input(EKeys::W, true);
    });
    Wait(.4f, [this, Input, Player]()
    {
        TestTrue(TEXT("Shift sprint consumes stamina"), Player->IsSprinting() && Player->GetStamina() < 1.f);
        Input(EKeys::LeftShift, false);
        Input(EKeys::LeftControl, true);
    });
    Wait(.35f, [this, Input, Player]()
    {
        TestTrue(TEXT("Ctrl quiet movement"), Player->IsQuiet() && Player->GetVelocity().X > 0.
            && Player->GetVelocity().Size2D() < 120.);
        Input(EKeys::LeftControl, false);
        Input(EKeys::W, false);
    });

    Wait(.2f, [Visit]() { Visit(0.); });
    Tap(EKeys::P);
    Wait(.1f, [this, Run]() { TestTrue(TEXT("Paused"), Run->Phase == ESFVRunPhase::Paused
        && UGameplayStatics::IsGamePaused(Run)); });
    Tap(EKeys::E);
    Tap(EKeys::P);
    Wait(.15f, [this, Run, Release, Aim, Route]()
    {
        TestTrue(TEXT("Resume without paused use"), Run->Phase == ESFVRunPhase::Playing
            && !UGameplayStatics::IsGamePaused(Run) && !Release->IsActive());
        Aim(Route);
    });
    Wait(.15f, [this, Use, PC, Route]()
    {
        TestTrue(TEXT("Route in focus but locked"), Use->Resolve(PC) == Route->Point && !Route->IsAvailable());
    });
    Tap(EKeys::E, .95f);
    Wait(.1f, [this, Route, Visit]()
    {
        TestFalse(TEXT("Locked hold ignored"), Route->IsActive());
        Visit(-310.);
    });
    Tap(EKeys::E);
    Wait(.1f, [this, Release, Visit, PC]()
    {
        TestFalse(TEXT("Beyond reach"), Release->IsActive());
        Visit(0.);
        PC->SetControlRotation(FRotator(0., 180., 0.));
    });
    Tap(EKeys::E);
    const auto Barrier = MakeShared<TWeakObjectPtr<UBoxComponent>>();
    Wait(.1f, [this, Release, Aim, Barrier, Route]()
    {
        TestFalse(TEXT("Facing away"), Release->IsActive());
        Aim(Release);
        // The trace ignores the pawn and accepts hits on Release. Use a different owner.
        auto* Box = NewObject<UBoxComponent>(Route);
        Box->InitBoxExtent(FVector(5., 40., 40.));
        Box->SetWorldLocation(FVector(70., 0., 150.));
        Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Box->SetCollisionResponseToAllChannels(ECR_Ignore);
        Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
        Box->RegisterComponent();
        *Barrier = Box;
    });
    Tap(EKeys::E);
    Wait(.1f, [this, Use, PC, Release, Barrier]()
    {
        TestTrue(TEXT("Visibility blocked"), Barrier->IsValid() && !Use->Resolve(PC) && !Release->IsActive());
        if (auto* Box = Barrier->Get()) Box->DestroyComponent();
    });
    Wait(.1f, [this, Use, PC, Release]()
    {
        TestTrue(TEXT("Same ray after removing barrier"), Use->Resolve(PC) == Release->Point);
    });
    Tap(EKeys::E);
    Wait(.1f, [this, Release, Route, Story]()
    {
        TestTrue(TEXT("Release unlocks route"), Release->IsActive() && !Release->IsAvailable()
            && Story->Has(TEXT("Lab.Release")) && Route->IsAvailable());
    });
    Tap(EKeys::E);
    Wait(.1f, [this, Release, Aim, Route]()
    {
        TestTrue(TEXT("One-shot release"), Release->IsActive());
        Aim(Route);
    });
    Wait(.15f, [Input]() { Input(EKeys::E, true); });
    Wait(.22f, [this, PC, Input]()
    {
        TestTrue(TEXT("Partial hold"), PC->HoldFraction() > 0.f && PC->HoldFraction() < 1.f);
        Input(EKeys::E, false);
    });
    Wait(.65f, [this, PC, Route, Story]()
    {
        TestTrue(TEXT("Release cancels hold"), PC->HoldFraction() == 0.f && !Route->IsActive()
            && !Story->Has(TEXT("Lab.Route")));
    });
    Wait(.15f, [Input]() { Input(EKeys::E, true); });
    Wait(.2f, [Aim, Release]() { Aim(Release); });
    Wait(.75f, [this, Input, PC, Route, Aim]()
    {
        TestTrue(TEXT("Focus loss cancels hold"), PC->HoldFraction() == 0.f && !Route->IsActive());
        Input(EKeys::E, false);
        Aim(Route);
    });
    Tap(EKeys::E, .95f);
    Wait(.15f, CheckActive);

    // Exercise the same use key on distinct points of a single panel.
    const auto FacePoint = [PC, Player](USFVUsePoint* Point, const FVector& Location)
    {
        Player->GetCharacterMovement()->StopMovementImmediately();
        Player->SetActorLocation(Location);
        PC->SetControlRotation((Point->GetComponentLocation() - Player->GetPawnViewLocation()).Rotation());
    };
    const auto AtPanel = [Wait, FacePoint](USFVUsePoint* Point)
    {
        Wait(.15f, [FacePoint, Point]() { FacePoint(Point, FVector(130,-168,92)); });
    };
    const auto AtDoor = [Wait, FacePoint, Door]()
    {
        Wait(.2f, [FacePoint, Door]() { FacePoint(Door->Front, FVector(242,-165,92)); });
    };
    AtDoor();
    Tap(EKeys::E);
    Wait(.2f, [this, Door, Use, PC]()
    {
        TestTrue(TEXT("Unpowered strike refuses E"), Use->Resolve(PC) == Door->Front
            && !Door->IsMoving() && !Door->IsOpen());
    });
    AtPanel(Panel->Main);
    Tap(EKeys::E);
    AtPanel(Panel->Comms);
    Tap(EKeys::E);
    Wait(.2f, [this, Panel, Door]()
    {
        TestTrue(TEXT("Six units power comms only"), Panel->GetDemand() == 6
            && Panel->HasCommsPower() && !Door->IsPowered());
    });
    AtPanel(Panel->Light);
    Tap(EKeys::E);
    Wait(.25f, [this, Panel, Door, Capture]()
    {
        TestTrue(TEXT("Thirteen trips both circuits"), Panel->GetDemand() == 13 && Panel->IsTripped()
            && !Panel->HasCommsPower() && !Panel->HasLightPower() && !Door->IsPowered()
            && !Panel->IsActionAvailable(Panel->ResetPoint));
        Capture(TEXT("LabOverload.png"));
    });
    AtPanel(Panel->Main);
    Tap(EKeys::E);
    Wait(.15f, [this, Panel]()
    {
        TestFalse(TEXT("Reset requires reduced load even when isolated"), Panel->IsActionAvailable(Panel->ResetPoint));
    });
    AtPanel(Panel->Comms);
    Tap(EKeys::E);
    AtPanel(Panel->ResetPoint);
    Wait(.2f, [Input]() { Input(EKeys::E, true); });
    AtPanel(Panel->Light);
    Wait(.7f, [this, Panel, PC, Input]()
    {
        Input(EKeys::E, false);
        TestTrue(TEXT("Moving between points cancels reset"), Panel->IsTripped() && !Panel->HasLightPower()
            && Panel->GetDemand() == 7 && PC->HoldFraction() == 0.f);
    });
    AtPanel(Panel->ResetPoint);
    Tap(EKeys::E, .95f);
    AtPanel(Panel->Main);
    Tap(EKeys::E);
    Wait(.25f, [this, Panel, Door, Capture]()
    {
        TestTrue(TEXT("Restored seven-unit branch releases strike"), Panel->HasLightPower()
            && !Panel->IsTripped() && Door->IsPowered());
        Capture(TEXT("LabPower.png"));
    });
    AtDoor();
    Tap(EKeys::E);
    Wait(1.55f, [this, Door, Capture]()
    {
        TestTrue(TEXT("Powered door opens through E"), Door->IsOpen() && !Door->IsMoving());
        Capture(TEXT("LabDoor.png"));
    });
    Wait(.2f, [PC, Input]()
    {
        PC->SetControlRotation(FRotator::ZeroRotator);
        Input(EKeys::W, true);
    });
    Wait(1.3f, [this, Player, Input]()
    {
        Input(EKeys::W, false);
        TestTrue(TEXT("Capsule walks through the open leaf"), Player->GetActorLocation().X > 430.);
    });
    Wait(.2f, [Visit, Aim, Route]() { Visit(0.); Aim(Route); });
    Tap(EKeys::F5);
    Wait(.2f, [this]()
    {
        TestTrue(TEXT("Quick written by F5"), UGameplayStatics::DoesSaveGameExist(TEXT("SFV_Production_Quick_A"), 0));
    });
    Tap(EKeys::E, .95f);
    AtDoor();
    Tap(EKeys::E);
    Wait(1.55f, [this, Door]() { TestTrue(TEXT("Closed before loading"), Door->GetOpenAngle() == 0.f); });
    AtPanel(Panel->Main);
    Tap(EKeys::E);
    Wait(.2f, [this, Door]() { TestFalse(TEXT("Power removed before loading"), Door->IsPowered()); });
    Wait(.2f, [FacePoint, Door]() { FacePoint(Door->Rear, FVector(510,-246,92)); });
    Tap(EKeys::E);
    Wait(1.55f, [this, Door, Capture]()
    {
        TestTrue(TEXT("Rear release opens without power through E"), Door->IsOpen() && !Door->IsPowered());
        Capture(TEXT("LabExit.png"));
    });
    Tap(EKeys::E);
    Wait(1.55f, [this, Door]()
    {
        TestTrue(TEXT("Unpowered door can be closed inside"), Door->GetPhase() == ESFVDoorPhase::Closed);
    });
    Wait(.15f, [this, Route, Visit]()
    {
        TestFalse(TEXT("Route switched back"), Route->IsActive());
        Visit(-250.);
    });
    Restore();
    return true;
}

#endif

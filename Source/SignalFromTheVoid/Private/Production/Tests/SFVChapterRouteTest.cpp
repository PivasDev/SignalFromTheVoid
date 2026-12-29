#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Graphics/SFVGraphicsSubsystem.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Parse.h"
#include "Production/Chapter01/SFVChapterMode.h"
#include "Production/Chapter01/SFVChapterSlide.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"
#include "Production/Save/SFVRunSave.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace SFVChapterTest
{
    // Frame intervals for the same straight walk on either side of a layout change.
    // No captures in the sample. This offscreen smoke test is not a J04 run.
    struct FWalkTimes
    {
        FDelegateHandle Frame;
        TArray<double> Times;
        double Last = 0.;

        ~FWalkTimes() { FCoreDelegates::OnEndFrame.Remove(Frame); }

        void Start()
        {
            Frame = FCoreDelegates::OnEndFrame.AddLambda([this]()
            {
                const double Now = FPlatformTime::Seconds();
                if (Last > 0.) Times.Add((Now - Last) * 1000.);
                Last = Now;
            });
        }

        void Stop()
        {
            FCoreDelegates::OnEndFrame.Remove(Frame);
            if (Times.IsEmpty()) return;
            Times.Sort();
            double Sum = 0.;
            for (double Ms : Times) Sum += Ms;
            UE_LOG(LogTemp, Display, TEXT("SFV_CH01_TIMING segment=Lift-Reception frames=%d fps=%.2f p95_ms=%.2f p99_ms=%.2f max_ms=%.2f"),
                Times.Num(), Times.Num()*1000./Sum, Times[FMath::CeilToInt(Times.Num()*.95)-1],
                Times[FMath::CeilToInt(Times.Num()*.99)-1], Times.Last());
        }
    };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVChapterRouteTest, "SFV.Chapter01.Route",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSFVChapterRouteTest::RunTest(const FString& Parameters)
{
    using namespace SFVChapter;
    FString UserDir;
    if (!FParse::Param(FCommandLine::Get(), TEXT("SFVChapterQA")) || !FApp::IsUnattended()
        || !FParse::Value(FCommandLine::Get(), TEXT("UserDir="), UserDir) || UserDir.IsEmpty())
    {
        AddError(TEXT("Run Scripts/UE.bat ch01pie or ch01dx with a fresh UserDir."));
        return false;
    }
#if WITH_EDITOR
    if (GIsEditor && !GEngine->GetCurrentPlayWorld() && !AutomationOpenMap(TEXT("/Engine/Maps/Entry")))
    {
        AddError(TEXT("Entry PIE launch failed"));
        return false;
    }
#endif
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* Mode = World ? World->GetAuthGameMode<ASFVChapterMode>() : nullptr;
    auto* Run = World ? World->GetGameState<ASFVRunState>() : nullptr;
    auto* PC = World ? Cast<ASFVOperator>(World->GetFirstPlayerController()) : nullptr;
    auto* Pawn = PC ? PC->GetPawn<ASFVExplorer>() : nullptr;
    if (!TestTrue(TEXT("Normal Ch01 session"), Mode && Run && Run->ChapterId == TEXT("Ch01")
        && Run->Phase == ESFVRunPhase::Playing && Pawn && Pawn->GetClass() == ASFVExplorer::StaticClass()
        && PC->GetHUD<ASFVChapterHUD>() && (World->WorldType == EWorldType::PIE || World->WorldType == EWorldType::Game)))
        return false;
    const bool bDX = FParse::Param(FCommandLine::Get(), TEXT("SFVScreenshots"));
    auto* Story = World->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    auto* Saves = World->GetGameInstance()->GetSubsystem<USFVRunSaves>();
    auto* Use = World->GetSubsystem<USFVInteractionSubsystem>();
    auto* Doors = Cast<ASFVChapterSlide>(Mode->FindControl(Lift));
    auto* Barrier = Cast<ASFVChapterSlide>(Mode->FindControl(Latch));
    if (!TestFalse(TEXT("Refuse to replace an existing Quick"), UGameplayStatics::DoesSaveGameExist(TEXT("SFVCh01_Quick_A"),0)
        || UGameplayStatics::DoesSaveGameExist(TEXT("SFVCh01_Quick_B"),0))) return false;
    if (!TestTrue(TEXT("Fresh world and closed arrival"), Story && Story->Snapshot().IsEmpty() && Use && Saves
        && Doors && Barrier && !Doors->IsOpen() && !Barrier->IsOpen() && Mode->FindControl(Dock)
        && !Mode->FindControl(Dock)->IsAvailable())) return false;
    if (bDX)
    {
        auto* Graphics = World->GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>();
        if (!TestTrue(TEXT("Temporary Economy profile"), Graphics && Graphics->Preview(
            USFVGraphicsSubsystem::Preset(ESFVGraphicsPreset::Economy), 600.f))) return false;
    }

    // Only the camera is steered directly. W drives the ordinary character capsule. Actions go
    // through Enhanced Input, focus resolution and the operator, including the second press.
    const auto Key = [PC](FKey Button, bool bDown)
    {
        PC->InputKey(FInputKeyEventArgs::CreateSimulated(Button, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    const auto Until = [this, Owner = MakeWeakObjectPtr(PC), Player = MakeWeakObjectPtr(Pawn),
        Session = MakeWeakObjectPtr(Mode)](TFunction<bool(double)> Step)
    {
        AddCommand(new FFunctionLatentCommand([this, Owner, Player, Session, Step = MoveTemp(Step), Start = -1.]() mutable
        {
            if (HasAnyErrors()) return true;
            if (!Owner.IsValid() || !Player.IsValid() || Owner->GetPawn() != Player.Get() || !Session.IsValid())
            {
                AddError(TEXT("Chapter session or pawn changed during walk"));
                return true;
            }
            const double Now = Owner->GetWorld()->GetUnpausedTimeSeconds();
            if (Start < 0.) Start = Now;
            return Step(Now - Start);
        }));
    };
    const auto After = [Until](double Seconds, TFunction<void()> Task)
    {
        Until([Seconds, Task = MoveTemp(Task)](double Time)
        {
            if (Time < Seconds) return false;
            Task();
            return true;
        });
    };
    const auto Walk = [this, Until, After, Pawn, PC, Key](double X, double Y)
    {
        Until([this, Pawn, PC, Key, X, Y, bStarted = false](double Time) mutable
        {
            const FVector Position = Pawn->GetActorLocation();
            const FVector Delta(X - Position.X, Y - Position.Y, 0);
            if (Delta.Size2D() <= 18. || Time > 9.)
            {
                if (bStarted) Key(EKeys::W, false);
                if (Time > 9.) AddError(FString::Printf(TEXT("Blocked walking to %.0f %.0f at %s"),
                    X, Y, *Position.ToString()));
                return true;
            }
            PC->SetControlRotation(Delta.Rotation());
            if (!bStarted)
            {
                Key(EKeys::W, true);
                bStarted = true;
            }
            return false;
        });
        After(.22, [this, Pawn, X, Y]()
        {
            const FVector At = Pawn->GetActorLocation();
            UE_LOG(LogTemp, Display, TEXT("SFV_CH01_WALK target=%.0f,%.0f at=%s"), X,Y,*At.ToCompactString());
            TestTrue(TEXT("Reached on foot"), FVector::Dist2D(At, {X,Y,0}) < 31.
                && Pawn->GetCharacterMovement()->IsMovingOnGround());
        });
    };
    const auto Capture = [After, bDX](const TCHAR* Name)
    {
        if (!bDX) return;
        After(.25, [Name]() { FScreenshotRequest::RequestScreenshot(Name, false, false); });
        After(.25, []() {});
    };
    const auto Aim = [After, PC, Pawn](USFVUsePoint* Point)
    {
        After(.05, [PC, Pawn, Point]()
        {
            PC->SetControlRotation((Point->GetComponentLocation() - Pawn->GetPawnViewLocation()).Rotation());
        });
    };
    const auto Tap = [After, Key](FKey Button, float Duration = .15f)
    {
        After(.14, [Key, Button]() { Key(Button, true); });
        After(Duration, [Key, Button]() { Key(Button, false); });
    };
    const auto Press = [this, After, Tap, Use, PC](USFVUsePoint* Point)
    {
        After(.15, [this, PC, Use, Point]()
        {
            TestTrue(FString::Printf(TEXT("Focus on %s"), *Point->GetPathName()),
                Use->Resolve(PC) == Point && !PC->Prompt().IsEmpty());
        });
        Tap(EKeys::E);
    };
    const auto Take = [this, After, Aim, Press, Story, Mode, Pawn](FName Id)
    {
        auto* Control = Mode->FindControl(Id);
        if (!TestNotNull(Id.ToString(), Control)) return;
        Aim(Control->Point);
        After(.12, [this, Control]() { TestTrue(TEXT("Action available"), Control->IsAvailable()); });
        Press(Control->Point);
        After(.12, [this, Id, Story, Pawn, Control]()
        {
            TestTrue(Id.ToString(), Story->Has(Id) && Control->IsActive() && !Control->IsAvailable());
            UE_LOG(LogTemp, Display, TEXT("SFV_CH01_USE id=%s at=%s"), *Id.ToString(), *Pawn->GetActorLocation().ToCompactString());
        });
    };
    const auto Repeat = [this, After, Press, Mode, Story](FName Id, int32 Count)
    {
        auto* Control = Mode->FindControl(Id);
        Press(Control->Point);
        After(.15, [this, Control, Id, Story, Count]()
        {
            TestTrue(TEXT("Second press cannot toggle or publish again"), Story->Has(Id) && Control->IsActive()
                && !Control->IsAvailable() && Story->Snapshot().Num() == Count);
        });
    };

    const auto CheckPortal = [this, World, Pawn, After](double X)
    {
        After(0., [this, World, Pawn, X]()
        {
            const auto* Capsule = Pawn->GetCapsuleComponent();
            const FCollisionQueryParams Query(SCENE_QUERY_STAT(ChapterThreshold), false, Pawn);
            for (double Sign : {-1.,1.})
                for (double Y : {-20.,0.,20.,30.})
                {
                    const bool bBlocked = World->SweepTestByChannel({X-80*Sign,Y,90}, {X+80*Sign,Y,90},
                        FQuat::Identity, ECC_Pawn, Capsule->GetCollisionShape(), Query);
                    TestEqual(FString::Printf(TEXT("Portal %.0f at %.0f direction %.0f"), X,Y,Sign), bBlocked, Y == 30.);
                }
        });
    };

    After(.65, [this, Pawn, Key]()
    {
        TestTrue(TEXT("Lift start and R34 x 88 capsule"), Pawn->GetActorLocation().Size2D() < 5.
            && Pawn->GetCapsuleComponent()->GetScaledCapsuleRadius() == 34.f
            && Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() == 88.f);
        Key(EKeys::W, true);
    });
    After(1.3, [this, Pawn, Key]()
    {
        Key(EKeys::W, false);
        TestTrue(TEXT("Closed lift stops walking"), FMath::IsNearlyEqual(Pawn->GetActorLocation().X,158.,2.));
    });
    Walk(37,0);
    After(.1, [PC]() { PC->SetControlRotation(FRotator::ZeroRotator); });
    Capture(TEXT("ChapterLift.png"));
    Take(Lift);
    After(.05, [this, Saves]() { TestFalse(TEXT("No save mid-slide"), Saves->Write(TEXT("Quick"))); });
    Repeat(Lift,1);
    After(.95, [this, Doors]()
    {
        TestTrue(TEXT("Two leaves ran exactly 63 cm"), Doors->IsOpen()
            && Doors->Left->GetRelativeLocation().Y == -93. && Doors->Right->GetRelativeLocation().Y == 93.);
    });

    CheckPortal(195);
    auto Times = MakeShared<SFVChapterTest::FWalkTimes>();
    if (bDX) After(.2, [Times]() { Times->Start(); });
    Walk(627,0);
    if (bDX) After(0., [Times]() { Times->Stop(); });
    Capture(TEXT("ChapterReception.png"));
    After(.1, [PC, Key]() { PC->SetControlRotation(FRotator::ZeroRotator); Key(EKeys::W,true); });
    After(1.1, [this, Pawn, Key]()
    {
        Key(EKeys::W,false);
        TestTrue(TEXT("Closed barrier stops player"), FMath::IsNearlyEqual(Pawn->GetActorLocation().X,739.,2.));
    });
    Walk(627,0);
    Tap(EKeys::F5);
    After(.15, [this]() { TestTrue(TEXT("Saved at reception"), UGameplayStatics::DoesSaveGameExist(TEXT("SFVCh01_Quick_A"),0)); });
    Take(Latch);
    After(.8, [this, Barrier]() { TestTrue(TEXT("Barrier retracted"), Barrier->IsOpen()
        && Barrier->Right->GetRelativeLocation().Y == 130.); });
    CheckPortal(800);
    Walk(995,0);
    Walk(995,-104);
    Aim(Mode->FindControl(Dock)->Point);
    Capture(TEXT("ChapterDock.png"));
    Take(Dock);
    Repeat(Dock,3);
    // Restore only after finishing the continuous walk.
    Tap(EKeys::F9);
    After(.25, [this, Doors, Barrier, Pawn, Mode, Story]()
    {
        TestTrue(TEXT("Rewind to reception with one safe open passage"), Doors->IsOpen() && !Barrier->IsOpen()
            && !Barrier->IsActive() && !Mode->FindControl(Dock)->IsActive() && Story->Snapshot().Num() == 1
            && FMath::IsNearlyEqual(Pawn->GetActorLocation().X,627.,31.));
    });
    After(.2, [World, Pawn]()
    {
        UE_LOG(LogTemp, Display, TEXT("SFV_CH01_COMPLETE world=%s last=B03 pawn=%s"),
            World->WorldType == EWorldType::PIE ? TEXT("PIE") : TEXT("Game"), *Pawn->GetName());
    });
    return true;
}

#endif

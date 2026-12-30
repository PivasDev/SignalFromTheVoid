#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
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
#include "Production/Chapter01/SFVChapterLine.h"
#include "Production/Chapter01/SFVChapterMode.h"
#include "Production/Chapter01/SFVChapterPickup.h"
#include "Production/Chapter01/SFVChapterSlide.h"
#include "Production/Door/SFVDoor.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"
#include "Production/Power/SFVPowerPanel.h"
#include "Production/Save/SFVRunSave.h"
#include "Production/Tests/SFVChapterScanChecks.h"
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
    SFVChapterTest::CheckScan(*this, World);
    auto* Story = World->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    auto* Saves = World->GetGameInstance()->GetSubsystem<USFVRunSaves>();
    auto* Use = World->GetSubsystem<USFVInteractionSubsystem>();
    auto* Doors = Cast<ASFVChapterSlide>(Mode->FindControl(Lift));
    auto* Barrier = Cast<ASFVChapterSlide>(Mode->FindControl(Latch));
    auto* Door = Mode->Corridor.Get();
    auto* Board = Mode->Panel.Get();
    if (!TestTrue(TEXT("No access before checking the post"), Board && Door && !Door->IsPowered()
        && !Board->IsMainOn() && Mode->FindControl(Reader) && !Mode->FindControl(Reader)->IsAvailable())) return false;
    if (!TestFalse(TEXT("Refuse to replace an existing Quick"), UGameplayStatics::DoesSaveGameExist(TEXT("SFVCh01_Quick_A"),0)
        || UGameplayStatics::DoesSaveGameExist(TEXT("SFVCh01_Quick_B"),0))) return false;
    if (!TestTrue(TEXT("Fresh world and closed arrival"), Story && Story->Snapshot().IsEmpty() && Use && Saves
        && Doors && Doors->Stop && Barrier && !Barrier->Stop && !Doors->IsOpen() && !Barrier->IsOpen() && Mode->FindControl(Dock)
        && !Mode->FindControl(Dock)->IsAvailable())) return false;
    auto* Pass = Cast<ASFVChapterPickup>(Mode->FindControl(Card));
    auto* Kit = Cast<ASFVChapterPickup>(Mode->FindControl(Dock));
    auto* Receipt = Cast<ASFVChapterPickup>(Mode->FindControl(Reader));
    if (!TestTrue(TEXT("Three fixed item sources"), Pass && Kit && Receipt && !Pass->IsCarried()
        && !Kit->IsCarried() && !Receipt->IsCarried() && Pass->GetSerial() == Receipt->GetSerial()
        && Pass->IsChipped() && !Receipt->IsChipped() && Kit->GetSerial() == 17)) return false;
    FSFVStateRecord Wrong = Pass->State->State;
    Wrong.Values.Add(TEXT("Serial"), Pass->GetSerial()+1);
    TestFalse(TEXT("Bad serial rejected"), Pass->State->CanApply(Wrong));
    TestFalse(TEXT("Different item rejected"), Pass->State->CanApply(Kit->State->State));
    Wrong = Pass->State->State;
    Wrong.Values.Add(TEXT("Chip"), 0);
    TestFalse(TEXT("Stranger's undamaged pass rejected"), Pass->State->CanApply(Wrong));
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
    const auto Press = [this, After, Tap, Use, PC](USFVUsePoint* Point, float Duration = .15f)
    {
        After(.15, [this, PC, Use, Point]()
        {
            TestTrue(FString::Printf(TEXT("Focus on %s"), *Point->GetPathName()),
                Use->Resolve(PC) == Point && !PC->Prompt().IsEmpty());
        });
        Tap(EKeys::E, Duration);
    };
    const auto Take = [this, After, Aim, Press, Story, Mode, Pawn](FName Id)
    {
        auto* Control = Mode->FindControl(Id);
        if (!TestNotNull(Id.ToString(), Control)) return;
        Aim(Control->Point);
        After(.12, [this, Control]() { TestTrue(TEXT("Action available"), Control->IsAvailable()); });
        Press(Control->Point, Id == SFVChapter::Exit ? .85f : .15f);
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

    const auto Operate = [Aim, Press](USFVUsePoint* Point, float Duration = .15f)
    {
        Aim(Point);
        Press(Point, Duration);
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
    Operate(Doors->Stop);
    Operate(Doors->Point);
    After(.08, [this, Doors, Story, Saves]()
    {
        TestTrue(TEXT("A stopped lift refuses both open and save"), Doors->IsStopped() && !Doors->IsActive()
            && !Story->Has(Lift) && !Saves->Write(TEXT("Quick")));
    });
    Operate(Doors->Stop);
    Take(Lift);
    After(.05, [this, Saves]() { TestFalse(TEXT("No save mid-slide"), Saves->Write(TEXT("Quick"))); });
    Operate(Doors->Stop);
    auto Blocker = MakeShared<TWeakObjectPtr<UBoxComponent>>();
    auto StalledY = MakeShared<double>(0.);
    After(.05, [this, World, Doors, Saves, Blocker, StalledY]()
    {
        *StalledY = Doors->Right->GetRelativeLocation().Y;
        TestTrue(TEXT("Stop button pauses the drive"), Doors->IsStopped());
        TestTrue(FString::Printf(TEXT("Cabin stop freezes leaves past capsule width, Y=%.1f"), *StalledY),
            *StalledY > 64. && *StalledY < 93.);
        TestFalse(TEXT("No save with stopped drive"), Saves->Write(TEXT("Quick")));
        auto* Obstacle = NewObject<UBoxComponent>(World->SpawnActor<AActor>());
        Obstacle->SetMobility(EComponentMobility::Movable);
        Obstacle->InitBoxExtent({1,2,10});
        Obstacle->SetWorldLocation({195,*StalledY+31.,120});
        Obstacle->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Obstacle->SetCollisionResponseToAllChannels(ECR_Block);
        Obstacle->RegisterComponent();
        *Blocker = Obstacle;
    });
    After(.06, [PC, Key]() { PC->SetControlRotation(FRotator::ZeroRotator); Key(EKeys::W,true); });
    After(1., [this, Pawn, Key]()
    {
        Key(EKeys::W,false);
        TestTrue(TEXT("Interlock prevents leaving the control behind"), FMath::IsNearlyEqual(Pawn->GetActorLocation().X,158.,2.));
    });
    Walk(37,0);
    Operate(Doors->Stop);
    After(.15, [this, Doors, Blocker, StalledY, Pawn]()
    {
        TestTrue(TEXT("A dynamic obstruction prevents both leaves from restarting"),
            Doors->IsStopped() && Doors->Right->GetRelativeLocation().Y == *StalledY
            && Doors->Left->GetRelativeLocation().Y == -*StalledY);
        TestFalse(TEXT("Blocked future leaf prevents restore"),
            Doors->State->CanRestoreAt(Doors->State->State, Pawn->GetActorLocation(), Pawn));
        if (Blocker->IsValid()) Blocker->Get()->SetWorldLocation({195,0,120});
        TestFalse(TEXT("Blocked threshold prevents restore"),
            Doors->State->CanRestoreAt(Doors->State->State, Pawn->GetActorLocation(), Pawn));
        if (Blocker->IsValid()) Blocker->Get()->GetOwner()->Destroy();
    });
    Operate(Doors->Stop);
    Aim(Doors->Point);
    Repeat(Lift,1);
    After(.95, [this, Doors]()
    {
        TestTrue(TEXT("Two leaves ran exactly 63 cm"), Doors->IsOpen() && !Doors->Stop->bEnabled
            && Doors->Left->GetRelativeLocation().Y == -93. && Doors->Right->GetRelativeLocation().Y == 93.);
        UE_LOG(LogTemp, Display, TEXT("SFV_CH01_LIFT stop=1 blocked=1 resumed=1 travel=63"));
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
    Operate(Barrier->Point);
    After(.15, [this, Barrier]() { TestFalse(TEXT("No access before the reader"), Barrier->IsActive()); });
    auto* Phone = Mode->FindControl(Intercom);
    Operate(Phone->Point);
    After(.12, [this, Mode, Phone, Story]() { TestTrue(TEXT("Autonomous work order accepted"),
        Story->Has(Intercom) && Phone->IsActionAvailable(Phone->Point) && Mode->IsAnswering()); });
    After(3.5, [this, Mode]() { TestFalse(TEXT("Phone returns to idle"), Mode->IsAnswering()); });
    Press(Phone->Point);
    After(.12, [this, Mode, Story]() { TestTrue(TEXT("Replayed answer, one work order"),
        Mode->IsAnswering() && Story->Snapshot().Num() == 2); });
    Walk(627,95);
    Take(Card);
    Repeat(Card,3);
    After(.05, [this, Pass, Key]()
    {
        TestTrue(TEXT("Pass in hand only"), Pass->IsCarried() && !Pass->Body->IsVisible());
        Key(EKeys::I, true);
    });
    Capture(TEXT("ChapterPass.png"));
    After(.05, [Key]() { Key(EKeys::I, false); });
    Take(Latch);
    After(.8, [this, Barrier]() { TestTrue(TEXT("Barrier retracted"), Barrier->IsOpen()
        && Barrier->Right->GetRelativeLocation().Y == 130.); });
    CheckPortal(800);
    Walk(627,0);
    Walk(995,0);
    Walk(995,-104);
    Aim(Mode->FindControl(Dock)->Point);
    Capture(TEXT("ChapterDock.png"));
    Take(Dock);
    Repeat(Dock,5);
    After(.05, [this, Kit, Pass, Receipt, Saves]()
    {
        TestTrue(TEXT("D-17 in hand, empty cradle"), Kit->IsCarried() && !Kit->Body->IsVisible()
            && Pass->IsCarried() && !Receipt->IsCarried());
        const FSFVStateRecord Real = Pass->State->State;
        Pass->State->State.Values.Add(TEXT("Active"), 0);
        TestFalse(TEXT("Inconsistent ownership cannot be written"), Saves->Write(TEXT("Rejected")));
        Pass->State->ApplyRecord(Real);
    });
    Walk(1142,-100);
    Aim(Mode->FindControl(ReturnBox)->Point);
    Capture(TEXT("ChapterSealed.png"));
    Take(ReturnBox);
    Walk(1300,-108);
    Walk(1300,-586);
    Walk(1040,-636);
    auto* Monitor = Mode->FindControl(CCTV);
    auto* Switch = Mode->FindControl(Lamp);
    if (!TestTrue(TEXT("Post fixture"), Monitor && Switch)) return false;
    Operate(Monitor->Point);
    After(.15, [this, Monitor, Door]() { TestTrue(TEXT("No comparison before lamp"),
        !Monitor->IsActive() && !Door->IsPowered()); });
    const auto ViewPost = [After, PC, Pawn]()
    {
        After(.08, [PC, Pawn]() { PC->SetControlRotation((FVector(1050,-818,169) - Pawn->GetPawnViewLocation()).Rotation()); });
    };
    ViewPost();
    Capture(TEXT("ChapterBefore.png"));
    Take(Lamp);
    ViewPost();
    Capture(TEXT("ChapterAfter.png"));
    Take(CCTV);
    Walk(1300,-586);
    Walk(1300,0);
    Operate(Door->Front);
    After(1.35, [this, Door]() { TestTrue(TEXT("Post released corridor"), Door->IsOpen()); });
    CheckPortal(1400);
    Walk(1570,0);
    Walk(1800,102);
    Take(Speaker);
    Walk(2300,102);
    Walk(2300,570);
    Walk(2210,570);
    Operate(Board->Main);
    Operate(Board->Light);
    After(.15, [this, Board, Mode]() { TestTrue(TEXT("Light alone does not power the printer"),
        Board->HasLightPower() && !Mode->FindControl(Reader)->IsAvailable()); });
    Operate(Board->Comms);
    After(.15, [this, Board]() { TestTrue(TEXT("13 exceeds 10 and trips both outputs"),
        Board->IsTripped() && !Board->HasCommsPower() && !Board->HasLightPower()); });
    Operate(Board->Main);
    Operate(Board->Light);
    Operate(Board->ResetPoint, .85f);
    Operate(Board->Main);
    After(.15, [this, Board, Mode]()
    {
        TestTrue(TEXT("Recovered reserve"), !Board->IsTripped() && Board->HasCommsPower()
            && Mode->FindControl(Reader)->IsAvailable());
        UE_LOG(LogTemp, Display, TEXT("SFV_CH01_POWER demand=%d comms=%d"), Board->GetDemand(), Board->HasCommsPower());
    });
    Aim(Board->Comms);
    Capture(TEXT("ChapterPower.png"));
    Walk(2300,570);
    Walk(2300,100);
    Walk(2700,100);
    Walk(2700,-600);
    Walk(2300,-610);
    Aim(Mode->FindControl(Reader)->Point);
    Capture(TEXT("ChapterReport.png"));
    Take(Reader);
    Repeat(Reader,10);
    After(.12, [this, Key, Receipt, Kit, Pass]()
    {
        TestTrue(TEXT("Receipt keeps the original number and both items"), Receipt->IsCarried()
            && Kit->IsCarried() && Pass->IsCarried() && Receipt->GetSerial() == Pass->GetSerial());
        UE_LOG(LogTemp, Display, TEXT("SFV_CH01_ITEMS pass=%d chip=1 device=%d receipt=%d"),
            Pass->GetSerial(), Kit->GetSerial(), Receipt->GetSerial());
        Key(EKeys::I, true);
    });
    Capture(TEXT("ChapterDocuments.png"));
    After(.05, [Key]() { Key(EKeys::I, false); });
    Walk(2150,-600);
    Take(Loop);
    After(1.3, []() {});
    Walk(1660,-600);
    Walk(1300,-600);
    Walk(1300,-100);
    Walk(1142,-100);
    auto* Tray = Mode->FindControl(ReturnBox);
    auto* Housing = Mode->Bypass.Get();
    auto* End = Mode->FindControl(SFVChapter::Exit);
    if (!TestTrue(TEXT("Housing fixture"), Tray && Housing && End && Mode->FindControl(Staff)
        && Mode->FindControl(Socket))) return false;
    Aim(Tray->Point);
    Capture(TEXT("ChapterDuplicate.png"));
    Press(Tray->Point);
    After(.15, [this, Story, Tray, Housing, End]()
    {
        TestTrue(TEXT("Same tray, changed contents, gate still locked"), Tray->IsActive() && Story->Has(Duplicate)
            && !Tray->IsActionAvailable(Tray->Point) && !Housing->IsPowered() && !End->IsAvailable());
        UE_LOG(LogTemp, Display, TEXT("SFV_CH01_RETURN same_tray=1 duplicate=%d"), Story->Has(Duplicate));
    });
    Walk(1300,0);
    Walk(1580,0);
    Walk(2450,105);
    Walk(2940,110);
    After(.1, [this, Saves]() { TestTrue(TEXT("Save before deciding"), Saves->Write(TEXT("RouteChoice"))); });
    auto* Line = Mode->Line.Get();
    if (!TestTrue(TEXT("One service socket with a selector"), Line && Line == Mode->FindControl(Socket)
        && Line->Selector && !Line->Selector->bEnabled)) return false;
    const auto NotDiverted = [Story, Housing, Line, Mode]()
    {
        return !Line->IsActive() && !Story->Has(Socket) && !Housing->IsPowered() && Mode->FindControl(Staff)->IsAvailable();
    };
    const auto Connect = [this, Operate, After, Line, NotDiverted](bool bSpeaker)
    {
        Operate(Line->Point);
        After(.1, [this, Line, NotDiverted]() { TestTrue(TEXT("Plugged into the desk line, nothing sent"),
            Line->GetPhase() == ESFVLinePhase::Ready && Line->GetRoute() == ESFVLineRoute::Desk && NotDiverted()); });
        if (!bSpeaker) return;
        Operate(Line->Selector);
        After(.1, [this, Line]() { TestTrue(TEXT("Second direction selected"),
            Line->GetPhase() == ESFVLinePhase::Ready && Line->GetRoute() == ESFVLineRoute::Speaker); });
    };
    const auto Send = [this, Operate, After, Line]()
    {
        Operate(Line->Point, .85f);
        After(.05, [this, Line]() { TestTrue(TEXT("Call is on its way"), Line->GetPhase() == ESFVLinePhase::Sending); });
    };
    const auto Divert = [&]()
    {
        // The board is far behind. Cut only the socket's own supply for the refusal.
        Aim(Line->Point);
        After(.1, [this, Line, Use, PC]()
        {
            Line->SetPowered(false, false);
            TestTrue(TEXT("Dead socket explains the refusal"), Use->Resolve(PC) == Line->Point
                && !Line->IsActionAvailable(Line->Point) && !Line->ActionHint(Line->Point).IsEmpty());
        });
        Press(Line->Point);
        After(.1, [this, Line]()
        {
            TestTrue(TEXT("No connection without power"), Line->GetPhase() == ESFVLinePhase::Unplugged);
            Line->SetPowered(true, false);
        });
        Connect(false);
        Capture(TEXT("ChapterLine.png"));
        Operate(Line->Point);
        After(.1, [this, Line]() { TestTrue(TEXT("Short tap does not transmit"), Line->GetPhase() == ESFVLinePhase::Ready); });
        Send();
        After(2.8, [this, Line, NotDiverted]() { TestTrue(TEXT("Wrong line leaves both ways open"), NotDiverted()
            && Line->GetPhase() == ESFVLinePhase::Unplugged && Line->GetResult() == ESFVLineResult::WrongRoute
            && Line->IsAvailable()); });
        Connect(true);
        Send();
        Operate(Line->Selector);
        After(2.8, [this, Line, NotDiverted]() { TestTrue(TEXT("Pulled plug cancels the call for good"), NotDiverted()
            && Line->GetPhase() == ESFVLinePhase::Unplugged && Line->GetResult() == ESFVLineResult::Cancelled); });
        Connect(true);
        Walk(2640,110);
        After(0., [this, Line, NotDiverted]() { TestTrue(TEXT("Cable does not follow the player"), NotDiverted()
            && Line->GetPhase() == ESFVLinePhase::Unplugged); });
        Walk(2940,110);
        Connect(true);
        Send();
        After(.05, [this, Saves, Line, NotDiverted]()
        {
            TestTrue(TEXT("Save during the call"), Saves->Write(TEXT("LineCall")));
            TestTrue(TEXT("Restored socket is idle, call not resumed"), Saves->Read(TEXT("LineCall")) && NotDiverted()
                && Line->GetPhase() == ESFVLinePhase::Unplugged && Line->GetResult() == ESFVLineResult::None
                && !Line->Selector->bEnabled);
        });
        After(2.8, [this, NotDiverted]() { TestTrue(TEXT("No late delivery after restore"), NotDiverted()); });
        Connect(true);
        Send();
        After(2.8, [this, Line, Story]()
        {
            TestTrue(TEXT("Diversion lands once"), Line->IsActive() && Story->Has(Socket) && !Line->IsAvailable()
                && Line->GetPhase() == ESFVLinePhase::Unplugged && !Line->Selector->bEnabled);
            UE_LOG(LogTemp, Display, TEXT("SFV_CH01_LINE dead=1 wrong=1 cancelled=1 restored=1 diverted=%d"), Story->Has(Socket));
        });
        After(.05, [this, Saves, Story, Housing, Line]() { TestTrue(TEXT("Finished diversion survives a restore"),
            Saves->Write(TEXT("LineDone")) && Saves->Read(TEXT("LineDone")) && Story->Has(Socket) && Line->IsActive()
            && Housing->IsPowered() && Line->GetPhase() == ESFVLinePhase::Unplugged); });
    };
    const auto Finish = [&](FName Decision, FName Other, bool bCapture)
    {
        if (Decision == Socket) Divert();
        else Take(Decision);
        After(.15, [this, Mode, Housing, Other]()
        {
            TestTrue(TEXT("Exclusive choice grants manual access"), Housing->IsPowered() && !Housing->IsOpen()
                && !Mode->FindControl(Other)->IsAvailable() && !Mode->IsFinished());
        });
        Walk(3060,0);
        if (bCapture)
        {
            Aim(Housing->Front);
            Capture(TEXT("ChapterBypass.png"));
        }
        Operate(Housing->Front);
        After(1.3, [this, Mode, Housing, Story]()
        {
            TestTrue(TEXT("Manual drive is not the ending"), Housing->IsOpen() && !Mode->IsFinished()
                && !Story->Has(SFVChapter::Exit));
        });
        CheckPortal(3200);
        Walk(3420,0);
        CheckPortal(3600);
        Walk(3820,0);
        if (bCapture) Capture(TEXT("ChapterRoom.png"));
        Walk(4050,0);
        Operate(End->Point);
        After(.15, [this, Mode, Pawn]()
        {
            TestTrue(TEXT("Short tap in room does not finish"), Pawn->GetActorLocation().X > 3600 && !Mode->IsFinished());
        });
        Take(SFVChapter::Exit);
        Repeat(SFVChapter::Exit,14);
        After(.15, [this, Mode, Decision, Pawn]()
        {
            TestTrue(TEXT("Exit confirmed"), Mode->IsFinished());
            UE_LOG(LogTemp, Display, TEXT("SFV_CH01_END via=%s at=%s"), *Decision.ToString(), *Pawn->GetActorLocation().ToCompactString());
        });
        if (bCapture) Capture(TEXT("ChapterEnd.png"));
    };
    Finish(Staff, Socket, true);

    // Load only after the uninterrupted lift-to-titles walk. Exercise the other choice from B09.
    Tap(EKeys::F9);
    After(.25, [this, Doors, Barrier, Pawn, Mode, Story, Saves, Housing, Board, Pass, Receipt, Kit]()
    {
        TestTrue(TEXT("Rewind to reception with one safe open passage"), Doors->IsOpen() && !Barrier->IsOpen()
            && !Barrier->IsActive() && !Mode->FindControl(Dock)->IsActive() && Story->Snapshot().Num() == 1
            && !Mode->IsFinished() && !Housing->IsPowered() && !Board->IsMainOn()
            && !Mode->IsAnswering() && !Pass->IsCarried() && !Kit->IsCarried() && !Receipt->IsCarried()
            && Pass->Body->IsVisible() && Kit->Body->IsVisible()
            && FMath::IsNearlyEqual(Pawn->GetActorLocation().X,627.,31.));
        TestTrue(TEXT("Rewind to choice with proof, no admission yet"), Saves->Read(TEXT("RouteChoice"))
            && Story->Has(Duplicate) && !Story->Has(Staff) && Board->HasCommsPower() && !Housing->IsPowered()
            && Pass->IsCarried() && Kit->IsCarried() && Receipt->IsCarried() && !Mode->IsAnswering()
            && !Pass->Body->IsVisible() && !Kit->Body->IsVisible()
            && !Housing->IsOpen() && Mode->FindControl(Socket)->IsAvailable());
    });
    Finish(Socket, Staff, false);
    After(.3, [Key]() { Key(EKeys::Enter,true); });
    AddCommand(new FFunctionLatentCommand([this, Original = MakeWeakObjectPtr(Mode), Deadline = -1.]() mutable
    {
        if (HasAnyErrors()) return true;
        if (Deadline < 0.) Deadline = FPlatformTime::Seconds() + 30.;
        auto* NewWorld = AutomationCommon::GetAnyGameWorld();
        auto* NewMode = NewWorld ? NewWorld->GetAuthGameMode<ASFVChapterMode>() : nullptr;
        auto* Controller = NewWorld ? Cast<ASFVOperator>(NewWorld->GetFirstPlayerController()) : nullptr;
        auto* NewPawn = Controller ? Controller->GetPawn<ASFVExplorer>() : nullptr;
        if (!NewMode || NewMode == Original.Get() || !NewPawn || NewWorld->GetTimeSeconds() < .4)
        {
            if (FPlatformTime::Seconds() < Deadline) return false;
            AddError(TEXT("Enter did not restart Chapter 01 in the lift"));
            return true;
        }
        Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::Enter, IE_Released, 0.f));
        TestTrue(TEXT("Restart clears facts, both gates and admission"), !NewMode->IsFinished()
            && NewWorld->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()->Snapshot().IsEmpty()
            && NewPawn->GetActorLocation().Size2D() < 5. && !NewMode->Bypass->IsPowered()
            && !NewMode->FindControl(Lift)->IsActive() && !NewMode->FindControl(Latch)->IsActive());
        UE_LOG(LogTemp, Display, TEXT("SFV_CH01_COMPLETE world=%s last=B11 pawn=%s restart=B01"),
            NewWorld->WorldType == EWorldType::PIE ? TEXT("PIE") : TEXT("Game"), *NewPawn->GetName());
        return true;
    }));
    return true;
}

#endif

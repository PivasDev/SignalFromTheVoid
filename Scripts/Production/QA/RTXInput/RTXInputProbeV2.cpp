#if WITH_DEV_AUTOMATION_TESTS

// Local diagnostic for the disposable c1a8149 Lab copy. No Slate or OS key injection.
#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Production/Interaction/SFVControl.h"
#include "Production/Lab/SFVLabMode.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"
#include "Production/Save/SFVRunSave.h"
#include "Tests/AutomationCommon.h"
#include "UObject/Package.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRTXInputProbeV2Test, "SFV.RTX.InputProbeV2",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

namespace RTXInputProbeV2
{
    int32 QuickMask()
    {
        return (UGameplayStatics::DoesSaveGameExist(TEXT("SFV_Production_Quick_A"), 0) ? 1 : 0)
             | (UGameplayStatics::DoesSaveGameExist(TEXT("SFV_Production_Quick_B"), 0) ? 2 : 0);
    }

    struct FStep
    {
        double Delay;
        TFunction<void()> Task;
    };

    class FSequence final : public IAutomationLatentCommand
    {
        FAutomationTestBase& Test;
        TWeakObjectPtr<ASFVOperator> PC;
        TWeakObjectPtr<ASFVExplorer> Pawn;
        TWeakObjectPtr<ASFVRunState> Run;
        TWeakObjectPtr<ASFVControl> Release, Route;
        TWeakObjectPtr<USFVInteractionSubsystem> Use;
        TWeakObjectPtr<USFVNarrativeSubsystem> Story;
        TWeakObjectPtr<USFVRunSaves> Saves;
        TArray<FStep> Steps;
        TArray<FString> Failures;
        int32 Index = 0;
        double Since = -1.;
        const TCHAR* Trial = TEXT("init");
        FKey LastKey;
        bool bSampleNext = false;
        bool bResumeSent = false;
        bool bObserve = false;
        bool bSawPress = false, bSawHold = false, bSawAction = false, bLostTarget = false;
        float Peak = 0.f;
        double ObservationStart = 0.;
        double FirstAction = -1.;
        int32 Samples = 0;
        int32 BeforeSave = 0;

        void After(double Delay, TFunction<void()> Task)
        {
            Steps.Add(FStep{Delay, MoveTemp(Task)});
        }

        void Expect(bool bOK, const TCHAR* What)
        {
            UE_LOG(LogTemp, Display, TEXT("RTX_PROBE CHECK trial=%s pass=%d %s"), Trial, bOK, What);
            if (!bOK) Failures.Add(FString::Printf(TEXT("RTX_PROBE %s: %s"), Trial, What));
        }

        bool OnTarget(ASFVControl* Control) const
        {
            return Use->Resolve(PC.Get()) == Control->Point;
        }

        bool Unlocked() const
        {
            return Release->IsActive() && Story->Has(TEXT("Lab.Release")) && Route->IsAvailable();
        }

        bool Inactive() const
        {
            return !Route->IsActive() && !Story->Has(TEXT("Lab.Route")) && !PC->IsHoldingUse();
        }

        bool Playing() const
        {
            return !UGameplayStatics::IsGamePaused(PC.Get()) && Run->Phase == ESFVRunPhase::Playing;
        }

        bool Paused() const
        {
            return UGameplayStatics::IsGamePaused(PC.Get()) && Run->Phase == ESFVRunPhase::Paused;
        }

        void Snapshot(const TCHAR* Where) const
        {
            UE_LOG(LogTemp, Display, TEXT("RTX_PROBE STATE trial=%s at=%s frame=%llu game=%.3f key=%s down=%d")
                TEXT(" justPressed=%d justReleased=%d hold=%d fraction=%.3f release=%d releaseFact=%d")
                TEXT(" route=%d routeFact=%d onRoute=%d paused=%d x=%.1f"),
                Trial, Where, uint64(GFrameCounter), PC->GetWorld()->GetTimeSeconds(), *LastKey.ToString(),
                PC->IsInputKeyDown(LastKey), PC->WasInputKeyJustPressed(LastKey), PC->WasInputKeyJustReleased(LastKey),
                PC->IsHoldingUse(), PC->HoldFraction(), Release->IsActive(), Story->Has(TEXT("Lab.Release")),
                Route->IsActive(), Story->Has(TEXT("Lab.Route")), OnTarget(Route.Get()),
                UGameplayStatics::IsGamePaused(PC.Get()), Pawn->GetActorLocation().X);
        }

        void Send(FKey Key, EInputEvent Event)
        {
            LastKey = Key;
            bSampleNext = true;
            const TCHAR* Label = Event == IE_Pressed ? TEXT("IE_Pressed")
                : Event == IE_Released ? TEXT("IE_Released") : TEXT("IE_Repeat");
            UE_LOG(LogTemp, Display, TEXT("RTX_PROBE SEND trial=%s frame=%llu game=%.3f key=%s event=%s"),
                Trial, uint64(GFrameCounter), PC->GetWorld()->GetTimeSeconds(), *Key.ToString(), Label);
            PC->InputKey(FInputKeyEventArgs::CreateSimulated(Key, Event, Event == IE_Released ? 0.f : 1.f));
        }

        void Tap(const TCHAR* Name, FKey Key, bool bSame)
        {
            After(.15, [this, Name, Key, bSame]()
            {
                Trial = Name;
                if (Key == EKeys::F5)
                {
                    BeforeSave = QuickMask();
                    Expect(Pawn->GetCharacterMovement()->IsMovingOnGround(), TEXT("grounded before F5"));
                }
                if (Key == EKeys::F9)
                    Expect(Pawn->GetActorLocation().X < -200., TEXT("moved away before F9"));
                if (Key == EKeys::E)
                    Expect(OnTarget(Release.Get()) && Release->IsAvailable() && !Release->IsActive()
                        && !Story->Has(TEXT("Lab.Release")), TEXT("fresh Release in focus"));
                if (Key == EKeys::P)
                    Expect(Playing() && !PC->IsInputKeyDown(Key), TEXT("playing with P up before pause"));
                Send(Key, IE_Pressed);
                if (bSame) Send(Key, IE_Released);
            });
            if (!bSame) After(.10, [this, Key]() { Send(Key, IE_Released); });
        }

        void Observe()
        {
            ++Samples;
            const bool bHold = PC->IsHoldingUse();
            const bool bAction = Route->IsActive() || Story->Has(TEXT("Lab.Route"));
            if (bAction && !bSawAction) FirstAction = PC->GetWorld()->GetTimeSeconds() - ObservationStart;
            if ((bHold && !bSawHold) || (bAction && !bSawAction)) Snapshot(TEXT("transition"));
            bSawPress |= PC->WasInputKeyJustPressed(EKeys::E);
            bSawHold |= bHold;
            bSawAction |= bAction;
            bLostTarget |= !OnTarget(Route.Get()) || !Route->IsAvailable();
            Peak = FMath::Max(Peak, PC->HoldFraction());
        }

        void StartObservation()
        {
            bObserve = true;
            bSawPress = bSawHold = bSawAction = bLostTarget = false;
            Peak = 0.f;
            Samples = 0;
            FirstAction = -1.;
            ObservationStart = PC->GetWorld()->GetTimeSeconds();
        }

        void FinishObservation(bool bBrief = false)
        {
            bObserve = false;
            const double Elapsed = PC->GetWorld()->GetTimeSeconds() - ObservationStart;
            UE_LOG(LogTemp, Display, TEXT("RTX_PROBE WINDOW trial=%s gameSeconds=%.3f sawJustPressed=%d")
                TEXT(" sawHolding=%d peak=%.3f sawAction=%d lostTarget=%d"),
                Trial, Elapsed, bSawPress, bSawHold, Peak, bSawAction, bLostTarget);
            Snapshot(TEXT("window-end"));
            if (bBrief)
                Expect(Elapsed > 0. && Elapsed < Route->HoldSeconds && !bLostTarget,
                    TEXT("brief repeats ended before Route threshold with target available"));
            else
                Expect(Elapsed >= .8 && !bLostTarget, TEXT("at least 0.8 game seconds on available Route"));
        }

        // Reset only between independent scenarios.
        void ResetRoute(const TCHAR* ResetName, const TCHAR* ReleaseName)
        {
            After(.15, [this, ResetName]()
            {
                Trial = ResetName;
                Expect(Saves->Read(TEXT("Quick")), TEXT("restore pre-Release Quick for independent control"));
            });
            Tap(ReleaseName, EKeys::E, false);
        }

        void BeginFlush(const TCHAR* Name)
        {
            After(.15, [this, Name]()
            {
                Trial = Name;
                Expect(Unlocked() && Inactive(), TEXT("unlocked, inactive Route with no previous fact"));
                PC->SetControlRotation((Route->Point->GetComponentLocation() - Pawn->GetPawnViewLocation()).Rotation());
            });
            After(.15, [this]()
            {
                Expect(OnTarget(Route.Get()) && !PC->IsInputKeyDown(EKeys::E), TEXT("Route in focus and E up"));
                Send(EKeys::E, IE_Pressed);
            });
            After(.20, [this]()
            {
                Snapshot(TEXT("before-flush"));
                Expect(PC->IsInputKeyDown(EKeys::E) && PC->IsHoldingUse() && PC->HoldFraction() > 0.f
                    && PC->HoldFraction() < 1.f && OnTarget(Route.Get()), TEXT("partial hold before flush"));
                PC->FlushPressedKeys();
                Snapshot(TEXT("after-flush"));
                Expect(Inactive(), TEXT("flush cancels hold synchronously"));
            });
        }

        void ObserveAfterFlush()
        {
            Expect(Inactive() && !PC->IsInputKeyDown(EKeys::E) && OnTarget(Route.Get()),
                TEXT("E cleared and Route remains in focus"));
            StartObservation();
        }

        void CheckNoUse()
        {
            Expect(!bSawHold && Peak == 0.f, TEXT("no hold restarted without a new physical press"));
            Expect(!bSawAction, TEXT("no activation or story fact without a new physical press"));
        }

        void FlushTrial(bool bRepeat)
        {
            BeginFlush(bRepeat ? TEXT("Route.repeat") : TEXT("Route.release"));
            // Let Enhanced Input process the flush-generated release before simulating focus return.
            After(.16, [this, bRepeat]()
            {
                ObserveAfterFlush();
                Send(EKeys::E, bRepeat ? IE_Repeat : IE_Released);
            });
            After(.82, [this, bRepeat]()
            {
                FinishObservation();
                CheckNoUse();
                if (bRepeat) Send(EKeys::E, IE_Released);
            });
        }

        void FreshPress(const TCHAR* Name)
        {
            After(.15, [this, Name]()
            {
                Trial = Name;
                Expect(Inactive() && !PC->IsInputKeyDown(EKeys::E) && OnTarget(Route.Get()),
                    TEXT("E up and idle before new press"));
                StartObservation();
                Send(EKeys::E, IE_Pressed);
            });
            After(.82, [this]()
            {
                FinishObservation();
                Expect(bSawPress && bSawHold && Peak > 0.f && Route->IsActive() && Story->Has(TEXT("Lab.Route")),
                    TEXT("new press completed Route"));
                if (bSawAction) Expect(FirstAction >= Route->HoldSeconds, TEXT("fresh hold consumed the full duration"));
                Send(EKeys::E, IE_Released);
            });
        }

        void RepeatSeries(bool bBrief)
        {
            BeginFlush(bBrief ? TEXT("Route.brief") : TEXT("Route.series"));
            // Each repeat gets its own frame and a next-tick sample. No new IE_Pressed is sent.
            const int32 Count = bBrief ? 3 : 21;
            After(.16, [this]()
            {
                ObserveAfterFlush();
                Send(EKeys::E, IE_Repeat);
            });
            for (int32 N = 1; N < Count; ++N)
                After(.04, [this]() { Send(EKeys::E, IE_Repeat); });
            After(.04, [this, Count, bBrief]()
            {
                FinishObservation(bBrief);
                UE_LOG(LogTemp, Display, TEXT("RTX_PROBE SERIES trial=%s repeats=%d samples=%d firstAction=%.3f"),
                    Trial, Count, Samples, FirstAction);
                Expect(Samples >= Count, TEXT("sampled at least one tick per repeat"));
                CheckNoUse();
                Send(EKeys::E, IE_Released);
            });
            After(.15, [this]()
            {
                Snapshot(TEXT("series-released"));
                Expect(!PC->IsInputKeyDown(EKeys::E) && !PC->IsHoldingUse() && PC->HoldFraction() == 0.f,
                    TEXT("full release cleared E and any restarted hold"));
                if (!bSawAction) Expect(!Route->IsActive() && !Story->Has(TEXT("Lab.Route")),
                    TEXT("release did not commit the action"));
            });
        }

    public:
        FSequence(FAutomationTestBase& InTest, ASFVOperator* Controller, ASFVControl* Left, ASFVControl* Right)
            : Test(InTest), PC(Controller), Pawn(Controller->GetPawn<ASFVExplorer>()),
              Run(Controller->GetWorld()->GetGameState<ASFVRunState>()), Release(Left), Route(Right),
              Use(Controller->GetWorld()->GetSubsystem<USFVInteractionSubsystem>()),
              Story(Controller->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()),
              Saves(Controller->GetGameInstance()->GetSubsystem<USFVRunSaves>())
        {
            After(.4, [this]()
            {
                Expect(Run->Phase == ESFVRunPhase::Playing && Run->ChapterId == TEXT("Lab")
                    && !Release->IsActive() && Inactive() && FMath::IsNearlyEqual(Route->HoldSeconds, .65f)
                    && Pawn->GetActorLocation().Size2D() < 5., TEXT("fresh Lab at start, 0.65 second Route"));
            });
            // The split F5 creates Quick A, matching the original short F5 test with A already present.
            for (const bool bSame : {false, true})
            {
                // Allow the 2.5 s feedback from Quick A to expire before testing the short tap.
                if (bSame) After(2.55, []() {});
                Tap(bSame ? TEXT("F5.same") : TEXT("F5.split"), EKeys::F5, bSame);
                After(.15, [this]()
                {
                    const int32 Mask = QuickMask();
                    UE_LOG(LogTemp, Display, TEXT("RTX_PROBE SAVE trial=%s before=%d after=%d A=%d B=%d notice=%s"),
                        Trial, BeforeSave, Mask, Mask & 1, (Mask >> 1) & 1, *PC->Notice().ToString());
                    Expect((BeforeSave == 0 && Mask == 1) || (BeforeSave == 1 && Mask == 3),
                        TEXT("F5 created exactly one new Quick generation"));
                });
            }
            for (const bool bSame : {true, false})
            {
                After(.12, [this]()
                {
                    Pawn->GetCharacterMovement()->StopMovementImmediately();
                    Pawn->SetActorLocation(FVector(-250., 0., 92.));
                });
                Tap(bSame ? TEXT("F9.same") : TEXT("F9.split"), EKeys::F9, bSame);
                After(.20, [this]()
                {
                    Snapshot(TEXT("after-load"));
                    Expect(Pawn->GetActorLocation().Size2D() < 5., TEXT("F9 restored saved position"));
                });
            }
            After(.10, [this]()
            {
                Pawn->GetCharacterMovement()->StopMovementImmediately();
                Pawn->SetActorLocation(FVector(0., 0., 92.));
                PC->SetControlRotation(FRotator::ZeroRotator);
            });
            Tap(TEXT("Release.same"), EKeys::E, true);
            After(.15, [this]()
            {
                Snapshot(TEXT("after-use"));
                Expect(Unlocked(), TEXT("instant E activated Release and unlocked Route"));
                if (Release->IsActive()) Expect(Saves->Read(TEXT("Quick")), TEXT("reset one-shot fixture"));
            });
            Tap(TEXT("Release.split"), EKeys::E, false);
            After(.15, [this]()
            {
                Snapshot(TEXT("after-use"));
                Expect(Unlocked(), TEXT("instant E activated Release and unlocked Route"));
            });
            FlushTrial(true);
            ResetRoute(TEXT("reset"), TEXT("Release.reset"));
            FlushTrial(false);
            FreshPress(TEXT("Route.fresh"));
            for (const bool bSame : {true, false})
            {
                Tap(bSame ? TEXT("P.same") : TEXT("P.split"), EKeys::P, bSame);
                After(.15, [this]()
                {
                    Snapshot(TEXT("pause"));
                    Expect(Paused(), TEXT("P paused game and phase"));
                    bResumeSent = Paused();
                    if (bResumeSent)
                    {
                        Trial = TEXT("P.resume");
                        Send(EKeys::P, IE_Pressed);
                    }
                });
                After(.10, [this]()
                {
                    if (bResumeSent) Send(EKeys::P, IE_Released);
                });
                After(.15, [this]()
                {
                    if (bResumeSent)
                    {
                        Snapshot(TEXT("resume"));
                        Expect(Playing() && !PC->IsInputKeyDown(EKeys::P), TEXT("playing after pause trial"));
                    }
                    else
                    {
                        UE_LOG(LogTemp, Display, TEXT("RTX_PROBE SKIP trial=%s no confirmed pause to resume"), Trial);
                    }
                });
            }

            // End of the original 44 steps. Model a release outside the window by delivering
            // nothing after the engine's own flush. The next explicit E press must still work.
            ResetRoute(TEXT("reset.outside"), TEXT("Release.outside"));
            BeginFlush(TEXT("Route.outside"));
            After(.16, [this]() { ObserveAfterFlush(); });
            After(.82, [this]()
            {
                FinishObservation();
                CheckNoUse();
                Expect(!bSawPress, TEXT("no unexpected press during the silent interval"));
            });
            FreshPress(TEXT("Route.outsideFresh"));

            ResetRoute(TEXT("reset.series"), TEXT("Release.series"));
            RepeatSeries(false);
            ResetRoute(TEXT("reset.brief"), TEXT("Release.brief"));
            RepeatSeries(true);
            FreshPress(TEXT("Route.briefFresh"));

            // Probe a short resume independently, even if a short pause was dropped earlier.
            Tap(TEXT("P.setup"), EKeys::P, false);
            After(.15, [this]()
            {
                Snapshot(TEXT("pause"));
                bResumeSent = Paused() && !PC->IsInputKeyDown(EKeys::P);
                Expect(bResumeSent, TEXT("confirmed pause and P up before short resume"));
                if (bResumeSent)
                {
                    Trial = TEXT("P.resume.same");
                    Send(EKeys::P, IE_Pressed);
                    Send(EKeys::P, IE_Released);
                }
            });
            After(.15, [this]()
            {
                if (bResumeSent)
                {
                    Snapshot(TEXT("resume"));
                    Expect(Playing() && !PC->IsInputKeyDown(EKeys::P), TEXT("short P resumed game and phase"));
                }
                bResumeSent = UGameplayStatics::IsGamePaused(PC.Get());
                if (bResumeSent)
                {
                    Trial = TEXT("P.recover");
                    Send(EKeys::P, IE_Pressed);
                }
            });
            After(.10, [this]() { if (bResumeSent) Send(EKeys::P, IE_Released); });
            After(.15, [this]()
            {
                if (bResumeSent)
                    Expect(Playing() && !PC->IsInputKeyDown(EKeys::P), TEXT("split P recovered from failed resume"));
            });
        }

        virtual bool Update() override
        {
            if (!PC.IsValid() || !Pawn.IsValid() || PC->GetPawn() != Pawn.Get() || !Run.IsValid()
                || !Release.IsValid() || !Route.IsValid() || !Use.IsValid() || !Story.IsValid()
                || !Saves.IsValid() || GetCurrentRunTime() > 60.)
            {
                Test.AddError(FString::Printf(TEXT("RTX_PROBE lost Lab session or timed out at %s"), Trial));
            }
            else
            {
                if (bSampleNext) Snapshot(TEXT("next-tick"));
                bSampleNext = false;
                if (bObserve) Observe();
                const double Now = PC->GetWorld()->GetUnpausedTimeSeconds();
                if (Since < 0.) Since = Now;
                if (Now - Since < Steps[Index].Delay) return false;
                Since = Now;
                Steps[Index++].Task();
                if (Index < Steps.Num()) return false;
                UE_LOG(LogTemp, Display, TEXT("RTX_PROBE COMPLETE steps=%d failures=%d"), Index, Failures.Num());
            }
            // Report all defects together, so a dropped short key cannot suppress the flush controls.
            for (const FString& Failure : Failures) Test.AddError(Failure);
            return true;
        }
    };
}

bool FRTXInputProbeV2Test::RunTest(const FString& Parameters)
{
    FString UserDir;
    if (!FParse::Param(FCommandLine::Get(), TEXT("SFVLabQA"))
        || !FParse::Value(FCommandLine::Get(), TEXT("UserDir="), UserDir)
        || UserDir.IsEmpty() || FPaths::IsRelative(UserDir) || FParse::Param(FCommandLine::Get(), TEXT("SFVContinue")))
    {
        AddError(TEXT("RTX_PROBE requires -SFVLabQA and a fresh absolute -UserDir, without -SFVContinue."));
        return false;
    }
    const FString SaveDir = FPaths::ProjectSavedDir() / TEXT("SaveGames");
    TArray<FString> Existing;
    IFileManager::Get().FindFiles(Existing, *(SaveDir / TEXT("*.sav")), true, false);
    if (!FPaths::IsSamePath(SaveDir, UserDir / TEXT("Saved/SaveGames"))
        || FPaths::IsSamePath(SaveDir, FPaths::ProjectDir() / TEXT("Saved/SaveGames"))
        || !Existing.IsEmpty() || RTXInputProbeV2::QuickMask() != 0)
    {
        AddError(TEXT("RTX_PROBE refuses a shared or nonempty SaveGames directory: ") + SaveDir);
        return false;
    }
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!World || World->WorldType != EWorldType::Game || !World->GetAuthGameMode<ASFVLabMode>()
        || World->GetOutermost()->GetName() != TEXT("/Engine/Maps/Entry"))
    {
        AddError(TEXT("RTX_PROBE requires a standalone Entry game with SFVLabMode."));
        return false;
    }
    auto* PC = Cast<ASFVOperator>(World->GetFirstPlayerController());
    auto* Run = World->GetGameState<ASFVRunState>();
    ASFVControl* Release = nullptr;
    ASFVControl* Route = nullptr;
    for (TActorIterator<ASFVControl> It(World); It; ++It)
    {
        if (It->State->PersistentId == TEXT("Lab.Release")) Release = *It;
        if (It->State->PersistentId == TEXT("Lab.Route")) Route = *It;
    }
    if (!PC || !PC->IsLocalController() || !PC->GetPawn<ASFVExplorer>() || !PC->GetGameInstance()
        || !Run || Run->ChapterId != TEXT("Lab") || !Release || !Route)
    {
        AddError(TEXT("RTX_PROBE missing local Lab operator, pawn, run or controls."));
        return false;
    }
    const auto* Reconcile = IConsoleManager::Get().FindConsoleVariable(TEXT("Input.AutoReconcilePressedEventsOnFirstRepeat"));
    UE_LOG(LogTemp, Display, TEXT("RTX_PROBE BEGIN controller=%s reconcile=%d savedir=%s"),
        *PC->GetName(), Reconcile ? Reconcile->GetInt() : -1, *SaveDir);
    AddCommand(new RTXInputProbeV2::FSequence(*this, PC, Release, Route));
    return true;
}

#endif

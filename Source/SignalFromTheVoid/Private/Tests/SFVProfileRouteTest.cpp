#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Graphics/SFVGraphicsSubsystem.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/CoreDelegates.h"
#include "Player/SFVCharacter.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace SFVBench
{
    // One traversal takes 20 s. Warm up once, then measure three identical laps.
    constexpr double Warmup = 20.;
    constexpr double Duration = 60.;

    struct FSamples
    {
        double Start = 0.;
        double Previous = 0.;
        TArray<double> Times;
        FDelegateHandle Frame;
        bool bCaptured = false;

        void EndFrame()
        {
            const double Now = FPlatformTime::Seconds();
            if (Previous >= Start + Warmup) Times.Add((Now - Previous) * 1000.);
            Previous = Now;
        }
    };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVProfileRouteTest, "SFV.Benchmark.Profiles",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVProfileRouteTest::RunTest(const FString& Parameters)
{
    using namespace SFVBench;
    if (!FParse::Param(FCommandLine::Get(), TEXT("SFVProfileQA")) || !FApp::CanEverRender())
    {
        AddInfo(TEXT("Use -SFVProfileQA in a dedicated rendered test run."));
        return true;
    }
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* Controller = World ? World->GetFirstPlayerController() : nullptr;
    auto* Character = Controller ? Controller->GetPawn<ASFVCharacter>() : nullptr;
    if (!Character || !World->GetMapName().EndsWith(TEXT("L_Relay"))) return false;

    const auto PC = MakeWeakObjectPtr(Controller);
    const auto Pawn = MakeWeakObjectPtr(Character);
    const auto Settings = MakeWeakObjectPtr(World->GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>());
    const auto Origin = Character->GetActorLocation();
    const auto InitialView = Controller->GetControlRotation();
    const auto Movement = Character->GetCharacterMovement()->MovementMode;
    Character->GetCharacterMovement()->StopMovementImmediately();
    Character->GetCharacterMovement()->SetMovementMode(MOVE_Flying);

    for (const auto Profile : {ESFVGraphicsPreset::Economy, ESFVGraphicsPreset::Balanced, ESFVGraphicsPreset::High})
    {
        const auto Sample = MakeShared<FSamples>();
        AddCommand(new FFunctionLatentCommand([this, Sample, Profile, PC, Pawn, Settings, Origin]()
        {
            if (!PC.IsValid() || !Pawn.IsValid() || !Settings.IsValid())
            {
                FCoreDelegates::OnEndFrame.Remove(Sample->Frame);
                AddError(TEXT("Benchmark lost play world"));
                return true;
            }
            if (!Sample->Frame.IsValid())
            {
                if (!Settings->Preview(Settings->Preset(Profile), 180.f))
                {
                    AddError(TEXT("Profile refused"));
                    return true;
                }
                Sample->Start = FPlatformTime::Seconds();
                Sample->Frame = FCoreDelegates::OnEndFrame.AddSP(Sample, &FSamples::EndFrame);
            }

            const double Age = FPlatformTime::Seconds() - Sample->Start;
            const double T = FMath::Fmod(Age, 20.);
            const double X = T < 8. ? T / 8. : (T < 10. ? 1. : FMath::Max(0., 1. - (T - 10.) / 8.));
            const double Yaw = 180. * (FMath::Clamp((T - 8.) / 2., 0., 1.) + FMath::Clamp((T - 18.) / 2., 0., 1.));
            Pawn->SetActorLocation(Origin + FVector(1660. * X, 0, 3));
            PC->SetControlRotation(FRotator(0, Yaw, 0));
            if (!Sample->bCaptured && Age > 3.)
            {
                FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("SFVProfile%d.png"), int32(Profile)), false, false);
                Sample->bCaptured = true;
            }
            if (Age < Warmup + Duration) return false;

            FCoreDelegates::OnEndFrame.Remove(Sample->Frame);
            auto& Frames = Sample->Times;
            if (Frames.Num() > 0)
            {
                double Sum = 0.;
                for (const double MS : Frames) Sum += MS;
                Frames.Sort();
                const auto Applied = Scalability::GetQualityLevels();
                const auto Requested = Settings->Preset(Profile);
                TestTrue(TEXT("Measured requested profile"), Applied.ResolutionQuality == Requested.ResolutionPercent
                    && Applied.ShadowQuality == Requested.Shadows);
                const FString Stats = FString::Printf(
                    TEXT("SFV_ROUTE profile=%d resolution=%.0f shadows=%d frames=%d seconds=%.2f fps=%.2f p95_ms=%.2f max_ms=%.2f"),
                    int32(Profile), Applied.ResolutionQuality, Applied.ShadowQuality, Frames.Num(), Sum / 1000.,
                    Frames.Num() * 1000. / Sum, Frames[FMath::CeilToInt(.95 * Frames.Num()) - 1], Frames.Last());
                UE_LOG(LogTemp, Display, TEXT("%s"), *Stats);
                TestTrue(TEXT("Sixty second sample"), Sum > 59000.);
            }
            else AddError(TEXT("No frames captured"));
            Settings->Revert();
            return true;
        }));
    }
    AddCommand(new FDelayedFunctionLatentCommand([PC, Pawn, Origin, InitialView, Movement]()
    {
        if (PC.IsValid()) PC->SetControlRotation(InitialView);
        if (Pawn.IsValid())
        {
            Pawn->SetActorLocation(Origin);
            Pawn->GetCharacterMovement()->SetMovementMode(Movement);
        }
    }));
    return true;
}

#endif

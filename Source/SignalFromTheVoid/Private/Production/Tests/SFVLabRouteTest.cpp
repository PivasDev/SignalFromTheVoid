#if WITH_DEV_AUTOMATION_TESTS && UE_BUILD_DEVELOPMENT

#include "DynamicRHI.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "Graphics/SFVGraphicsSubsystem.h"
#include "HAL/PlatformMemory.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Parse.h"
#include "Production/Player/SFVExplorer.h"
#include "RHIStats.h"
#include "RenderTimer.h"
#include "Tests/AutomationCommon.h"

namespace SFVLabRoute
{
    constexpr double LapSeconds = 8.;
    constexpr double MeasureSeconds = 3. * LapSeconds;

    struct FCounter
    {
        double Sum = 0.;
        int32 Count = 0;

        void Record(double Value)
        {
            if (Value <= 0.) return;
            Sum += Value;
            ++Count;
        }

        FString Mean() const
        {
            return Count ? FString::Printf(TEXT("%.2f"), Sum / Count) : TEXT("n/a");
        }
    };

    struct FSamples
    {
        FDelegateHandle Frame;
        double WarmupStart = 0.;
        double Start = 0.;
        double Previous = 0.;
        TArray<double> Times;
        FCounter Game, Render, GPU, Draws;
        int32 Over50 = 0;
        int32 Turnarounds = 0;

        bool IsComplete() const { return Start > 0. && Previous - Start >= MeasureSeconds; }

        void EndFrame()
        {
            if (IsComplete()) return;
            const double Now = FPlatformTime::Seconds();
            if (Now - WarmupStart < LapSeconds) return;
            if (Start == 0.)
            {
                Start = Previous = Now;
                return;
            }

            const double Milliseconds = (Now - Previous) * 1000.;
            Times.Add(Milliseconds);
            if (Milliseconds > 50.) ++Over50;
            Previous = Now;
            // Same counters as stat unit. Backend timings can lag the wall clock by several frames.
            Game.Record(FPlatformTime::ToMilliseconds(GGameThreadTime));
            Render.Record(FPlatformTime::ToMilliseconds(GRenderThreadTime));
            GPU.Record(FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
            Draws.Record(GNumDrawCallsRHI[0]);
        }

        void Report(ESFVGraphicsPreset Profile, APlayerController& Controller)
        {
            const double Seconds = Previous - Start;
            Times.Sort();
            const int32 Count = Times.Num();
            int32 Width = 0, Height = 0;
            Controller.GetViewportSize(Width, Height);
            const auto Quality = Scalability::GetQualityLevels();
            FTextureMemoryStats Textures;
            RHIGetTextureMemoryStats(Textures);
            constexpr double MiB = 1024. * 1024.;
            UE_LOG(LogTemp, Display, TEXT("SFV_LAB_ROUTE profile=%d resolution=%.0f shadows=%d frames=%d seconds=%.2f fps=%.2f ")
                TEXT("avg_ms=%.2f p95_ms=%.2f p99_ms=%.2f max_ms=%.2f over50=%d viewport=%dx%d ")
                TEXT("gt_ms=%s rt_ms=%s gpu_ms=%s draws=%s valid_gt=%d valid_rt=%d valid_gpu=%d valid_draws=%d ")
                TEXT("working_set_mib=%.1f streaming_mib=%.1f nonstreaming_mib=%.1f texture_pool_mib=%.1f"),
                int32(Profile), Quality.ResolutionQuality, Quality.ShadowQuality, Count, Seconds, Count / Seconds,
                Seconds * 1000. / Count, Times[FMath::CeilToInt(.95 * Count) - 1], Times[FMath::CeilToInt(.99 * Count) - 1],
                Times.Last(), Over50, Width, Height, *Game.Mean(), *Render.Mean(), *GPU.Mean(), *Draws.Mean(),
                Game.Count, Render.Count, GPU.Count, Draws.Count, FPlatformMemory::GetStats().UsedPhysical / MiB,
                Textures.StreamingMemorySize / MiB, Textures.NonStreamingMemorySize / MiB, Textures.TexturePoolSize / MiB);
        }
    };

    bool Matches(const FSFVGraphicsProfile& Preset)
    {
        const auto Applied = Scalability::GetQualityLevels();
        return Applied.ResolutionQuality == Preset.ResolutionPercent && Applied.ShadowQuality == Preset.Shadows
            && Applied.TextureQuality == Preset.Textures && Applied.ReflectionQuality == Preset.Reflections
            && Applied.EffectsQuality == Preset.Effects && Applied.PostProcessQuality == Preset.PostProcess
            && Applied.AntiAliasingQuality == Preset.AntiAliasing && Applied.ViewDistanceQuality == Preset.ViewDistance;
    }
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVLabRouteTest, "SFV.Benchmark.Lab",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVLabRouteTest::RunTest(const FString& Parameters)
{
    using namespace SFVLabRoute;
    if (!FParse::Param(FCommandLine::Get(), TEXT("SFVLabQA")))
    {
        AddInfo(TEXT("Run separately with -SFVLabQA on the rendered lab map."));
        return true;
    }
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestTrue(TEXT("Rendered standalone lab"), FApp::CanEverRender() && World
        && World->WorldType == EWorldType::Game && World->GetAuthGameMode()
        && World->GetAuthGameMode()->GetClass()->GetPathName() == TEXT("/Script/SignalFromTheVoid.SFVLabMode")))
        return false;

    const auto PC = MakeWeakObjectPtr(World->GetFirstPlayerController());
    if (!TestTrue(TEXT("Lab player controller"), PC.IsValid())) return false;
    int32 Width = 0, Height = 0;
    PC->GetViewportSize(Width, Height);
    if (!TestTrue(TEXT("Active game viewport"), Width > 0 && Height > 0)) return false;
    const auto Player = MakeWeakObjectPtr(PC->GetPawn<ASFVExplorer>());
    const auto Settings = MakeWeakObjectPtr(World->GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>());
    if (!TestTrue(TEXT("Idle lab player and graphics settings"), Player.IsValid() && Settings.IsValid()
        && !Settings->IsPreviewing() && Player->GetActorLocation().Size2D() < 5.)) return false;

    const auto Before = Scalability::GetQualityLevels();
    const auto Origin = Player->GetActorTransform();
    const auto View = PC->GetControlRotation();
    const auto Mode = Player->GetCharacterMovement()->MovementMode;
    PC->SetIgnoreMoveInput(true);
    PC->SetIgnoreLookInput(true);
    Player->GetCharacterMovement()->StopMovementImmediately();
    Player->GetCharacterMovement()->SetMovementMode(MOVE_Flying);

    for (const auto Profile : {ESFVGraphicsPreset::Economy, ESFVGraphicsPreset::Balanced, ESFVGraphicsPreset::High})
    {
        const auto Sample = MakeShared<FSamples>();
        AddCommand(new FFunctionLatentCommand([this, Sample, Profile, PC, Player, Settings, Origin, Before]()
        {
            if (!PC.IsValid() || !Player.IsValid() || !Settings.IsValid() || PC->GetPawn() != Player.Get())
            {
                FCoreDelegates::OnEndFrame.Remove(Sample->Frame);
                if (Settings.IsValid()) Settings->Revert();
                AddError(TEXT("Lab benchmark lost its game world"));
                return true;
            }
            const auto Requested = Settings->Preset(Profile);
            if (!Sample->Frame.IsValid())
            {
                if (!Settings->Preview(Requested, 90.f) || !Matches(Requested))
                {
                    Settings->Revert();
                    AddError(TEXT("Lab profile was not applied"));
                    return true;
                }
                Sample->Times.Reserve(8192);
                Sample->WarmupStart = FPlatformTime::Seconds();
                Sample->Frame = FCoreDelegates::OnEndFrame.AddSP(Sample, &FSamples::EndFrame);
            }

            const double Now = FPlatformTime::Seconds();
            if (!Sample->IsComplete() && Now - Sample->WarmupStart < 60.)
            {
                const double Age = Now - (Sample->Start > 0. ? Sample->Start : Sample->WarmupStart);
                const double Phase = UE_DOUBLE_TWO_PI * Age / LapSeconds;
                const double Back = .5 * (1. - FMath::Cos(Phase));
                Player->SetActorLocation(Origin.GetLocation() - FVector(360. * Back, 0, 0));
                PC->SetControlRotation(FRotator(-8. * Back, 35. * FMath::Sin(Phase), 0));
                if (Sample->Start > 0. && FMath::FloorToInt(Age / LapSeconds) == Sample->Turnarounds
                    && Player->GetActorLocation().X <= Origin.GetLocation().X - 355.)
                    ++Sample->Turnarounds;
                return false;
            }
            FCoreDelegates::OnEndFrame.Remove(Sample->Frame);
            if (TestTrue(TEXT("Three complete measured laps on the requested preset"),
                Sample->IsComplete() && Sample->Turnarounds == 3 && Settings->IsPreviewing() && Matches(Requested)))
                Sample->Report(Profile, *PC.Get());
            Settings->Revert();
            TestTrue(TEXT("Restored graphics"), !Settings->IsPreviewing() && Scalability::GetQualityLevels() == Before);
            return true;
        }));
    }
    AddCommand(new FDelayedFunctionLatentCommand([PC, Player, Origin, View, Mode]()
    {
        if (Player.IsValid())
        {
            Player->SetActorTransform(Origin);
            Player->GetCharacterMovement()->SetMovementMode(Mode);
        }
        if (PC.IsValid())
        {
            PC->SetControlRotation(View);
            PC->SetIgnoreLookInput(false);
            PC->SetIgnoreMoveInput(false);
        }
    }));
    return true;
}

#endif

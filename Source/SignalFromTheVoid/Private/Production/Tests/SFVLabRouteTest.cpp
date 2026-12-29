#if WITH_DEV_AUTOMATION_TESTS && UE_BUILD_DEVELOPMENT

#include "DynamicRHI.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "Graphics/SFVGraphicsSubsystem.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMemory.h"
#include "Misc/App.h"
#include "Misc/AutomationTest.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Tests/SFVLowVideoMemory.h"
#include "RHIStats.h"
#include "RenderTimer.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"
#include "Widgets/SWindow.h"

namespace SFVLabRoute
{
    bool MatchesLowWindow(const APlayerController& Controller, FIntPoint Output)
    {
        const auto* World = Controller.GetWorld();
        auto* Client = World ? World->GetGameViewport() : nullptr;
        static const auto* Cap = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
        if (!Client || !Client->Viewport) return false;
        const auto Window = Client->GetWindow();
        return Window.IsValid() && Window->IsVisible() && !Window->IsWindowMinimized()
            && Client->Viewport->GetWindowMode() == EWindowMode::Windowed
            && Client->Viewport->GetSizeXY() == Output && Cap && Cap->GetFloat() == 30.f;
    }

    struct FCounter
    {
        double Sum = 0.;
        int32 Count = 0;
        TArray<double> Values;

        void Record(double Value, bool bTrackP95 = false)
        {
            if (Value <= 0. || !FMath::IsFinite(Value)) return;
            Sum += Value;
            ++Count;
            if (bTrackP95) Values.Add(Value);
        }

        FString Mean() const
        {
            return Count ? FString::Printf(TEXT("%.2f"), Sum / Count) : TEXT("n/a");
        }

        FString P95()
        {
            if (Values.IsEmpty()) return TEXT("n/a");
            Values.Sort();
            return FString::Printf(TEXT("%.2f"), Values[FMath::CeilToInt(.95 * Values.Num()) - 1]);
        }
    };

    FString LowFramePath(int32 Run)
    {
        return FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("LowFrames"), FString::Printf(TEXT("Run%d.csv"), Run));
    }

    struct FLowFrame
    {
        double Wall, Delta, Idle, Overshoot;
        double Game, Render, GPU;
        int32 Draws;
        bool bFocused;
    };

    struct FSamples
    {
        explicit FSamples(int32 InLowRun)
            : LowRun(InLowRun), LapSeconds(LowRun ? 12. : 8.), Laps(LowRun ? 15 : 3)
        {
            Times.Reserve(8192);
            if (LowRun)
            {
                Game.Values.Reserve(8192);
                Render.Values.Reserve(8192);
                GPU.Values.Reserve(8192);
                LowFrames.Reserve(8192);
            }
        }

        const int32 LowRun;
        const double LapSeconds;
        const int32 Laps;
        FDelegateHandle Frame;
        double WarmupStart = 0.;
        double Start = 0.;
        double Previous = 0.;
        TArray<double> Times;
        TArray<FLowFrame> LowFrames;
        FCounter Game, Render, GPU, Draws;
        FVideoMemory Video;
        int32 Over50 = 0;
        int32 Over100 = 0;
        int32 Turnarounds = 0;
        int32 Returns = 0;
        bool bCheckedEndpoint = false;
        bool bValidTiming = true;

        bool IsComplete() const { return Start > 0. && Previous - Start >= Laps * LapSeconds; }

        void EndFrame()
        {
            if (IsComplete()) return;
            const double Now = FPlatformTime::Seconds();
            if (Now - WarmupStart < LapSeconds) return;
            if (Start == 0.)
            {
                Start = Previous = Now;
                if (LowRun) Video.Record(Now);
                return;
            }

            const double Milliseconds = (Now - Previous) * 1000.;
            if (!FMath::IsFinite(Milliseconds) || Milliseconds <= 0.) bValidTiming = false;
            Times.Add(Milliseconds);
            if (Milliseconds > 50.) ++Over50;
            if (Milliseconds > 100.) ++Over100;
            Previous = Now;
            // Same counters as stat unit. Backend timings can lag the wall clock by several frames.
            const double GameMs = FPlatformTime::ToMilliseconds(GGameThreadTime);
            const double RenderMs = FPlatformTime::ToMilliseconds(GRenderThreadTime);
            const double GPUMs = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
            const int32 DrawCount = GNumDrawCallsRHI[0];
            Game.Record(GameMs, LowRun != 0);
            Render.Record(RenderMs, LowRun != 0);
            GPU.Record(GPUMs, LowRun != 0);
            Draws.Record(DrawCount);
            if (LowRun)
            {
                LowFrames.Add(FLowFrame{Milliseconds, FApp::GetDeltaTime() * 1000., FApp::GetIdleTime() * 1000.,
                    FApp::GetIdleTimeOvershoot() * 1000., GameMs, RenderMs, GPUMs, DrawCount, FApp::HasFocus()});
                Video.Record(Now);
            }
        }

        bool SaveLowFrames() const
        {
            if (LowFrames.IsEmpty() || LowFrames.Num() != Times.Num()) return false;
            FString CSV = TEXT("frame,frame_ms,delta_ms,idle_ms,overshoot_ms,gt_ms,rt_ms,gpu_ms,draws,focused\n");
            CSV.Reserve(128 * LowFrames.Num());
            int32 Ordinal = 0;
            for (const FLowFrame& Row : LowFrames)
            {
                CSV.Appendf(TEXT("%d,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%.9f,%d,%d\n"), ++Ordinal,
                    Row.Wall, Row.Delta, Row.Idle, Row.Overshoot, Row.Game, Row.Render, Row.GPU,
                    Row.Draws, Row.bFocused ? 1 : 0);
            }
            const FString Path = LowFramePath(LowRun);
            IFileManager& Files = IFileManager::Get();
            return Files.MakeDirectory(*FPaths::GetPath(Path), true) && !Files.FileExists(*Path)
                && FFileHelper::SaveStringToFile(CSV, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,
                    &Files, FILEWRITE_NoReplaceExisting);
        }

        bool Report(ESFVGraphicsPreset Profile, APlayerController& Controller)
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
            const auto Memory = FPlatformMemory::GetStats();
            FString Prefix = TEXT("SFV_LAB_ROUTE");
            FString SlowFrames, Details;
            if (LowRun)
            {
                if (!bValidTiming || !Count || !Game.Count || !Render.Count || !GPU.Count || !Draws.Count
                    || Textures.StreamingMemorySize <= 0 || Textures.NonStreamingMemorySize <= 0
                    || Textures.TexturePoolSize <= 0 || !Memory.UsedPhysical || !Memory.UsedVirtual
                    || Memory.PeakUsedPhysical < Memory.UsedPhysical || Memory.PeakUsedVirtual < Memory.UsedVirtual
                    || !Memory.AvailablePhysical || !Video.Samples || Video.Failures)
                    return false;
                Prefix = FString::Printf(TEXT("SFV_LOW_ROUTE run=%d"), LowRun);
                SlowFrames = FString::Printf(TEXT(" over100=%d"), Over100);
                // Windows peaks are cumulative for this process, including startup and preceding runs.
                Details = FString::Printf(TEXT(" gt_p95_ms=%s rt_p95_ms=%s gpu_p95_ms=%s ")
                    TEXT("peak_working_set_mib=%.1f commit_mib=%.1f peak_commit_mib=%.1f available_ram_mib=%.1f ")
                    TEXT("warmup_s=%.0f laps=%d lap_s=%.0f turnarounds=%d returns=%d cap=30 actual_warmup_s=%.3f ")
                    TEXT("vram_samples=%d vram_peak_mib=%.1f vram_min_budget_mib=%.1f vram_peak_pct=%.2f"),
                    *Game.P95(), *Render.P95(), *GPU.P95(), Memory.PeakUsedPhysical / MiB, Memory.UsedVirtual / MiB,
                    Memory.PeakUsedVirtual / MiB, Memory.AvailablePhysical / MiB, LapSeconds, Laps, LapSeconds,
                    Turnarounds, Returns, Start - WarmupStart, Video.Samples, Video.PeakBytes / MiB,
                    Video.MinBudget / MiB, Video.PeakPercent);
            }
            UE_LOG(LogTemp, Display, TEXT("%s profile=%d resolution=%.0f shadows=%d frames=%d seconds=%.2f fps=%.2f ")
                TEXT("avg_ms=%.2f p95_ms=%.2f p99_ms=%.2f max_ms=%.2f over50=%d%s viewport=%dx%d ")
                TEXT("gt_ms=%s rt_ms=%s gpu_ms=%s draws=%s valid_gt=%d valid_rt=%d valid_gpu=%d valid_draws=%d ")
                TEXT("working_set_mib=%.1f streaming_mib=%.1f nonstreaming_mib=%.1f texture_pool_mib=%.1f%s"),
                *Prefix, int32(Profile), Quality.ResolutionQuality, Quality.ShadowQuality, Count, Seconds, Count / Seconds,
                Seconds * 1000. / Count, Times[FMath::CeilToInt(.95 * Count) - 1], Times[FMath::CeilToInt(.99 * Count) - 1],
                Times.Last(), Over50, *SlowFrames, Width, Height, *Game.Mean(), *Render.Mean(), *GPU.Mean(), *Draws.Mean(),
                Game.Count, Render.Count, GPU.Count, Draws.Count, Memory.UsedPhysical / MiB,
                Textures.StreamingMemorySize / MiB, Textures.NonStreamingMemorySize / MiB, Textures.TexturePoolSize / MiB,
                *Details);
            return true;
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
    const bool bLow = FParse::Param(FCommandLine::Get(), TEXT("SFVLowRoute"));
    constexpr ESFVGraphicsPreset Profiles[] = {
        ESFVGraphicsPreset::Economy, ESFVGraphicsPreset::Balanced, ESFVGraphicsPreset::High
    };
    if (bLow)
    {
        FString UserDir;
        if (!TestTrue(TEXT("LOW requires an isolated -UserDir"),
            FParse::Value(FCommandLine::Get(), TEXT("UserDir="), UserDir) && !UserDir.TrimStartAndEnd().IsEmpty()))
            return false;
        for (int32 Run = 1; Run <= int32(UE_ARRAY_COUNT(Profiles)); ++Run)
        {
            if (!TestFalse(TEXT("LOW frame CSV already exists. Use a fresh -UserDir"),
                IFileManager::Get().FileExists(*LowFramePath(Run)))) return false;
        }
    }
    FIntPoint Output(Width, Height);
    if (bLow && !TestTrue(TEXT("LOW requires a real window at the requested size and a 30 FPS cap"),
        !FParse::Param(FCommandLine::Get(), TEXT("RenderOffscreen"))
        && FParse::Value(FCommandLine::Get(), TEXT("ResX="), Output.X)
        && FParse::Value(FCommandLine::Get(), TEXT("ResY="), Output.Y)
        && (Output == FIntPoint(1920, 1080) || Output == FIntPoint(1280, 720))
        && MatchesLowWindow(*PC.Get(), Output))) return false;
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

    for (int32 Index = 0; Index < int32(UE_ARRAY_COUNT(Profiles)); ++Index)
    {
        const auto Profile = bLow ? ESFVGraphicsPreset::Economy : Profiles[Index];
        const auto Sample = MakeShared<FSamples>(bLow ? Index + 1 : 0);
        AddCommand(new FFunctionLatentCommand([this, Sample, Profile, PC, Player, Settings, Origin, Before, Output]()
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
                if (Sample->LowRun && !Sample->Video.Connect())
                {
                    AddError(TEXT("LOW requires DX11 and the active adapter's DXGI memory budget"));
                    return true;
                }
                if (!Settings->Preview(Requested, Sample->LowRun ? 270.f : 90.f) || !Matches(Requested))
                {
                    Settings->Revert();
                    AddError(TEXT("Lab profile was not applied"));
                    return true;
                }
                Sample->WarmupStart = FPlatformTime::Seconds();
                Sample->Frame = FCoreDelegates::OnEndFrame.AddSP(Sample, &FSamples::EndFrame);
            }

            const double Now = FPlatformTime::Seconds();
            const bool bValidLow = !Sample->LowRun || (MatchesLowWindow(*PC.Get(), Output)
                && Settings->IsPreviewing() && Matches(Requested) && Sample->bValidTiming);
            // OnEndFrame freezes the measured interval. Sample one last real position at
            // the crossing so a frame exactly on the final lap boundary can qualify.
            const bool bCheckEndpoint = Sample->LowRun && Sample->IsComplete() && !Sample->bCheckedEndpoint;
            if (bValidLow && (!Sample->IsComplete() || bCheckEndpoint)
                && Now - Sample->WarmupStart < (Sample->LowRun ? 240. : 60.))
            {
                if (bCheckEndpoint) Sample->bCheckedEndpoint = true;
                const double Age = Now - (Sample->Start > 0. ? Sample->Start : Sample->WarmupStart);
                const double Phase = UE_DOUBLE_TWO_PI * Age / Sample->LapSeconds;
                const double Back = .5 * (1. - FMath::Cos(Phase));
                Player->SetActorLocation(Origin.GetLocation() - FVector(360. * Back, 0, 0));
                PC->SetControlRotation(FRotator(-8. * Back, 35. * FMath::Sin(Phase), 0));
                const int32 Lap = FMath::FloorToInt(Age / Sample->LapSeconds);
                if (Sample->Start > 0. && Lap == Sample->Turnarounds
                    && Player->GetActorLocation().X <= Origin.GetLocation().X - 355.)
                    ++Sample->Turnarounds;
                // A return can straddle the lap boundary. Require the previous turnaround
                // and an actual visit within 5 cm, never infer a visit from elapsed time.
                if (Sample->LowRun && Sample->Start > 0. && Sample->Turnarounds == Sample->Returns + 1
                    && (Lap == Sample->Returns || Lap == Sample->Returns + 1)
                    && Player->GetActorLocation().Equals(Origin.GetLocation(), 5.))
                    ++Sample->Returns;
                return false;
            }
            FCoreDelegates::OnEndFrame.Remove(Sample->Frame);
            if (TestTrue(TEXT("Complete measured laps on the requested preset and output"),
                bValidLow && Sample->IsComplete() && Sample->Turnarounds == Sample->Laps
                && (!Sample->LowRun || Sample->Returns == Sample->Laps)
                && Settings->IsPreviewing() && Matches(Requested)))
            {
                TestTrue(TEXT("Valid frame, renderer and memory counters"), Sample->Report(Profile, *PC.Get()));
                if (Sample->LowRun)
                    TestTrue(TEXT("Saved LOW frame CSV"), Sample->SaveLowFrames());
            }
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

#include "SFVArrivalMode.h"
#include "ContentStreaming.h"
#include "DynamicRHI.h"
#include "GameFramework/PlayerController.h"
#include "RHIStats.h"
#include "RenderTimer.h"
#include "Misc/FileHelper.h"
#include "HAL/PlatformMemory.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
THIRD_PARTY_INCLUDES_START
#include <dxgi1_4.h>
THIRD_PARTY_INCLUDES_END
#include "Windows/HideWindowsPlatformTypes.h"
#endif

namespace
{
    constexpr double MiB=1048576.;
    // Local segment use for this process on the RHI adapter. Independent of the
    // per-driver total reported by nvidia-smi and the engine texture counters.
    void LocalVideo(double& Used,double& Limit)
    {
        Used=Limit=-1;
#if PLATFORM_WINDOWS
        static TRefCountPtr<IDXGIAdapter3> Adapter;
        if (!Adapter)
        {
            TRefCountPtr<IDXGIFactory1> Factory;
            if (FAILED(CreateDXGIFactory1(IID_PPV_ARGS(Factory.GetInitReference())))) return;
            for (uint32 Id=0;Id<32;Id++)
            {
                TRefCountPtr<IDXGIAdapter1> Current;
                if (FAILED(Factory->EnumAdapters1(Id,Current.GetInitReference()))) break;
                DXGI_ADAPTER_DESC1 D={};
                if (SUCCEEDED(Current->GetDesc1(&D)) && D.VendorId==GRHIVendorId && D.DeviceId==GRHIDeviceId)
                {
                    if (SUCCEEDED(Current->QueryInterface(IID_PPV_ARGS(Adapter.GetInitReference())))) break;
                }
            }
        }
        DXGI_QUERY_VIDEO_MEMORY_INFO V={};
        if (Adapter && SUCCEEDED(Adapter->QueryVideoMemoryInfo(0,DXGI_MEMORY_SEGMENT_GROUP_LOCAL,&V)))
        {
            Used=double(V.CurrentUsage)/MiB;
            Limit=double(V.Budget)/MiB;
        }
#endif
    }
}

void ASFVArrivalWalker::Benchmark()
{
    auto* PC=CastChecked<APlayerController>(GetController());
    const double Now=FPlatformTime::Seconds();
    if (!Count++)
    {
#if PLATFORM_WINDOWS && defined(PROCESS_POWER_THROTTLING_IGNORE_TIMER_RESOLUTION)
        if (FParse::Param(FCommandLine::Get(),TEXT("ArrivalPacing")))
        {
            // Offscreen diagnostic only. Honour UE's own timer request in this process.
            // Does not alter the system timer policy or any other process.
            PROCESS_POWER_THROTTLING_STATE State{};
            State.Version=PROCESS_POWER_THROTTLING_CURRENT_VERSION;
            State.ControlMask=PROCESS_POWER_THROTTLING_IGNORE_TIMER_RESOLUTION;
            const bool bApplied=::SetProcessInformation(::GetCurrentProcess(),ProcessPowerThrottling,&State,sizeof(State))!=0;
            UE_LOG(LogTemp,Display,TEXT("ARRIVAL process timer request honored=%d"),bApplied);
        }
#endif
        Start=Last=Now;
        Samples.Reserve(10000000);
        UE_LOG(LogTemp,Display,TEXT("ARRIVAL benchmark adapter %s"),*GRHIAdapterName);
        for (const TCHAR* Key:{TEXT("sg.ViewDistanceQuality"),TEXT("sg.AntiAliasingQuality"),TEXT("sg.ShadowQuality"),
            TEXT("sg.TextureQuality"),TEXT("sg.ReflectionQuality"),TEXT("sg.EffectsQuality"),TEXT("sg.PostProcessQuality"),
            TEXT("r.SSR.Quality"),TEXT("r.ScreenPercentage"),TEXT("r.Streaming.PoolSize"),TEXT("t.MaxFPS"),TEXT("r.ForceLOD")})
            PC->ConsoleCommand(Key);
    }
    // One closed, reproducible walk at player height. The last third runs on reserve.
    const double Period=bLong?20.:10.;
    const double Total=Now-Start;
    const double T=FMath::Fmod(Total,Period)/Period;
    struct FP { double X,Y,Yaw,Pitch; };
    static constexpr FP Keys[]={
        {0,0,0,-3},{92,16,19,-9},{197,0,0,-5},{327,0,11,-6},
        {490,-20,-24,-3},{630,-22,-12,-4},{800,0,0,1},{927,0,-43,-2},
        {963,-40,-98,-6},{902,-32,-145,-6},{812,0,-180,-4},{720,20,-164,-3},
        {522,0,-193,-3},{340,18,-183,4},{205,0,-181,-6},{55,0,-224,-3},{0,0,-360,-3}
    };
    const double F=T*(UE_ARRAY_COUNT(Keys)-1);
    const int32 Segment=FMath::Min(int32(UE_ARRAY_COUNT(Keys))-2,(int32)F);
    const double Alpha=F-Segment;
    const FP& A=Keys[Segment];
    const FP& B=Keys[Segment+1];
    const FVector EyeP(FMath::Lerp(A.X,B.X,Alpha),FMath::Lerp(A.Y,B.Y,Alpha),160.);
    const FRotator View(FMath::Lerp(A.Pitch,B.Pitch,Alpha),FMath::Lerp(A.Yaw,B.Yaw,Alpha),0);
    SetActorLocation(EyeP-FVector(0,0,69.85),false);
    PC->SetControlRotation(View);
    if (bReserve!=(Segment>=10)) SetSupply(Segment>=10);
    if (Total<Period && Count%4==0)
    {
        ++Checks;
        FCollisionQueryParams Q(SCENE_QUERY_STAT(ArrivalBench),false,this);
        if (GetWorld()->OverlapBlockingTestByChannel(GetActorLocation(),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(34,88),Q))
            ++Errors;
    }
    if (Now-PreviousSample>.2)
    {
        PreviousSample=Now;
        LocalVideo(VRAM,Budget);
        const auto Memory=FPlatformMemory::GetStats();
        RSS=Memory.UsedPhysical/MiB;
        PeakRSS=Memory.PeakUsedPhysical/MiB;
        FTextureMemoryStats TS;
        RHIGetTextureMemoryStats(TS);
        Tex=TS.StreamingMemorySize/MiB;
        Nonstream=TS.NonStreamingMemorySize/MiB;
        Pool=TS.TexturePoolSize/MiB;
        const auto& Stream=IStreamingManager::Get().GetTextureStreamingManager();
        Required=Stream.GetRequiredPoolSize()/MiB;
        OverBudget=Stream.GetMemoryOverBudget()/MiB;
    }
    if (Total>=Period)
    {
        int32 W,H;
        PC->GetViewportSize(W,H);
        Samples+=FString::Printf(TEXT("%d,%.5f,%.5f,%.5f,%.5f,%.5f,%u,%u,%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d\n"),
            Count,Total-Period,1000.*(Now-Last),FPlatformTime::ToMilliseconds(GGameThreadTime),
            FPlatformTime::ToMilliseconds(GRenderThreadTime),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),
            uint32(GNumDrawCallsRHI[0]),uint32(GNumPrimitivesDrawnRHI[0]),W,H,
            Tex,Nonstream,Pool,VRAM,Budget,RSS,PeakRSS,Required,OverBudget,int32(bReserve));
    }
    Last=Now;
    if (Total>=Period*(bLong?10.:4.))
    {
        const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir())/TEXT("Arrival.csv");
        if (!FFileHelper::SaveStringToFile(Samples,*Dest,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)) ++Errors;
        UE_LOG(LogTemp,Display,TEXT("ARRIVAL bench %s checks=%d failed=%d process VRAM=%.3f MiB budget=%.3f MiB"),Errors?TEXT("FAIL"):TEXT("PASS"),Checks,Errors,VRAM,Budget);
        bDone=true;
        FPlatformMisc::RequestExit(false);
    }
}

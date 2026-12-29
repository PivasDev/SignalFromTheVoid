#pragma once

#if WITH_DEV_AUTOMATION_TESTS && UE_BUILD_DEVELOPMENT

#include "CoreMinimal.h"

#if PLATFORM_WINDOWS
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "Templates/RefCounting.h"

THIRD_PARTY_INCLUDES_START
#include "Windows/AllowWindowsPlatformTypes.h"
#include <dxgi1_4.h>
#include "Windows/HideWindowsPlatformTypes.h"
THIRD_PARTY_INCLUDES_END
#endif

namespace SFVLabRoute
{
    // Sample the game's local video memory and its own WDDM budget. nvidia-smi reports
    // the whole board, including other applications, so that is a separate measurement.
    struct FVideoMemory
    {
#if PLATFORM_WINDOWS
        TRefCountPtr<IDXGIAdapter3> Adapter;
#endif
        double NextSample = 0.;
        double PeakPercent = 0.;
        uint64 PeakBytes = 0;
        uint64 MinBudget = MAX_uint64;
        int32 Samples = 0;
        int32 Failures = 0;

        bool Connect()
        {
#if PLATFORM_WINDOWS
            if (RHIGetInterfaceType() != ERHIInterfaceType::D3D11) return false;
            // Acquire once before warm-up. Never flush the renderer during measurement.
            ENQUEUE_RENDER_COMMAND(SFVLowAdapter)([this](FRHICommandListImmediate& List)
            {
                auto* Native = static_cast<IUnknown*>(List.GetNativeDevice());
                TRefCountPtr<IDXGIDevice> Device;
                TRefCountPtr<IDXGIAdapter> Base;
                if (Native && Native->QueryInterface(IID_PPV_ARGS(Device.GetInitReference())) >= 0
                    && Device->GetAdapter(Base.GetInitReference()) >= 0)
                    Base->QueryInterface(IID_PPV_ARGS(Adapter.GetInitReference()));
            });
            FlushRenderingCommands();
            return Adapter.IsValid();
#else
            return false;
#endif
        }

        void Record(double Now)
        {
#if PLATFORM_WINDOWS
            if (Now < NextSample) return;
            NextSample = Now + 1.;
            DXGI_QUERY_VIDEO_MEMORY_INFO Info{};
            if (!Adapter.IsValid()
                || Adapter->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &Info) < 0
                || !Info.Budget || !Info.CurrentUsage)
            {
                ++Failures;
                return;
            }
            ++Samples;
            PeakBytes = FMath::Max(PeakBytes, uint64(Info.CurrentUsage));
            MinBudget = FMath::Min(MinBudget, uint64(Info.Budget));
            PeakPercent = FMath::Max(PeakPercent, 100. * Info.CurrentUsage / Info.Budget);
#endif
        }
    };
}

#endif

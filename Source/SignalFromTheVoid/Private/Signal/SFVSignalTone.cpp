#include "SFVSignalTone.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Math/RandomStream.h"
#include "Sound/SoundWaveProcedural.h"

namespace SFVSignalTone
{
    constexpr int32 SampleRate = 24000;

    void Synthesize(TArray<int16>& Samples, int32 DurationMs)
    {
        Samples.SetNumUninitialized(SampleRate * DurationMs / 1000);
        FRandomStream Noise(17);
        float Hiss = 0.f;
        for (int32 Index = 0; Index < Samples.Num(); ++Index)
        {
            const float Time = float(Index) / SampleRate;
            const float Remaining = float(Samples.Num() - 1 - Index) / SampleRate;
            const float Envelope = FMath::SmoothStep(0.f, 0.010f, Time)
                * FMath::SmoothStep(0.f, 0.024f, Remaining);
            const float Phase = UE_TWO_PI * 392.f * Time + 0.08f * FMath::Sin(UE_TWO_PI * 13.f * Time);
            Hiss = 0.8f * Hiss + 0.2f * (2.f * Noise.FRand() - 1.f);
            const float Tone = FMath::Sin(Phase) + 0.14f * FMath::Sin(2.01f * Phase) + 0.16f * Hiss;
            Samples[Index] = static_cast<int16>(4200.f * Envelope * Tone);
        }
    }
}

void USFVSignalTone::Play(UWorld* World, bool bLongPulse)
{
    if (!IsValid(World) || !World->AllowAudioPlayback() || !GEngine || !GEngine->UseSound()
        || World->IsNetMode(NM_DedicatedServer) || !World->GetAudioDeviceRaw())
    {
        return;
    }

    TArray<int16>& Samples = bLongPulse ? LongPulse : ShortPulse;
    if (Samples.IsEmpty())
    {
        SFVSignalTone::Synthesize(Samples, bLongPulse ? 280 : 90);
    }

    // Audio rendering consumes the queue. Each pulse needs its own read position.
    auto* Wave = NewObject<USoundWaveProcedural>();
    Wave->SetSampleRate(SFVSignalTone::SampleRate);
    Wave->NumChannels = 1;
    Wave->SetNumFrames(Samples.Num());
    Wave->Duration = float(Samples.Num()) / SFVSignalTone::SampleRate;
    Wave->QueueAudio(reinterpret_cast<const uint8*>(Samples.GetData()), Samples.Num() * Samples.GetTypeSize());
    if (UAudioComponent* Audio = UGameplayStatics::SpawnSound2D(World, Wave))
    {
        // An empty procedural queue produces silence indefinitely. Stop after the mixer tail.
        Audio->StopDelayed(Wave->Duration + 0.06f);
    }
}

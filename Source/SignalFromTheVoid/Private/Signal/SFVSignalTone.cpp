#include "SFVSignalTone.h"

#include "Audio/SFVAudioSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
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
    USoundWaveProcedural* MakeWave(const TArray<int16>& Samples)
    {
        auto* Wave = NewObject<USoundWaveProcedural>();
        Wave->SetSampleRate(SampleRate);
        Wave->NumChannels = 1;
        Wave->SetNumFrames(Samples.Num());
        Wave->Duration = float(Samples.Num()) / SampleRate;
        Wave->QueueAudio(reinterpret_cast<const uint8*>(Samples.GetData()), Samples.Num() * Samples.GetTypeSize());
        return Wave;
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
    FSFVSoundEvent Event;
    Event.bPersonal = true;
    Event.Clip = SFVSignalTone::MakeWave(Samples);
    World->GetSubsystem<USFVAudioSubsystem>()->Emit(Event, FVector::ZeroVector, nullptr);
}

void USFVSignalTone::Latch(UWorld* World, FVector Location, AActor* Source)
{
    if (!IsValid(World)) return;
    if (LatchSamples.IsEmpty())
    {
        // Two impacts, with a damped metal resonance. No imported samples.
        FRandomStream Noise(117);
        LatchSamples.SetNumUninitialized(SFVSignalTone::SampleRate / 5);
        for (int32 I = 0; I < LatchSamples.Num(); ++I)
        {
            const float T = float(I) / SFVSignalTone::SampleRate;
            const float Age = T >= .062f ? T - .062f : T;
            const float Impact = FMath::Exp(-Age * 165.f) * (Noise.FRand() - .5f);
            const float Ring = FMath::Exp(-Age * 47.f) * FMath::Sin(UE_TWO_PI * 970.f * Age);
            LatchSamples[I] = int16((T >= .062f ? 4800.f : 8600.f) * (Impact + .45f * Ring));
        }
    }
    FSFVSoundEvent Event;
    Event.Clip = SFVSignalTone::MakeWave(LatchSamples);
    Event.Key = TEXT("Relay.Latch");
    Event.Caption = NSLOCTEXT("SFV", "Latch", "Щелчок реле");
    Event.CaptionRange = 700.f;
    Event.NoiseLevel = .6f;
    Event.Cooldown = .25f;
    World->GetSubsystem<USFVAudioSubsystem>()->Emit(Event, Location, Source);
}

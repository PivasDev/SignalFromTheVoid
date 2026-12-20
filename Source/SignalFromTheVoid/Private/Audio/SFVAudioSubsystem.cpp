#include "SFVAudioSubsystem.h"

#include "AI/SFVEnemyComponent.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWaveProcedural.h"

bool USFVAudioSubsystem::Emit(const FSFVSoundEvent& Event, FVector Location, AActor* Source)
{
    if (Location.ContainsNaN() || (!Event.Clip && Event.Caption.IsEmpty() &&
        (Event.bPersonal || Event.NoiseLevel <= 0.f))) return false;
    auto* World = GetWorld();
    const double Now = World->GetTimeSeconds();
    if (!Event.Key.IsNone() && Event.Cooldown > 0.f)
    {
        if (const double* Time = NextAllowed.Find(Event.Key); Time && *Time > Now) return false;
        NextAllowed.Add(Event.Key, Now + Event.Cooldown);
    }

    // Audio hardware and user gain never decide whether a guard heard an event.
    if (!Event.bPersonal && Event.NoiseLevel > 0.f)
        World->GetSubsystem<USFVNoiseSubsystem>()->ReportNoise(Location, Event.NoiseLevel, Source);

    if (!Event.Caption.IsEmpty() && Event.CaptionSeconds > 0.f)
    {
        if (const auto* PC = World->GetFirstPlayerController())
        {
            FVector Ear;
            FRotator Rotation;
            PC->GetPlayerViewPoint(Ear, Rotation);
            if (Event.bPersonal || FVector::Distance(Ear, Location) <= Event.CaptionRange)
            {
                Caption = Event.Caption;
                CaptionUntil = Now + Event.CaptionSeconds;
            }
        }
    }

    if (!Event.Clip || Event.Gain <= 0.f || !World->AllowAudioPlayback() || !GEngine
        || !GEngine->UseSound() || !World->GetAudioDeviceRaw()) return true;

    UAudioComponent* Audio = nullptr;
    if (Event.bPersonal)
    {
        Audio = UGameplayStatics::SpawnSound2D(World, Event.Clip, Event.Gain);
    }
    else
    {
        if (!DefaultFalloff) DefaultFalloff = NewObject<USoundAttenuation>(this);
        USoundAttenuation* Profile = Event.Attenuation ? Event.Attenuation.Get() : DefaultFalloff.Get();
        Audio = UGameplayStatics::SpawnSoundAtLocation(World, Event.Clip, Location, FRotator::ZeroRotator,
            Event.Gain, 1.f, 0.f, Profile);
    }
    if (Audio && Event.Clip->IsA<USoundWaveProcedural>() && Event.Clip->Duration > 0.f)
        Audio->StopDelayed(Event.Clip->Duration + .06f);
    return true;
}

FText USFVAudioSubsystem::CurrentCaption() const
{
    return GetWorld()->GetTimeSeconds() < CaptionUntil ? Caption : FText::GetEmpty();
}

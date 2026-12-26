#include "SFVGraphicsSubsystem.h"

#include "Engine/World.h"

FSFVGraphicsProfile USFVGraphicsSubsystem::Preset(ESFVGraphicsPreset Name)
{
    FSFVGraphicsProfile P;
    if (Name == ESFVGraphicsPreset::Economy)
    {
        P.ResolutionPercent = 85.f;
        P.Reflections = 0;
        P.Shadows = 0;
        P.PostProcess = 1;
    }
    else if (Name == ESFVGraphicsPreset::High)
    {
        P.Shadows = 2;
        P.Textures = P.Reflections = P.Effects = P.ViewDistance = P.PostProcess = P.AntiAliasing = 3;
    }
    else
    {
        P.ResolutionPercent = 90.f;
        P.Textures = 2;
    }
    return P;
}

bool USFVGraphicsSubsystem::Preview(FSFVGraphicsProfile Profile, float Seconds)
{
    // Scalability groups are process-wide. Do not modify the user's editor or other PIE worlds.
    if (!GetWorld() || GetWorld()->WorldType != EWorldType::Game || !FMath::IsFinite(Seconds)
        || Seconds <= 0.f || !FMath::IsFinite(Profile.ResolutionPercent)) return false;
    if (!Original) Original = Scalability::GetQualityLevels();
    auto Desired = Original.GetValue();
    Desired.ResolutionQuality = FMath::Clamp(Profile.ResolutionPercent, 50.f, 100.f);
    Desired.ShadowQuality = FMath::Clamp(Profile.Shadows, 0, 3);
    Desired.TextureQuality = FMath::Clamp(Profile.Textures, 0, 3);
    Desired.ReflectionQuality = FMath::Clamp(Profile.Reflections, 0, 3);
    Desired.EffectsQuality = FMath::Clamp(Profile.Effects, 0, 3);
    Desired.PostProcessQuality = FMath::Clamp(Profile.PostProcess, 0, 3);
    Desired.AntiAliasingQuality = FMath::Clamp(Profile.AntiAliasing, 0, 3);
    Desired.ViewDistanceQuality = FMath::Clamp(Profile.ViewDistance, 0, 3);
    Scalability::SetQualityLevels(Desired);
    if (Timeout.IsValid()) FTSTicker::RemoveTicker(Timeout);
    Timeout = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &ThisClass::Expire),
        FMath::Clamp(Seconds, .25f, 600.f));
    return true;
}

void USFVGraphicsSubsystem::Confirm()
{
    if (Timeout.IsValid()) FTSTicker::RemoveTicker(Timeout);
    Timeout.Reset();
    Original.Reset();
}

void USFVGraphicsSubsystem::Revert()
{
    if (Original) Scalability::SetQualityLevels(Original.GetValue());
    Confirm();
}

bool USFVGraphicsSubsystem::Expire(float Delta)
{
    Timeout.Reset();
    Revert();
    return false;
}

void USFVGraphicsSubsystem::Deinitialize()
{
    Revert();
    Super::Deinitialize();
}

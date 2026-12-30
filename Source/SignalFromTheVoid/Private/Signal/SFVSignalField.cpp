#include "SFVSignalField.h"

#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

void USFVSignalEmitter::BeginPlay()
{
    Super::BeginPlay();
    GetWorld()->GetSubsystem<USFVSignalField>()->Emitters.AddUnique(this);
}

void USFVSignalEmitter::EndPlay(const EEndPlayReason::Type Reason)
{
    if (auto* Field = GetWorld()->GetSubsystem<USFVSignalField>())
        Field->Emitters.Remove(this);
    Super::EndPlay(Reason);
}

FSFVSignalReading USFVSignalField::Scan(FVector Listener, float ListenerYaw, int32 Frequency) const
{
    FSFVSignalReading Best;
    if (Frequency <= 0) return Best;
    for (const auto& Entry : Emitters)
    {
        const auto* Emitter = Entry.Get();
        if (!Emitter || !Emitter->IsRegistered() || !Emitter->bTransmitting || Emitter->SourceId.IsNone()
            || Emitter->Frequency != Frequency || Emitter->Power <= 0.f || Emitter->Range <= 0.f) continue;
        const FVector Delta = Emitter->GetComponentLocation() - Listener;
        const float Gain = Emitter->Power * (1.f - float(Delta.Size() / Emitter->Range));
        // Stable tie break across streaming loads. Level authors provide unique IDs.
        if (Gain <= 0.f || Gain < Best.Strength ||
            (Gain == Best.Strength && !Emitter->SourceId.LexicalLess(Best.SourceId))) continue;
        Best.SourceId = Emitter->SourceId;
        Best.Payload = Emitter->Payload;
        Best.Frequency = Frequency;
        Best.Strength = Gain;
        Best.Bearing = FRotator::NormalizeAxis(Delta.Rotation().Yaw - ListenerYaw);
    }
    return Best;
}

FSFVSignalReading USFVSignalField::ScanLocal(FVector Listener, float ListenerYaw, int32 Frequency,
    const AActor* ListenerActor) const
{
    FSFVSignalReading Best;
    const UWorld* World = GetWorld();
    if (!World || Frequency < 1 || Frequency > 99 || Listener.ContainsNaN() || !FMath::IsFinite(ListenerYaw)
        || (ListenerActor && (!IsValid(ListenerActor) || ListenerActor->GetWorld() != World))) return Best;

    constexpr int32 MaxRays = 8;
    constexpr float BlockedGain = .25f;
    struct FCandidate
    {
        FVector Location;
        FName Id;
        FName Payload;
        float Gain;
    };
    const auto Stronger = [](float Gain, FName Id, float OtherGain, FName OtherId)
    {
        return Gain > OtherGain || (Gain == OtherGain && Id.LexicalLess(OtherId));
    };

    // Keep a bounded shortlist in free-space order. No world query or sort of the registry.
    TArray<FCandidate, TInlineAllocator<MaxRays>> Candidates;
    for (const auto& Entry : Emitters)
    {
        const auto* Emitter = Entry.Get();
        if (!Emitter || !Emitter->IsRegistered() || !Emitter->bTransmitting || Emitter->SourceId.IsNone()
            || Emitter->Frequency != Frequency || !FMath::IsFinite(Emitter->Power) || Emitter->Power <= 0.f
            || !FMath::IsFinite(Emitter->Range) || Emitter->Range <= 0.f) continue;
        const FVector Location = Emitter->GetComponentLocation();
        if (Location.ContainsNaN()) continue;
        const double Distance = FVector::Dist(Location, Listener);
        if (Distance >= Emitter->Range) continue;
        const float Gain = float(Emitter->Power * (1. - Distance / Emitter->Range));
        if (Gain <= 0.f) continue;
        int32 Index = 0;
        while (Index < Candidates.Num()
            && !Stronger(Gain, Emitter->SourceId, Candidates[Index].Gain, Candidates[Index].Id)) ++Index;
        if (Index == MaxRays) continue;
        if (Candidates.Num() == MaxRays) Candidates.RemoveAt(MaxRays - 1, EAllowShrinking::No);
        Candidates.Insert(FCandidate{Location, Emitter->SourceId, Emitter->Payload, Gain}, Index);
    }

    const FCollisionQueryParams Params(SCENE_QUERY_STAT(SFVScanLocal), false, ListenerActor);
    for (const auto& Candidate : Candidates)
    {
        // Occlusion can only reduce gain, so weaker candidates cannot catch up.
        if (!Stronger(Candidate.Gain, Candidate.Id, Best.Strength, Best.SourceId)) break;
        const FVector Delta = Candidate.Location - Listener;
        const bool bBlocked = !Delta.IsNearlyZero()
            && World->LineTraceTestByChannel(Listener, Candidate.Location, ECC_Visibility, Params);
        const float Gain = bBlocked ? Candidate.Gain * BlockedGain : Candidate.Gain;
        if (Gain <= 0.f || !Stronger(Gain, Candidate.Id, Best.Strength, Best.SourceId)) continue;
        Best.SourceId = Candidate.Id;
        Best.Payload = Candidate.Payload;
        Best.Frequency = Frequency;
        Best.Strength = Gain;
        Best.Bearing = Delta.SizeSquared2D() <= UE_SMALL_NUMBER ? 0.f
            : float(FRotator::NormalizeAxis(Delta.Rotation().Yaw - ListenerYaw));
    }
    return Best;
}

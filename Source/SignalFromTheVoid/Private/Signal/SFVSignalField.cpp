#include "SFVSignalField.h"

#include "Engine/World.h"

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

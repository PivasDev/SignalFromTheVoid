#pragma once

#include "CoreMinimal.h"
#include "Save/SFVCheckpoint.h"
#include "SFVRelaySession.h"
#include "SFVSignalField.h"
#include "SFVReceiverComponent.generated.h"

class ASFVRelayPanel;
class USFVSignalTone;
class USFVUsePoint;
class USFVAnomalyComponent;

UCLASS()
class USFVReceiverComponent : public USFVCheckpointPart
{
    GENERATED_BODY()

public:
    USFVReceiverComponent();
    static bool SupportsWorld(const UWorld* World);
    void Toggle();
    void TuneUp();
    void TuneDown();
    void Record();

    const FSFVRelaySession& GetSession() const { return Session; }
    ESFVPost GetFocus() const;
    ESFVPost DisplayFocus() const { return LastFocus; }
    float GetBearing() const { return Reading.Bearing; }
    int32 GetPulse() const { return Pulse; }
    bool IsReady() const;
    virtual bool Capture(FSFVStateRecord& Out) const override;
    virtual bool CanApply(const FSFVStateRecord& Record) const override;
    virtual void ApplyRecord(const FSFVStateRecord& Record) override;

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* TickFunction) override;

private:
    void RefreshSignal();
    void PublishPhase();
    FSFVSignalReading Reading;
    UFUNCTION()
    void Interact(USFVUsePoint* Point, APlayerController* User);
    ESFVPost PostFor(const USFVUsePoint* Point) const;
    UPROPERTY(Transient)
    TObjectPtr<USFVUsePoint> IntakePoint;
    UPROPERTY(Transient)
    TObjectPtr<USFVUsePoint> ArchivePoint;
    UPROPERTY(Transient)
    TObjectPtr<USFVAnomalyComponent> ShiftGate;
    UFUNCTION()
    void ShiftPanel();
    void UpdateSound(float Delta);

    UPROPERTY(Transient)
    TObjectPtr<ASFVRelayPanel> Panel;

    UPROPERTY(Transient)
    TObjectPtr<USFVSignalTone> Tone;

    FSFVRelaySession Session;
    ESFVPost LastFocus = ESFVPost::None;
    ESFVRhythm Playing = ESFVRhythm::Silence;
    float NextPulse = 0.f;
    int32 Pulse = INDEX_NONE;
};

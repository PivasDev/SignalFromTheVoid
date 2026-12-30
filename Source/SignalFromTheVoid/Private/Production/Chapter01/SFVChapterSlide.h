#pragma once

#include "CoreMinimal.h"
#include "Production/Interaction/SFVControl.h"
#include "SFVChapterSlide.generated.h"

class UBoxComponent;

UCLASS()
class USFVChapterSlideState : public USFVControlState
{
    GENERATED_BODY()

public:
    virtual bool Capture(FSFVStateRecord& Out) const override;
    virtual bool CanRestoreAt(const FSFVStateRecord& Record, const FVector& Location, const APawn* Player) const override;
};

// G05 fixture only. Leaves retract into inaccessible jambs and never close on the player.
UCLASS()
class ASFVChapterSlide : public ASFVControl
{
    GENERATED_BODY()

public:
    ASFVChapterSlide(const FObjectInitializer& ObjectInitializer);
    void Setup(bool bLift);
    virtual void Tick(float DeltaSeconds) override;
    virtual bool IsActionAvailable(const USFVUsePoint* Target) const override;
    virtual FText ActionHint(const USFVUsePoint* Target) const override;
    virtual bool PerformAction(USFVUsePoint* Target, APlayerController* User) override;
    bool IsOpen() const { return Travel == 1.f; }
    bool IsStopped() const { return bStopped; }

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Transient, Category="SFV|Control")
    TObjectPtr<USFVUsePoint> Stop;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Transient, Category="SFV|Control")
    TObjectPtr<UBoxComponent> SafetyBar;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UBoxComponent> Right;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UBoxComponent> Left;

private:
    UFUNCTION()
    void OnSlideChanged(bool bActive, bool bRestoring);

    void SetTravel(float Value);
    bool IsTravelBlocked(float Next) const;
    float Travel = 0.f;
    bool bPair = false;
    bool bStopped = false;
};

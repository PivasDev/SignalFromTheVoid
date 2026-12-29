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
    bool IsOpen() const { return Travel == 1.f; }

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UBoxComponent> Right;

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<UBoxComponent> Left;

private:
    UFUNCTION()
    void OnSlideChanged(bool bActive, bool bRestoring);

    void SetTravel(float Value);
    float Travel = 0.f;
    bool bPair = false;
};

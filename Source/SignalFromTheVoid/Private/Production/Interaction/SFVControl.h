#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/SFVUsePoint.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Save/SFVCheckpoint.h"
#include "SFVControl.generated.h"

class UStaticMeshComponent;

UCLASS()
class USFVControlState : public USFVCheckpointPart
{
    GENERATED_BODY()

public:
    USFVControlState();
    virtual bool CanApply(const FSFVStateRecord& Record) const override;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FSFVControlChanged, bool, bActive, bool, bRestoring);

// One surface, one persistent value. The moving mesh never carries the focus anchor.
UCLASS()
class ASFVControl : public AActor
{
    GENERATED_BODY()

public:
    ASFVControl();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Control")
    TObjectPtr<USFVUsePoint> Point;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Control")
    TObjectPtr<USFVControlState> State;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Control")
    TObjectPtr<UStaticMeshComponent> Body;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SFV|Control", meta=(ClampMin="0", ClampMax="30"))
    float HoldSeconds = 0.f;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SFV|Control")
    bool bOneShot = false;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SFV|Control")
    FText ReversePrompt;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SFV|Control")
    FText LockedPrompt;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SFV|Control")
    FSFVNarrativeEvent Event;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SFV|Control")
    FVector ActiveOffset = FVector::ZeroVector;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="SFV|Control")
    FRotator ActiveRotation = FRotator::ZeroRotator;

    UPROPERTY(BlueprintAssignable, Category="SFV|Control")
    FSFVControlChanged OnChanged;

    UFUNCTION(BlueprintPure, Category="SFV|Control")
    bool IsActive() const;

    UFUNCTION(BlueprintPure, Category="SFV|Control")
    bool IsAvailable() const;

    FText Hint() const;

protected:
    virtual void BeginPlay() override;

private:
    friend class ASFVOperator;
    bool Commit(APlayerController* User);
    UFUNCTION()
    void RestoreVisuals();
    void Refresh(bool bRestoring);

    FTransform Rest;
};

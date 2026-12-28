#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/SFVUsePoint.h"
#include "Production/Interaction/SFVAction.h"
#include "Save/SFVCheckpoint.h"
#include "SFVDoor.generated.h"

class UBoxComponent;
class ASFVPowerPanel;

UCLASS()
class USFVDoorState : public USFVCheckpointPart
{
    GENERATED_BODY()

public:
    USFVDoorState();
    virtual bool Capture(FSFVStateRecord& Out) const override;
    virtual bool CanApply(const FSFVStateRecord& Record) const override;
    virtual bool CanRestoreAt(const FSFVStateRecord& Record, const FVector& Location, const APawn* Player) const override;
    virtual const UPrimitiveComponent* RestoredCollider() const override;
    virtual void ApplyRecord(const FSFVStateRecord& Record) override;
};

UENUM(BlueprintType)
enum class ESFVDoorPhase : uint8
{
    Closed, Opening, Open, Closing, BlockedOpening, BlockedClosing
};

// Floor hinge at the origin, closed leaf along +Y. The +X side has an electric strike.
UCLASS()
class ASFVDoor : public AActor, public ISFVAction
{
    GENERATED_BODY()

public:
    ASFVDoor();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Door")
    TObjectPtr<UBoxComponent> Leaf;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Door")
    TObjectPtr<USFVUsePoint> Front;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Door")
    TObjectPtr<USFVUsePoint> Rear;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Door")
    TObjectPtr<USFVDoorState> State;

    // For an independently controlled strike. Calling this disconnects a previously bound feeder.
    UFUNCTION(BlueprintCallable, Category="SFV|Door")
    void SetPowered(bool bHasPower);

    UFUNCTION(BlueprintCallable, Category="SFV|Door")
    bool ConnectLightCircuit(ASFVPowerPanel* Panel);

    UFUNCTION(BlueprintPure, Category="SFV|Door")
    bool IsPowered() const;

    UFUNCTION(BlueprintPure, Category="SFV|Door")
    ESFVDoorPhase GetPhase() const { return Phase; }

    UFUNCTION(BlueprintPure, Category="SFV|Door")
    bool IsOpen() const { return Phase == ESFVDoorPhase::Open; }

    UFUNCTION(BlueprintPure, Category="SFV|Door")
    bool IsMoving() const;

    UFUNCTION(BlueprintPure, Category="SFV|Door")
    bool IsObstructed() const;

    UFUNCTION(BlueprintPure, Category="SFV|Door")
    float GetOpenAngle() const { return Angle; }

    virtual bool IsActionAvailable(const USFVUsePoint* Point) const override;
    virtual FText ActionHint(const USFVUsePoint* Point) const override;
    virtual bool PerformAction(USFVUsePoint* Point, APlayerController* User) override;
    virtual void Tick(float DeltaSeconds) override;

protected:
    virtual void BeginPlay() override;

private:
    friend class USFVDoorState;
    ESFVDoorPhase Phase = ESFVDoorPhase::Closed;
    TWeakObjectPtr<ASFVPowerPanel> LightCircuit;
    bool bStandalonePower = false;
    float Angle = 0.f;

    void MoveLeaf(float NewAngle);
    void SetRest(bool bOpen);
    bool IsBlocked(float AtAngle, float Padding, const APawn* IgnoredPlayer = nullptr,
        const FVector* FutureLocation = nullptr) const;
};

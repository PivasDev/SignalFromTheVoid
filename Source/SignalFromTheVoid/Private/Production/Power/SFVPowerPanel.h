#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/SFVUsePoint.h"
#include "Production/Interaction/SFVAction.h"
#include "Save/SFVCheckpoint.h"
#include "SFVPowerPanel.generated.h"

UCLASS()
class USFVPowerPanelState : public USFVCheckpointPart
{
    GENERATED_BODY()

public:
    USFVPowerPanelState();
    virtual bool Capture(FSFVStateRecord& Out) const override;
    virtual bool CanApply(const FSFVStateRecord& Record) const override;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FSFVPowerChanged, bool, bRestoring);

// One protected feeder. Switch positions persist even after the fuse trips.
UCLASS()
class ASFVPowerPanel : public AActor, public ISFVAction
{
    GENERATED_BODY()

public:
    ASFVPowerPanel();

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Power")
    TObjectPtr<USFVUsePoint> Main;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Power")
    TObjectPtr<USFVUsePoint> Comms;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Power")
    TObjectPtr<USFVUsePoint> Light;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Power")
    TObjectPtr<USFVUsePoint> ResetPoint;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|Power")
    TObjectPtr<USFVPowerPanelState> State;

    UPROPERTY(BlueprintAssignable, Category="SFV|Power")
    FSFVPowerChanged OnPowerChanged;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    bool IsMainOn() const;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    bool IsCommsOn() const;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    bool IsLightOn() const;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    bool IsTripped() const;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    bool HasCommsPower() const;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    bool HasLightPower() const;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    int32 GetDemand() const;

    UFUNCTION(BlueprintPure, Category="SFV|Power")
    int32 GetCapacity() const;

    virtual bool IsActionAvailable(const USFVUsePoint* Point) const override;
    virtual FText ActionHint(const USFVUsePoint* Point) const override;
    virtual float ActionHoldSeconds(const USFVUsePoint* Point) const override;
    virtual bool PerformAction(USFVUsePoint* Point, APlayerController* User) override;

protected:
    virtual void BeginPlay() override;

private:
    bool IsControlReady(const USFVUsePoint* Point) const;

    UFUNCTION()
    void NotifyRestored();
};

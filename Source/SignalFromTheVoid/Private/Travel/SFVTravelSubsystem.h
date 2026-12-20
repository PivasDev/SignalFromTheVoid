#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineBaseTypes.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SFVTravelSubsystem.generated.h"

class USFVSaveGame;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FSFVTravelResult, FName, Destination, bool, bSucceeded);

// Offline chapter travel. A request is accepted synchronously, completion is reported after BeginPlay.
UCLASS()
class USFVTravelSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;

    UFUNCTION(BlueprintCallable, Category="SFV|Travel")
    bool TravelTo(TSoftObjectPtr<UWorld> Map, FName Entrance);

    UFUNCTION(BlueprintCallable, Category="SFV|Travel")
    bool ResumeCheckpoint(FName Slot);

    UFUNCTION(BlueprintPure, Category="SFV|Travel")
    bool IsTravelling() const { return !Destination.IsNone(); }

    UPROPERTY(BlueprintAssignable, Category="SFV|Travel")
    FSFVTravelResult OnTravelFinished;

    FName GetEntrance() const { return PendingEntrance; }
    bool LastTripSucceeded() const { return bLastSuccess; }

private:
    bool Request(const FSoftObjectPath& Path, FName Entrance, USFVSaveGame* Snapshot);
    void WorldReady(UWorld* Loaded);
    void TravelFailed(UWorld* FailedWorld, ETravelFailure::Type FailureType, const FString& Details);
    void Finish(bool bSucceeded);

    UPROPERTY(Transient)
    TObjectPtr<USFVSaveGame> PendingSave;
    FName PendingEntrance;
    FName Destination;
    bool bLastSuccess = false;
};

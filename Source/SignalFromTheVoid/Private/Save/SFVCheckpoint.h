#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SFVCheckpoint.generated.h"

USTRUCT(BlueprintType)
struct FSFVStateRecord
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category="Checkpoint")
    TMap<FName, int32> Values;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FSFVOnRestored);

// Opt-in persistence for small puzzle states. Keys must be stable and unique within a chapter.
UCLASS(ClassGroup=(SFV), meta=(BlueprintSpawnableComponent))
class USFVCheckpointPart : public UActorComponent
{
    GENERATED_BODY()

public:
    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Checkpoint")
    FName PersistentId;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Checkpoint")
    FSFVStateRecord State;

    UPROPERTY(BlueprintAssignable, Category="Checkpoint")
    FSFVOnRestored OnRestored;

    virtual bool Capture(FSFVStateRecord& Out) const { Out = State; return true; }
    virtual bool CanApply(const FSFVStateRecord& Record) const { return true; }
    // A valid snapshot may be temporarily obstructed. Keep it eligible for a later load.
    virtual bool CanRestoreAt(const FSFVStateRecord& Record, const FVector& Location, const APawn* Player) const { return true; }
    // Only components whose saved shape is tested by CanRestoreAt may be omitted from the live query.
    virtual const UPrimitiveComponent* RestoredCollider() const { return nullptr; }
    virtual void ApplyRecord(const FSFVStateRecord& Record) { State = Record; }
};

UCLASS()
class USFVSaveGame : public USaveGame
{
    GENERATED_BODY()

public:
    static constexpr int32 CurrentVersion = 1;
    UPROPERTY(SaveGame)
    int32 Schema = 0;
    UPROPERTY(SaveGame)
    int64 Revision = 0;
    UPROPERTY(SaveGame)
    FString Map;
    UPROPERTY(SaveGame)
    FName Checkpoint;
    UPROPERTY(SaveGame)
    FVector Location = FVector::ZeroVector;
    UPROPERTY(SaveGame)
    FRotator View = FRotator::ZeroRotator;
    UPROPERTY(SaveGame)
    bool bLight = true;
    UPROPERTY(SaveGame)
    TArray<FName> Facts;
    UPROPERTY(SaveGame)
    TMap<FName, FSFVStateRecord> Parts;

    bool IsCompatible() const;
};

UCLASS()
class USFVCheckpointSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category="SFV|Checkpoint")
    bool WriteCheckpoint(FName Slot, FName Checkpoint);

    UFUNCTION(BlueprintCallable, Category="SFV|Checkpoint")
    bool LoadCheckpoint(FName Slot);

    static FString ChapterPath(const UWorld* World);
    USFVSaveGame* ReadLatest(FName Slot) const;
    bool ApplyCheckpoint(const USFVSaveGame* Data);

private:
    bool bBusy = false;
};

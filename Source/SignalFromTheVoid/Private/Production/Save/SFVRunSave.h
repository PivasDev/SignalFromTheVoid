#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Save/SFVCheckpoint.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SFVRunSave.generated.h"

// One loaded sector. Only stable IDs and values cross the disk boundary.
UCLASS()
class USFVRunSave : public USaveGame
{
    GENERATED_BODY()

public:
    // Envelope version this copy was read from. The header stores it, the payload does not.
    uint32 Schema = 0;

    UPROPERTY(SaveGame)
    int64 Revision = 0;

    UPROPERTY(SaveGame)
    FName ChapterId;

    UPROPERTY(SaveGame)
    FString Map;

    UPROPERTY(SaveGame)
    FVector Location = FVector::ZeroVector;

    UPROPERTY(SaveGame)
    FRotator View = FRotator::ZeroRotator;

    UPROPERTY(SaveGame)
    float Stamina = 1.f;

    UPROPERTY(SaveGame)
    bool bExhausted = false;

    UPROPERTY(SaveGame)
    TArray<FName> Facts;

    UPROPERTY(SaveGame)
    TMap<FName, FSFVStateRecord> Parts;
};

UCLASS()
class USFVRunSaves : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category="SFV|Save")
    bool Write(FName Slot);

    UFUNCTION(BlueprintCallable, Category="SFV|Save")
    bool Read(FName Slot);

private:
    bool bBusy = false;
};

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameStateBase.h"
#include "SFVProductionMode.generated.h"

class USFVRunSave;

UENUM(BlueprintType)
enum class ESFVRunPhase : uint8 { Starting, Playing, Paused };

UCLASS()
class ASFVRunState : public AGameStateBase
{
    GENERATED_BODY()

public:
    UPROPERTY(BlueprintReadOnly, Category="SFV|Session")
    ESFVRunPhase Phase = ESFVRunPhase::Starting;

    UPROPERTY(BlueprintReadOnly, Category="SFV|Session")
    FName ChapterId;
};

UCLASS()
class ASFVProductionMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    ASFVProductionMode();

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="SFV|Session")
    FName ChapterId;

    // Only a mode that recognizes a previous layout may upgrade its in-memory snapshot.
    // Save.Schema tells which envelope it came from. The upgraded copy still passes every check.
    virtual void UpgradeCheckpoint(USFVRunSave& Save) const {}
    virtual uint32 CheckpointSchema() const { return 1; }
    // How many schemas before the current one UpgradeCheckpoint understands. Others stay protected.
    uint32 PriorSchemas = 0;
    // Called only after all individual components have accepted their own records.
    virtual bool ValidateCheckpoint(const USFVRunSave& Save) const { return true; }
    virtual void InitGameState() override;
    virtual void StartPlay() override;
};

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameStateBase.h"
#include "SFVProductionMode.generated.h"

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

    virtual void InitGameState() override;
    virtual void StartPlay() override;
};

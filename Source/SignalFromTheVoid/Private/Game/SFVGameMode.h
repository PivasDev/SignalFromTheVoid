#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "SFVGameMode.generated.h"

UCLASS()
class ASFVGameMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    ASFVGameMode();
    virtual void StartPlay() override;
    virtual AActor* FindPlayerStart_Implementation(AController* Player, const FString& IncomingName) override;
};

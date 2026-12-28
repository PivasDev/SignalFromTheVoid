#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "SFVPost56Mode.generated.h"

UCLASS()
class ASFVPost56Walker : public ACharacter
{
    GENERATED_BODY()
public:
    ASFVPost56Walker();
};

UCLASS()
class ASFVPost56Mode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ASFVPost56Mode();
};

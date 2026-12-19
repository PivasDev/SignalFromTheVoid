#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "SFVRelayHUD.generated.h"

UCLASS()
class ASFVRelayHUD : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
};

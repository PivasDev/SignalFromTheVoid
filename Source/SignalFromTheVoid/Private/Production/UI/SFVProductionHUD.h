#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "SFVProductionHUD.generated.h"

UCLASS()
class ASFVProductionHUD : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
};

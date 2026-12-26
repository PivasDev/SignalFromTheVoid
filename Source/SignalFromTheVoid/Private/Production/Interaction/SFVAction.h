#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "SFVAction.generated.h"

class APlayerController;
class USFVUsePoint;

UINTERFACE(meta=(CannotImplementInterfaceInBlueprint))
class USFVAction : public UInterface
{
    GENERATED_BODY()
};

// The operator owns focus and timing. The target owns the rules and state of each point.
class ISFVAction
{
    GENERATED_BODY()

public:
    virtual bool IsActionAvailable(const USFVUsePoint* Point) const = 0;
    virtual FText ActionHint(const USFVUsePoint* Point) const = 0;
    virtual float ActionHoldSeconds(const USFVUsePoint* Point) const { return 0.f; }
    virtual bool PerformAction(USFVUsePoint* Point, APlayerController* User) = 0;
};

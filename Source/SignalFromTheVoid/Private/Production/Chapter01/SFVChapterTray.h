#pragma once

#include "CoreMinimal.h"
#include "Production/Interaction/SFVControl.h"
#include "SFVChapterTray.generated.h"

// A single anchor and save part for both visits. The later inspection is a story fact.
UCLASS()
class ASFVChapterTray : public ASFVControl
{
    GENERATED_BODY()

public:
    virtual bool IsActionAvailable(const USFVUsePoint* Target) const override;
    virtual FText ActionHint(const USFVUsePoint* Target) const override;
    virtual bool PerformAction(USFVUsePoint* Target, APlayerController* User) override;
};

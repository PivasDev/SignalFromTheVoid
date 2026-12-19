#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SFVRelaySession.h"
#include "SFVRelayPanel.generated.h"

class UStaticMeshComponent;

// Overlays the existing display in 01. The frame and carriage have independent halves of the seal.
UCLASS(Transient)
class ASFVRelayPanel : public AActor
{
    GENERATED_BODY()

public:
    ASFVRelayPanel();
    void Apply(const FSFVRelaySession& Session);

private:
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> Slider;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> FrameSeal;
    UPROPERTY()
    TObjectPtr<UStaticMeshComponent> SliderSeal;
};

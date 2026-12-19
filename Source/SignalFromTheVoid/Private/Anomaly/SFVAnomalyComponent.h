#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "SFVAnomalyComponent.generated.h"

struct FSFVAbsence
{
    float Elapsed = 0.f;

    bool Step(float Delta, bool bHidden, float Delay)
    {
        Elapsed = bHidden ? Elapsed + FMath::Clamp(Delta, 0.f, .125f) : 0.f;
        return bHidden && Elapsed >= FMath::Max(0.f, Delay);
    }
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FSFVOnAnomaly);

UCLASS(ClassGroup=(SFV), meta=(BlueprintSpawnableComponent))
class USFVAnomalyComponent : public USceneComponent
{
    GENERATED_BODY()

public:
    USFVAnomalyComponent();
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Observation", meta=(ClampMin="0"))
    float SafeDistance = 300.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Observation", meta=(ClampMin="0"))
    float Delay = 1.5f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Observation", meta=(ClampMin="0", ClampMax="0.5"))
    float FrameMargin = .05f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Observation")
    TArray<FVector> Probes;
    UPROPERTY(BlueprintReadOnly, Category="Observation")
    bool bFired = false;
    UPROPERTY(BlueprintAssignable, Category="Observation")
    FSFVOnAnomaly OnChange;

    UFUNCTION(BlueprintCallable, Category="SFV|Anomaly")
    void Arm();
    UFUNCTION(BlueprintCallable, Category="SFV|Anomaly")
    void ResetObservation(bool bAlreadyChanged = false);

    bool HiddenFrom(APlayerController* Viewer) const;
    virtual void TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* TickFunction) override;
private:
    FSFVAbsence Absence;
};

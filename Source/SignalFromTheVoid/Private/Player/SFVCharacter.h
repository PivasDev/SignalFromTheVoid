#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "SFVCharacter.generated.h"

class UCameraComponent;
class USpotLightComponent;

UCLASS()
class ASFVCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    ASFVCharacter();
    void Move(const FVector2D& Direction);
    void ToggleFlashlight();
    bool IsFlashlightOn() const;
    void UpdateInspectionLight(bool bInspecting, float Delta);

private:
    static constexpr float FullBeam = 950.f;
    UPROPERTY(VisibleAnywhere, Category = "First Person")
    TObjectPtr<UCameraComponent> Camera;

    UPROPERTY(VisibleAnywhere, Category = "First Person")
    TObjectPtr<USpotLightComponent> Flashlight;
};

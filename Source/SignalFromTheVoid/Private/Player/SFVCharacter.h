#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "SFVCharacter.generated.h"

class UCameraComponent;
class USpotLightComponent;

USTRUCT(BlueprintType)
struct FSFVPlayerSettings
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Movement")
    float WalkSpeed = 320.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Movement")
    float Acceleration = 1500.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Movement")
    float Braking = 1800.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="View")
    float FieldOfView = 90.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Light")
    float FullBeam = 950.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Light")
    float NearBeam = 12.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Light")
    float AdaptSpeed = 12.f;
};

UCLASS()
class ASFVCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    ASFVCharacter();
    virtual void BeginPlay() override;
    UFUNCTION(BlueprintCallable, Category="SFV|Player")
    void ApplySettings(FSFVPlayerSettings Settings);
    UFUNCTION(BlueprintCallable, Category="SFV|Player")
    void SetFlashlightOn(bool bEnabled);
    void Move(const FVector2D& Direction);
    void ToggleFlashlight();
    UFUNCTION(BlueprintPure, Category="SFV|Player")
    bool IsFlashlightOn() const;
    void UpdateInspectionLight(bool bInspecting, float Delta);

private:
    UPROPERTY(EditDefaultsOnly, Category="SFV|Player")
    FSFVPlayerSettings Profile;
    UPROPERTY(VisibleAnywhere, Category = "First Person")
    TObjectPtr<UCameraComponent> Camera;

    UPROPERTY(VisibleAnywhere, Category = "First Person")
    TObjectPtr<USpotLightComponent> Flashlight;
};

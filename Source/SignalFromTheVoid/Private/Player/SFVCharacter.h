#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "SFVCharacter.generated.h"

class UCameraComponent;
class USpotLightComponent;
class USoundBase;
class UMaterialInterface;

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
    virtual void Tick(float DeltaSeconds) override;
    UFUNCTION(BlueprintCallable, Category="SFV|Player")
    void ApplySettings(FSFVPlayerSettings Settings);
    UFUNCTION(BlueprintCallable, Category="SFV|Player")
    void SetFlashlightOn(bool bEnabled);
    void Move(const FVector2D& Direction);
    void ToggleFlashlight();
    UFUNCTION(BlueprintPure, Category="SFV|Player")
    bool IsFlashlightOn() const;
    void UpdateInspectionLight(bool bInspecting, float Delta);
    void ToggleCamcorder();
    void ToggleNightVision();
    UFUNCTION(BlueprintPure, Category="SFV|Player")
    bool IsNightVisionOn() const { return bNightVision; }
    bool IsCamcorderRaised() const { return bCamcorder; }
    bool IsSprinting() const { return bSprinting; }
    bool IsSneaking() const { return bSneaking; }
    float GetBattery() const { return Battery; }
    float GetStamina() const { return Stamina; }
    float GetRecordingTime() const { return RecordingTime; }
    float GetZoom() const { return Zoom; }

private:
    UPROPERTY(EditDefaultsOnly, Category="SFV|Player")
    FSFVPlayerSettings Profile;
    UPROPERTY(VisibleAnywhere, Category = "First Person")
    TObjectPtr<UCameraComponent> Camera;

    UPROPERTY(VisibleAnywhere, Category = "First Person")
    TObjectPtr<USpotLightComponent> Flashlight;

    UPROPERTY()
    TObjectPtr<UMaterialInterface> FlashlightLens;
    UPROPERTY(Transient)
    TArray<TObjectPtr<USoundBase>> Footsteps;

    void SetNightVision(bool bEnabled);
    void UpdateGait(float Delta, bool bRun, bool bQuiet);
    void UpdateView(float Delta, bool bZoom);
    void PlayStep();
    void PlaySwitch(float ChirpHz);

    bool bCamcorder = false;
    bool bNightVision = false;
    bool bSprinting = false;
    bool bSneaking = false;
    bool bExhausted = false;
    float Battery = 1.f;
    float Stamina = 1.f;
    float RecordingTime = 0.f;
    float Zoom = 0.f;
    float Stride = 0.f;
    float Sway = 0.f;
    int32 StepIndex = 0;
};

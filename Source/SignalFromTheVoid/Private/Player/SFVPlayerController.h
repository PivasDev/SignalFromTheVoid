#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "SFVPlayerController.generated.h"

class UInputAction;
class UInputMappingContext;
class USFVReceiverComponent;
class USFVUsePoint;
struct FInputActionValue;

UCLASS()
class ASFVPlayerController : public APlayerController
{
    GENERATED_BODY()

public:
    ASFVPlayerController();
    virtual void UpdateCameraManager(float DeltaSeconds) override;
    UFUNCTION(BlueprintPure, Category="SFV|Interaction")
    USFVUsePoint* GetFocusedPoint() const;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="SFV|Checkpoint")
    FName QuickSlot = TEXT("Quick");

    void ShowNotice(const FText& Message, float Duration = 2.5f);
    FText CurrentNotice() const;

protected:
    virtual void SetupInputComponent() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    TWeakObjectPtr<USFVUsePoint> FocusedPoint;
    FText Notice;
    double NoticeUntil = 0.;
    void Move(const FInputActionValue& Value);
    void Look(const FInputActionValue& Value);
    void ToggleFlashlight();
    void ToggleCamcorder();
    void ToggleNightVision();
    void UsePoint();
    void QuickSave();
    void QuickLoad();
    void PreviewGraphics();
    void ConfirmGraphics();
    void RevertGraphics();
    int32 NextProfile = 0;

    UPROPERTY(VisibleAnywhere, Category = "Signal")
    TObjectPtr<USFVReceiverComponent> Receiver;

    UPROPERTY(Transient)
    TObjectPtr<UInputMappingContext> SignalContext;

    UPROPERTY()
    TObjectPtr<UInputMappingContext> PlayerContext;

    UPROPERTY()
    TObjectPtr<UInputAction> MoveAction;

    UPROPERTY()
    TObjectPtr<UInputAction> LookAction;

    UPROPERTY()
    TObjectPtr<UInputAction> FlashlightAction;

    UPROPERTY(EditDefaultsOnly, Category = "Input", meta = (ClampMin = "0.01"))
    float MouseSensitivity = 0.12f;
};

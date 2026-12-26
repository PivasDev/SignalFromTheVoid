#pragma once

#include "CoreMinimal.h"
#include "Engine/HitResult.h"
#include "GameFramework/Character.h"
#include "SFVExplorer.generated.h"

class UCameraComponent;
class UEnhancedInputLocalPlayerSubsystem;
class UInputMappingContext;
class USkeletalMeshComponent;
struct FInputActionValue;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FSFVExplorerStep, const FHitResult&, Floor, float, NoiseLevel);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FSFVExplorerBreath, float, Effort);

UCLASS()
class ASFVExplorer : public ACharacter
{
    GENERATED_BODY()

public:
    ASFVExplorer();

    UFUNCTION(BlueprintPure, Category="SFV|View")
    UCameraComponent* GetCamera() const { return Camera; }

    UFUNCTION(BlueprintCallable, Category="SFV|View")
    void SetViewSettings(float NewFieldOfView, float NewSensitivity);

    UFUNCTION(BlueprintPure, Category="SFV|Movement")
    float GetStamina() const { return Stamina; }

    UFUNCTION(BlueprintPure, Category="SFV|Movement")
    bool IsExhausted() const { return bExhausted; }

    UFUNCTION(BlueprintPure, Category="SFV|Movement")
    bool IsSprinting() const;

    UFUNCTION(BlueprintPure, Category="SFV|Movement")
    bool IsQuiet() const { return bQuietHeld || IsCrouched(); }

    void RestoreStamina(float NewStamina, bool bWasExhausted);

    // Get Surface Type on Floor selects the step sample. Gameplay noise is already emitted.
    UPROPERTY(BlueprintAssignable, Category="SFV|Movement")
    FSFVExplorerStep OnFootstep;

    UPROPERTY(BlueprintAssignable, Category="SFV|Movement")
    FSFVExplorerBreath OnBreath;

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
    virtual void UnPossessed() override;
    virtual void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
    virtual void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;

private:
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|View", meta=(AllowPrivateAccess="true"))
    TObjectPtr<UCameraComponent> Camera;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="SFV|View", meta=(AllowPrivateAccess="true"))
    TObjectPtr<USkeletalMeshComponent> Arms;

    UPROPERTY(EditDefaultsOnly, Category="SFV|View", meta=(ClampMin="0.01", ClampMax="2"))
    float MouseSensitivity = .12f;

    UPROPERTY(Transient)
    TObjectPtr<UInputMappingContext> MovementContext;

    TWeakObjectPtr<UEnhancedInputLocalPlayerSubsystem> InputOwner;

    void RemoveMovementContext();
    void Move(const FInputActionValue& Value);
    void Look(const FInputActionValue& Value);
    void SetSprintHeld(bool bHeld);
    void SetQuietHeld(bool bHeld);
    void SetCrouchHeld(bool bHeld);
    void RefreshSpeed();

    UFUNCTION()
    void AfterMovement(float DeltaSeconds, FVector OldLocation, FVector OldVelocity);

    float Stamina = 1.f;
    float StepPhase = 0.f;
    float BreathPhase = 0.f;
    bool bExhausted = false;
    bool bSprintHeld = false;
    bool bQuietHeld = false;
};

#include "SFVCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

ASFVCharacter::ASFVCharacter()
{
    GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
    BaseEyeHeight = 75.f;
    bUseControllerRotationYaw = true;
    GetCharacterMovement()->MaxWalkSpeed = 320.f;
    GetCharacterMovement()->MaxAcceleration = 1500.f;
    GetCharacterMovement()->BrakingDecelerationWalking = 1800.f;

    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(GetCapsuleComponent());
    Camera->SetRelativeLocation(FVector(0, 0, BaseEyeHeight));
    Camera->bUsePawnControlRotation = true;
    Camera->FieldOfView = 90.f;

    Flashlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Flashlight"));
    Flashlight->SetupAttachment(Camera);
    Flashlight->SetRelativeLocation(FVector(8, 12, -10));
    Flashlight->SetMobility(EComponentMobility::Movable);
    Flashlight->SetIntensityUnits(ELightUnits::Candelas);
    Flashlight->SetIntensity(FullBeam);
    Flashlight->SetLightColor(FLinearColor(1.f, 0.87f, 0.67f));
    Flashlight->SetAttenuationRadius(1650.f);
    Flashlight->SetInnerConeAngle(16.f);
    Flashlight->SetOuterConeAngle(31.f);
    Flashlight->SetSourceRadius(1.7f);
    Flashlight->SetVolumetricScatteringIntensity(0.13f);
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Lens(TEXT("/Game/SFV/Art/Relay/M_LampGlass"));
    Flashlight->SetLightFunctionMaterial(Lens.Object);
    Flashlight->SetCastShadows(true);
}

void ASFVCharacter::Move(const FVector2D& Direction)
{
    // The capsule follows yaw only. Looking down must not slow the player.
    AddMovementInput(GetActorForwardVector(), Direction.Y);
    AddMovementInput(GetActorRightVector(), Direction.X);
}

void ASFVCharacter::ToggleFlashlight()
{
    Flashlight->ToggleVisibility();
}

bool ASFVCharacter::IsFlashlightOn() const
{
    return Flashlight->IsVisible();
}

void ASFVCharacter::UpdateInspectionLight(bool bInspecting, float Delta)
{
    // At arm's length the ordinary beam washes out both halves of a seal.
    const float Target = bInspecting ? 12.f : FullBeam;
    if (Flashlight->Intensity == Target) return;
    const float Value = FMath::FInterpTo(Flashlight->Intensity, Target, Delta, 12.f);
    Flashlight->SetIntensity(FMath::IsNearlyEqual(Value, Target, .1f) ? Target : Value);
}

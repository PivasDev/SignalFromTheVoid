#include "SFVExplorer.h"

#include "Audio/SFVAudioSubsystem.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"

namespace SFVExplorer
{
    constexpr float WalkSpeed = 220.f;
    constexpr float SprintSpeed = 410.f;
    constexpr float QuietSpeed = 95.f;
    constexpr float CrouchSpeed = 110.f;
    constexpr float RecoveryThreshold = .35f;

    void EmitNoise(ACharacter& Source, const FVector& Position, float Level)
    {
        FSFVSoundEvent Event;
        Event.NoiseLevel = Level;
        Source.GetWorld()->GetSubsystem<USFVAudioSubsystem>()->Emit(Event, Position, &Source);
    }
}

ASFVExplorer::ASFVExplorer()
{
    GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);
    GetCapsuleComponent()->bReturnMaterialOnMove = true;
    bUseControllerRotationYaw = true;

    auto* Movement = GetCharacterMovement();
    Movement->GetNavAgentPropertiesRef().bCanCrouch = true;
    Movement->SetCrouchedHalfHeight(56.f);
    Movement->MaxAcceleration = 1500.f;
    Movement->BrakingDecelerationWalking = 1800.f;
    RefreshSpeed();

    BaseEyeHeight = 72.f;
    CrouchedEyeHeight = 44.f;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(GetCapsuleComponent());
    Camera->SetRelativeLocation(FVector(0, 0, BaseEyeHeight));
    Camera->bUsePawnControlRotation = true;

    Arms = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Arms"));
    Arms->SetupAttachment(Camera);
    Arms->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
    Arms->SetOnlyOwnerSee(true);
    Arms->SetCastShadow(false);
    Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Arms->SetGenerateOverlapEvents(false);
    GetMesh()->SetOwnerNoSee(true);
}

void ASFVExplorer::BeginPlay()
{
    Super::BeginPlay();
    SetViewSettings(Camera->FieldOfView, MouseSensitivity);
    OnCharacterMovementUpdated.AddDynamic(this, &ThisClass::AfterMovement);
}

void ASFVExplorer::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
    Super::SetupPlayerInputComponent(PlayerInputComponent);
    RemoveMovementContext();
    auto* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
    auto* PC = Cast<APlayerController>(GetController());
    if (!ensure(Input && PC)) return;
    auto* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer());
    if (!ensure(Subsystem)) return;

    MovementContext = NewObject<UInputMappingContext>(this);
    const auto MapAxis = [this](UInputAction* Action, FKey Key, bool bY, bool bNegate)
    {
        auto& Mapping = MovementContext->MapKey(Action, Key);
        if (bY) Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(MovementContext));
        if (bNegate) Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(MovementContext));
    };
    auto* MoveAction = NewObject<UInputAction>(MovementContext);
    MoveAction->ValueType = EInputActionValueType::Axis2D;
    MoveAction->AccumulationBehavior = EInputActionAccumulationBehavior::Cumulative;
    MapAxis(MoveAction, EKeys::W, true, false);
    MapAxis(MoveAction, EKeys::S, true, true);
    MapAxis(MoveAction, EKeys::A, false, true);
    MapAxis(MoveAction, EKeys::D, false, false);
    Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ThisClass::Move);

    auto* LookAction = NewObject<UInputAction>(MovementContext);
    LookAction->ValueType = EInputActionValueType::Axis2D;
    LookAction->AccumulationBehavior = EInputActionAccumulationBehavior::Cumulative;
    MapAxis(LookAction, EKeys::MouseX, false, false);
    MapAxis(LookAction, EKeys::MouseY, true, false);
    Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &ThisClass::Look);

    const auto BindHeld = [this, Input](FKey Key, void (ThisClass::*Handler)(bool))
    {
        auto* Action = NewObject<UInputAction>(MovementContext);
        MovementContext->MapKey(Action, Key);
        Input->BindAction(Action, ETriggerEvent::Started, this, Handler, true);
        Input->BindAction(Action, ETriggerEvent::Completed, this, Handler, false);
        Input->BindAction(Action, ETriggerEvent::Canceled, this, Handler, false);
    };
    BindHeld(EKeys::LeftShift, &ThisClass::SetSprintHeld);
    BindHeld(EKeys::LeftControl, &ThisClass::SetQuietHeld);
    BindHeld(EKeys::LeftAlt, &ThisClass::SetCrouchHeld);
    InputOwner = Subsystem;
    Subsystem->AddMappingContext(MovementContext, 0);
}

void ASFVExplorer::RemoveMovementContext()
{
    if (InputOwner.IsValid() && MovementContext) InputOwner->RemoveMappingContext(MovementContext);
    InputOwner.Reset();
    MovementContext = nullptr;
}

void ASFVExplorer::UnPossessed()
{
    RemoveMovementContext();
    bSprintHeld = bQuietHeld = false;
    UnCrouch();
    RefreshSpeed();
    Super::UnPossessed();
}

void ASFVExplorer::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    RemoveMovementContext();
    OnCharacterMovementUpdated.RemoveDynamic(this, &ThisClass::AfterMovement);
    Super::EndPlay(EndPlayReason);
}

void ASFVExplorer::Move(const FInputActionValue& Value)
{
    const FVector2D Direction = Value.Get<FVector2D>().GetClampedToMaxSize(1.);
    AddMovementInput(GetActorForwardVector(), Direction.Y);
    AddMovementInput(GetActorRightVector(), Direction.X);
}

void ASFVExplorer::Look(const FInputActionValue& Value)
{
    // Viewport MouseY already points up. Both axes accumulate displacement since the last frame.
    const FVector2D Delta = Value.Get<FVector2D>() * MouseSensitivity;
    AddControllerYawInput(Delta.X);
    AddControllerPitchInput(Delta.Y);
}

void ASFVExplorer::SetViewSettings(float NewFieldOfView, float NewSensitivity)
{
    if (FMath::IsFinite(NewFieldOfView)) Camera->SetFieldOfView(FMath::Clamp(NewFieldOfView, 60.f, 120.f));
    if (FMath::IsFinite(NewSensitivity)) MouseSensitivity = FMath::Clamp(NewSensitivity, .01f, 2.f);
}

void ASFVExplorer::SetSprintHeld(bool bHeld)
{
    bSprintHeld = bHeld;
    RefreshSpeed();
}

void ASFVExplorer::SetQuietHeld(bool bHeld)
{
    bQuietHeld = bHeld;
    RefreshSpeed();
}

void ASFVExplorer::SetCrouchHeld(bool bHeld)
{
    if (bHeld) Crouch();
    else UnCrouch();
}

void ASFVExplorer::OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
    Super::OnStartCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
    Camera->SetRelativeLocation(FVector(0, 0, BaseEyeHeight));
    RefreshSpeed();
}

void ASFVExplorer::OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
    Super::OnEndCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
    Camera->SetRelativeLocation(FVector(0, 0, BaseEyeHeight));
    RefreshSpeed();
}

void ASFVExplorer::RefreshSpeed()
{
    auto* Movement = GetCharacterMovement();
    Movement->MaxWalkSpeedCrouched = bQuietHeld ? SFVExplorer::QuietSpeed : SFVExplorer::CrouchSpeed;
    Movement->MaxWalkSpeed = bQuietHeld ? SFVExplorer::QuietSpeed
        : bSprintHeld && !bExhausted ? SFVExplorer::SprintSpeed : SFVExplorer::WalkSpeed;
}

bool ASFVExplorer::IsSprinting() const
{
    return bSprintHeld && !IsQuiet() && !bExhausted && GetCharacterMovement()->IsMovingOnGround()
        && GetVelocity().Size2D() > SFVExplorer::WalkSpeed;
}

void ASFVExplorer::RestoreStamina(float NewStamina, bool bWasExhausted)
{
    if (!FMath::IsFinite(NewStamina)) return;
    Stamina = FMath::Clamp(NewStamina, 0.f, 1.f);
    bExhausted = Stamina <= 0.f || (bWasExhausted && Stamina < SFVExplorer::RecoveryThreshold);
    StepPhase = BreathPhase = 0.f;
    RefreshSpeed();
}

void ASFVExplorer::AfterMovement(float DeltaSeconds, FVector OldLocation, FVector OldVelocity)
{
    if (!IsLocallyControlled() || DeltaSeconds <= 0.f) return;
    const bool bRunning = IsSprinting();
    Stamina = FMath::Clamp(Stamina + DeltaSeconds * (bRunning ? -1.f / 6.f : 1.f / 9.f), 0.f, 1.f);
    if ((!bExhausted && Stamina <= 0.f) || (bExhausted && Stamina >= SFVExplorer::RecoveryThreshold))
    {
        bExhausted = Stamina <= 0.f;
        RefreshSpeed();
    }

    const float Effort = 1.f - Stamina;
    BreathPhase += DeltaSeconds * FMath::Lerp(.25f, .9f, Effort);
    if (BreathPhase >= 1.f)
    {
        BreathPhase = FMath::Frac(BreathPhase);
        if (bExhausted) SFVExplorer::EmitNoise(*this, Camera->GetComponentLocation(), .12f);
        OnBreath.Broadcast(Effort);
    }

    const auto* Movement = GetCharacterMovement();
    if (!Movement->IsMovingOnGround() || !Movement->CurrentFloor.IsWalkableFloor()) return;
    // Bound travel by relative speed so platform motion and teleporting cannot manufacture steps.
    const double Distance = FMath::Min(FVector::Dist2D(OldLocation, GetActorLocation()), GetVelocity().Size2D() * DeltaSeconds);
    StepPhase += Distance / (bRunning ? 133.f : IsQuiet() ? 58.f : 95.f);
    if (StepPhase >= 1.f)
    {
        StepPhase = FMath::Frac(StepPhase);
        const float Noise = bRunning ? 1.f : IsQuiet() ? .1f : .4f;
        const FHitResult& Floor = Movement->CurrentFloor.HitResult;
        SFVExplorer::EmitNoise(*this, Floor.ImpactPoint, Noise);
        OnFootstep.Broadcast(Floor, Noise);
    }
}

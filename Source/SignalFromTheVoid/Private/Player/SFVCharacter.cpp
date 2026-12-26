#include "SFVCharacter.h"

#include "Audio/SFVAudioSubsystem.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInterface.h"
#include "SFVPlayerController.h"
#include "Sound/SoundWaveProcedural.h"
#include "UObject/ConstructorHelpers.h"

ASFVCharacter::ASFVCharacter()
{
    PrimaryActorTick.bCanEverTick = true;
    GetCapsuleComponent()->InitCapsuleSize(34.f, 90.f);
    BaseEyeHeight = 75.f;
    bUseControllerRotationYaw = true;

    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(GetCapsuleComponent());
    Camera->SetRelativeLocation(FVector(0, 0, BaseEyeHeight));
    Camera->bUsePawnControlRotation = true;

    // A single camera renders both views. The phosphor grade is applied after
    // desaturation, so emergency lighting and the IR illuminator read alike.
    Camera->SetPostProcessBlendWeight(0.f);
    auto& IR = Camera->PostProcessSettings;
    IR.bOverride_ColorSaturation = true;
    IR.ColorSaturation = FVector4(1., 1., 1., 0.);
    IR.bOverride_ColorGain = true;
    IR.ColorGain = FVector4(.52, 1.12, .66, 1.);
    IR.bOverride_ColorGamma = true;
    IR.ColorGamma = FVector4(1., 1., 1., 1.15);
    IR.bOverride_AutoExposureBias = true;
    IR.AutoExposureBias = -1.f;
    IR.bOverride_FilmGrainIntensity = true;
    IR.FilmGrainIntensity = .52f;
    IR.bOverride_VignetteIntensity = true;
    IR.VignetteIntensity = .65f;
    IR.bOverride_BloomIntensity = true;
    IR.BloomIntensity = .52f;

    Flashlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Flashlight"));
    Flashlight->SetupAttachment(Camera);
    Flashlight->SetRelativeLocation(FVector(8, 12, -10));
    Flashlight->SetMobility(EComponentMobility::Movable);
    Flashlight->SetIntensityUnits(ELightUnits::Candelas);
    Flashlight->SetLightColor(FLinearColor(1.f, 0.87f, 0.67f));
    Flashlight->SetAttenuationRadius(1650.f);
    Flashlight->SetInnerConeAngle(16.f);
    Flashlight->SetOuterConeAngle(31.f);
    Flashlight->SetSourceRadius(1.7f);
    Flashlight->SetVolumetricScatteringIntensity(0.13f);
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Lens(TEXT("/Game/SFV/Art/Relay/M_LampGlass"));
    FlashlightLens = Lens.Object;
    Flashlight->SetLightFunctionMaterial(FlashlightLens);
    Flashlight->SetCastShadows(true);
    ApplySettings(Profile);
}

void ASFVCharacter::BeginPlay()
{
    Super::BeginPlay();
    ApplySettings(Profile);
    for (int32 Index = 1; Index <= 4; ++Index)
    {
        const FString Path = FString::Printf(TEXT("/Game/SFV/R17/Audio/SW_Step%d.SW_Step%d"), Index, Index);
        if (auto* Sound = LoadObject<USoundBase>(nullptr, *Path)) Footsteps.Add(Sound);
    }
}

void ASFVCharacter::ApplySettings(FSFVPlayerSettings Settings)
{
    Profile = Settings;
    auto* Movement = GetCharacterMovement();
    Profile.WalkSpeed = FMath::Clamp(Profile.WalkSpeed, 1.f, 1200.f);
    Movement->MaxWalkSpeed = Profile.WalkSpeed;
    Movement->MaxAcceleration = FMath::Max(1.f, Profile.Acceleration);
    Movement->BrakingDecelerationWalking = FMath::Max(1.f, Profile.Braking);
    Profile.FieldOfView = FMath::Clamp(Profile.FieldOfView, 60.f, 120.f);
    Camera->SetFieldOfView(Profile.FieldOfView);
    Profile.FullBeam = FMath::Max(1.f, Profile.FullBeam);
    Profile.NearBeam = FMath::Clamp(Profile.NearBeam, 0.f, Profile.FullBeam);
    Flashlight->SetIntensity(Profile.FullBeam);
}

void ASFVCharacter::SetFlashlightOn(bool bEnabled)
{
    SetNightVision(false);
    Flashlight->SetVisibility(bEnabled);
}

void ASFVCharacter::Move(const FVector2D& Direction)
{
    // The capsule follows yaw only. Looking down must not slow the player.
    AddMovementInput(GetActorForwardVector(), Direction.Y);
    AddMovementInput(GetActorRightVector(), Direction.X);
}

void ASFVCharacter::ToggleFlashlight()
{
    SetFlashlightOn(!IsFlashlightOn());
    PlaySwitch(0.f);
}

bool ASFVCharacter::IsFlashlightOn() const
{
    return !bNightVision && Flashlight->IsVisible();
}

void ASFVCharacter::UpdateInspectionLight(bool bInspecting, float Delta)
{
    // At arm's length the ordinary beam washes out both halves of a seal.
    const float Target = bNightVision ? (bInspecting ? 4.f : 56.f)
        : (bInspecting ? Profile.NearBeam : Profile.FullBeam);
    if (Flashlight->Intensity == Target) return;
    const float Value = FMath::FInterpTo(Flashlight->Intensity, Target, Delta, Profile.AdaptSpeed);
    Flashlight->SetIntensity(FMath::IsNearlyEqual(Value, Target, .1f) ? Target : Value);
}

void ASFVCharacter::SetNightVision(bool bEnabled)
{
    if (bNightVision == bEnabled) return;
    bNightVision = bEnabled;
    // Share the shadow map and never leave a visible beam on after an IR scan.
    Flashlight->SetVisibility(bEnabled);
    Flashlight->SetLightFunctionMaterial(bEnabled ? nullptr : FlashlightLens.Get());
    Flashlight->SetRelativeLocation(bEnabled ? FVector(4, 0, -2) : FVector(8, 12, -10));
    Flashlight->SetInnerConeAngle(bEnabled ? 26.f : 16.f);
    Flashlight->SetOuterConeAngle(bEnabled ? 49.f : 31.f);
    Flashlight->SetIntensity(bEnabled ? 56.f : Profile.FullBeam);
}

void ASFVCharacter::ToggleCamcorder()
{
    bCamcorder = !bCamcorder;
    if (!bCamcorder) SetNightVision(false);
    PlaySwitch(bCamcorder ? 870.f : 460.f);
}

void ASFVCharacter::ToggleNightVision()
{
    if (!bNightVision && Battery < .08f)
    {
        if (auto* PC = Cast<ASFVPlayerController>(GetController()))
            PC->ShowNotice(NSLOCTEXT("SFV", "IRWait", "ИК-подсветка заряжается"), 1.5f);
        return;
    }
    bCamcorder = true;
    SetNightVision(!bNightVision);
    PlaySwitch(bNightVision ? 1480.f : 580.f);
}

void ASFVCharacter::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const auto* PC = Cast<APlayerController>(GetController());
    if (!PC || !PC->IsLocalController()) return;
    UpdateGait(DeltaSeconds, PC->IsInputKeyDown(EKeys::LeftShift), PC->IsInputKeyDown(EKeys::LeftControl));
    UpdateView(DeltaSeconds, PC->IsInputKeyDown(EKeys::LeftMouseButton));
}

void ASFVCharacter::UpdateGait(float Delta, bool bRun, bool bQuiet)
{
    auto* Movement = GetCharacterMovement();
    const float Speed = Movement->IsMovingOnGround() ? float(GetVelocity().Size2D()) : 0.f;
    bSneaking = bQuiet;
    if (Stamina >= .35f) bExhausted = false;
    const bool bCanRun = bRun && !bSneaking && !bExhausted;
    bSprinting = bCanRun && Speed > Profile.WalkSpeed * .6f;
    Movement->MaxWalkSpeed = Profile.WalkSpeed * (bSneaking ? .36f : bCanRun ? 1.55f : 1.f);
    Stamina = FMath::Clamp(Stamina + Delta * (bSprinting ? -1.f / 5.5f : 1.f / 8.f), 0.f, 1.f);
    if (Stamina <= 0.f) bExhausted = true;

    // Advance steps by travelled distance. Pushing a wall doesn't attract a guard.
    const float OldStride = Stride;
    Stride += Speed * Delta / (bSprinting ? 146.f : bSneaking ? 75.f : 118.f);
    if (FMath::FloorToInt(OldStride) != FMath::FloorToInt(Stride)) PlayStep();
    Stride = FMath::Fmod(Stride, 2.f);
    Sway = FMath::FInterpTo(Sway, Speed / Profile.WalkSpeed, Delta, 8.f);
}

void ASFVCharacter::UpdateView(float Delta, bool bZoom)
{
    Battery = FMath::Clamp(Battery + Delta * (bNightVision ? -1.f / 75.f : 1.f / 25.f), 0.f, 1.f);
    if (Battery <= 0.f && bNightVision)
    {
        ToggleNightVision();
        if (auto* PC = Cast<ASFVPlayerController>(GetController()))
            PC->ShowNotice(NSLOCTEXT("SFV", "IRBattery", "ИК-подсветка разряжена. Подождите несколько секунд."));
    }
    if (bCamcorder) RecordingTime += Delta;
    Zoom = FMath::FInterpTo(Zoom, bCamcorder && bZoom ? 1.f : 0.f, Delta, 8.f);
    const float TargetFOV = bCamcorder ? FMath::Lerp(Profile.FieldOfView * .83f, 32.f, Zoom)
        : Profile.FieldOfView + (bSprinting ? 5.f : 0.f);
    Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, TargetFOV, Delta, 12.f));
    Camera->SetPostProcessBlendWeight(FMath::FInterpTo(Camera->PostProcessBlendWeight, bNightVision ? 1.f : 0.f, Delta, 14.f));

    const float Phase = UE_PI * Stride;
    const float Breath = FMath::Sin(GetWorld()->GetTimeSeconds() * 2.3f) * (1.f - Stamina);
    const float Weight = Sway * (1.f - .55f * Zoom);
    Camera->SetRelativeLocation(FVector(0., .8f * Weight * FMath::Sin(Phase),
        BaseEyeHeight + .75f * Weight * FMath::Cos(2.f * Phase) + .9f * Breath));
}

void ASFVCharacter::PlayStep()
{
    FSFVSoundEvent Event;
    if (!Footsteps.IsEmpty()) Event.Clip = Footsteps[StepIndex++ % Footsteps.Num()];
    Event.Gain = bSneaking ? .06f : bSprinting ? .35f : .18f;
    Event.NoiseLevel = bSneaking ? 0.f : bSprinting ? 1.f : .35f;
    GetWorld()->GetSubsystem<USFVAudioSubsystem>()->Emit(Event, GetActorLocation(), this);
}

void ASFVCharacter::PlaySwitch(float ChirpHz)
{
    if (!GetWorld()->AllowAudioPlayback() || !GetWorld()->GetAudioDeviceRaw()) return;
    // Short mechanical contact followed by a pitched, damped camera confirmation.
    constexpr int32 Rate = 24000;
    TArray<int16> Samples;
    Samples.SetNumUninitialized(Rate / 6);
    FRandomStream Noise(81);
    for (int32 I = 0; I < Samples.Num(); ++I)
    {
        const float T = float(I) / Rate;
        const float Click = FMath::Exp(-T * 190.f) * (Noise.FRand() - .5f);
        const float Age = FMath::Max(T - .03f, 0.f);
        const float Chirp = FMath::Exp(-Age * 42.f) * FMath::Sin(UE_TWO_PI * Age * ChirpHz);
        Samples[I] = int16(11500.f * Click + 2050.f * Chirp);
    }
    auto* Wave = NewObject<USoundWaveProcedural>();
    Wave->SetSampleRate(Rate);
    Wave->NumChannels = 1;
    Wave->SetNumFrames(Samples.Num());
    Wave->Duration = float(Samples.Num()) / Rate;
    Wave->QueueAudio(reinterpret_cast<const uint8*>(Samples.GetData()), Samples.Num() * Samples.GetTypeSize());
    FSFVSoundEvent Event;
    Event.Clip = Wave;
    Event.bPersonal = true;
    GetWorld()->GetSubsystem<USFVAudioSubsystem>()->Emit(Event, GetActorLocation(), this);
}

#include "SFVPlayerController.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "SFVCharacter.h"
#include "Signal/SFVReceiverComponent.h"
#include "Interaction/SFVUsePoint.h"
#include "Engine/World.h"
#include "UObject/ConstructorHelpers.h"

ASFVPlayerController::ASFVPlayerController()
{
    Receiver = CreateDefaultSubobject<USFVReceiverComponent>(TEXT("Receiver"));
    static ConstructorHelpers::FObjectFinder<UInputMappingContext> Context(TEXT("/Game/SFV/Player/Input/IMC_Player"));
    static ConstructorHelpers::FObjectFinder<UInputAction> Walk(TEXT("/Game/SFV/Player/Input/IA_Move"));
    static ConstructorHelpers::FObjectFinder<UInputAction> Aim(TEXT("/Game/SFV/Player/Input/IA_Look"));
    static ConstructorHelpers::FObjectFinder<UInputAction> Light(TEXT("/Game/SFV/Player/Input/IA_Flashlight"));
    PlayerContext = Context.Object;
    MoveAction = Walk.Object;
    LookAction = Aim.Object;
    FlashlightAction = Light.Object;
}

void ASFVPlayerController::SetupInputComponent()
{
    Super::SetupInputComponent();

    auto* Input = Cast<UEnhancedInputComponent>(InputComponent);
    auto* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer());
    if (!ensure(Input && Subsystem && PlayerContext && MoveAction && LookAction && FlashlightAction))
    {
        return;
    }

    Subsystem->AddMappingContext(PlayerContext, 0);
    Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ThisClass::Move);
    Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &ThisClass::Look);
    Input->BindAction(FlashlightAction, ETriggerEvent::Started, this, &ThisClass::ToggleFlashlight);

    if (SignalContext) Subsystem->RemoveMappingContext(SignalContext);
    SignalContext = NewObject<UInputMappingContext>(this);
    const auto Bind = [this, Input](const FKey& Key, void (USFVReceiverComponent::*Method)())
    {
        auto* Action = NewObject<UInputAction>(SignalContext);
        SignalContext->MapKey(Action, Key);
        Input->BindAction(Action, ETriggerEvent::Started, Receiver.Get(), Method);
    };
    Bind(EKeys::RightMouseButton, &USFVReceiverComponent::Toggle);
    Bind(EKeys::MouseScrollUp, &USFVReceiverComponent::TuneUp);
    Bind(EKeys::MouseScrollDown, &USFVReceiverComponent::TuneDown);
    Bind(EKeys::Up, &USFVReceiverComponent::TuneUp);
    Bind(EKeys::Down, &USFVReceiverComponent::TuneDown);
    auto* Use = NewObject<UInputAction>(SignalContext);
    SignalContext->MapKey(Use, EKeys::E);
    Input->BindAction(Use, ETriggerEvent::Started, this, &ThisClass::UsePoint);
    Bind(EKeys::R, &USFVReceiverComponent::Record);
    Subsystem->AddMappingContext(SignalContext, 0);
}

void ASFVPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (auto* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
    {
        Subsystem->RemoveMappingContext(PlayerContext);
        if (SignalContext) Subsystem->RemoveMappingContext(SignalContext);
    }
    Super::EndPlay(EndPlayReason);
}

void ASFVPlayerController::Move(const FInputActionValue& Value)
{
    if (auto* ControlledCharacter = GetPawn<ASFVCharacter>())
    {
        ControlledCharacter->Move(Value.Get<FVector2D>().GetClampedToMaxSize(1.0));
    }
}

void ASFVPlayerController::Look(const FInputActionValue& Value)
{
    const FVector2D Delta = Value.Get<FVector2D>() * MouseSensitivity;
    AddYawInput(Delta.X);
    // The viewport path reports MouseY positive when the mouse moves up, while positive pitch looks up.
    AddPitchInput(-Delta.Y);
}

void ASFVPlayerController::UpdateCameraManager(float DeltaSeconds)
{
    Super::UpdateCameraManager(DeltaSeconds);
    if (!IsLocalController()) return;
    auto* Registry = GetWorld()->GetSubsystem<USFVInteractionSubsystem>();
    auto* Point = Registry ? Registry->Resolve(this) : nullptr;
    FocusedPoint = Point;
    if (auto* ControlledCharacter = GetPawn<ASFVCharacter>())
        ControlledCharacter->UpdateInspectionLight(Point && Point->bDimFlashlight, DeltaSeconds);
}

USFVUsePoint* ASFVPlayerController::GetFocusedPoint() const
{
    return FocusedPoint.Get();
}

void ASFVPlayerController::UsePoint()
{
    GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Use(this);
}

void ASFVPlayerController::ToggleFlashlight()
{
    if (auto* ControlledCharacter = GetPawn<ASFVCharacter>())
    {
        ControlledCharacter->ToggleFlashlight();
    }
}

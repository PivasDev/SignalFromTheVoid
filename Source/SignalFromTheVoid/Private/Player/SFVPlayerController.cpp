#include "SFVPlayerController.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerInput.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "SFVCharacter.h"
#include "Signal/SFVReceiverComponent.h"
#include "Interaction/SFVUsePoint.h"
#include "Save/SFVCheckpoint.h"
#include "Travel/SFVTravelSubsystem.h"
#include "Graphics/SFVGraphicsSubsystem.h"
#include "Engine/GameInstance.h"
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

    // UE's Development build also binds F5 and F9. Only disable those stock
    // commands on this controller. bDisabled is transient and never edits Input.ini.
    if (PlayerInput)
    {
        for (auto& Binding : PlayerInput->DebugExecBindings)
        {
            if (Binding.Control || Binding.Alt || Binding.Shift || Binding.Cmd) continue;
            if ((Binding.Key == EKeys::F5 && Binding.Command == TEXT("viewmode shadercomplexity"))
                || (Binding.Key == EKeys::F9 && Binding.Command == TEXT("shot showui")))
                Binding.bDisabled = true;
        }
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
    if (Receiver->SupportsWorld(GetWorld()))
    {
        Bind(EKeys::RightMouseButton, &USFVReceiverComponent::Toggle);
        Bind(EKeys::MouseScrollUp, &USFVReceiverComponent::TuneUp);
        Bind(EKeys::MouseScrollDown, &USFVReceiverComponent::TuneDown);
        Bind(EKeys::Up, &USFVReceiverComponent::TuneUp);
        Bind(EKeys::Down, &USFVReceiverComponent::TuneDown);
        Bind(EKeys::R, &USFVReceiverComponent::Record);
    }
    const auto BindPlayer = [this, Input](const FKey& Key, void (ThisClass::*Method)())
    {
        auto* Action = NewObject<UInputAction>(SignalContext);
        SignalContext->MapKey(Action, Key);
        Input->BindAction(Action, ETriggerEvent::Started, this, Method);
    };
    BindPlayer(EKeys::E, &ThisClass::UsePoint);
    BindPlayer(EKeys::C, &ThisClass::ToggleCamcorder);
    BindPlayer(EKeys::N, &ThisClass::ToggleNightVision);
    BindPlayer(EKeys::F5, &ThisClass::QuickSave);
    BindPlayer(EKeys::F9, &ThisClass::QuickLoad);
    if (GetWorld()->WorldType == EWorldType::Game)
    {
        BindPlayer(EKeys::F6, &ThisClass::PreviewGraphics);
        BindPlayer(EKeys::F7, &ThisClass::ConfirmGraphics);
        BindPlayer(EKeys::F8, &ThisClass::RevertGraphics);
    }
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
    const auto* ControlledCharacter = GetPawn<ASFVCharacter>();
    const float CameraScale = ControlledCharacter ? FMath::Lerp(1.f, .38f, ControlledCharacter->GetZoom()) : 1.f;
    const FVector2D Delta = Value.Get<FVector2D>() * MouseSensitivity * CameraScale;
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

void ASFVPlayerController::ShowNotice(const FText& Message, float Duration)
{
    Notice = Message;
    NoticeUntil = GetWorld()->GetTimeSeconds() + Duration;
}

FText ASFVPlayerController::CurrentNotice() const
{
    return GetWorld()->GetTimeSeconds() < NoticeUntil ? Notice : FText::GetEmpty();
}

void ASFVPlayerController::QuickSave()
{
    const bool bSaved = GetGameInstance()->GetSubsystem<USFVCheckpointSubsystem>()->WriteCheckpoint(QuickSlot, TEXT("Manual"));
    const FText Message = bSaved ? NSLOCTEXT("SFV", "Saved", "Контрольная точка сохранена")
        : NSLOCTEXT("SFV", "SaveFailed", "Сохранение недоступно");
    ShowNotice(Message);
}

void ASFVPlayerController::QuickLoad()
{
    auto* Travel = GetGameInstance()->GetSubsystem<USFVTravelSubsystem>();
    const bool bLoaded = Travel->ResumeCheckpoint(QuickSlot);
    if (Travel->IsTravelling()) return;
    const FText Message = bLoaded ? NSLOCTEXT("SFV", "Loaded", "Контрольная точка загружена")
        : NSLOCTEXT("SFV", "LoadFailed", "Не удалось загрузить контрольную точку");
    ShowNotice(Message);
}

void ASFVPlayerController::PreviewGraphics()
{
    auto* Graphics = GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>();
    const auto Preset = ESFVGraphicsPreset(NextProfile);
    if (!Graphics->Preview(Graphics->Preset(Preset))) return;
    const FText Names[] = {
        NSLOCTEXT("SFV", "Economy", "Экономный"),
        NSLOCTEXT("SFV", "Development", "Разработка"),
        NSLOCTEXT("SFV", "Cinematic", "Кинематограф")
    };
    ShowNotice(FText::Format(NSLOCTEXT("SFV", "Preview", "{0}   /   F6 следующий   F7 оставить   F8 вернуть   /   15 с"), Names[NextProfile]), 15.f);
    NextProfile = (NextProfile + 1) % UE_ARRAY_COUNT(Names);
}

void ASFVPlayerController::ConfirmGraphics()
{
    auto* Graphics = GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>();
    if (!Graphics->IsPreviewing()) return;
    Graphics->Confirm();
    ShowNotice(NSLOCTEXT("SFV", "Confirmed", "Профиль принят до выхода из игры"));
}

void ASFVPlayerController::RevertGraphics()
{
    auto* Graphics = GetGameInstance()->GetSubsystem<USFVGraphicsSubsystem>();
    if (!Graphics->IsPreviewing()) return;
    Graphics->Revert();
    ShowNotice(NSLOCTEXT("SFV", "Reverted", "Предыдущая графика восстановлена"));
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

void ASFVPlayerController::ToggleCamcorder()
{
    if (auto* PawnCharacter = GetPawn<ASFVCharacter>()) PawnCharacter->ToggleCamcorder();
}

void ASFVPlayerController::ToggleNightVision()
{
    if (auto* PawnCharacter = GetPawn<ASFVCharacter>()) PawnCharacter->ToggleNightVision();
}

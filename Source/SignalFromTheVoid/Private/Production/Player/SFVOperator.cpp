#include "SFVOperator.h"

#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerInput.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "Production/Interaction/SFVControl.h"
#include "Production/Save/SFVRunSave.h"
#include "Production/SFVProductionMode.h"

#define LOCTEXT_NAMESPACE "SFVOperator"

void ASFVOperator::SetupInputComponent()
{
    Super::SetupInputComponent();
    auto* Input = Cast<UEnhancedInputComponent>(InputComponent);
    auto* InputSubsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer());
    if (!ensure(Input && InputSubsystem && PlayerInput)) return;
    for (auto& Binding : PlayerInput->DebugExecBindings)
    {
        if (Binding.Control || Binding.Alt || Binding.Shift || Binding.Cmd) continue;
        if ((Binding.Key == EKeys::F5 && Binding.Command == TEXT("viewmode shadercomplexity"))
            || (Binding.Key == EKeys::F9 && Binding.Command == TEXT("shot showui")))
            Binding.bDisabled = true;
    }

    if (Commands) InputSubsystem->RemoveMappingContext(Commands);
    Commands = NewObject<UInputMappingContext>(this);
    const auto Bind = [this, Input](FKey Key, void (ThisClass::*Method)())
    {
        auto* Action = NewObject<UInputAction>(Commands);
        Commands->MapKey(Action, Key);
        Input->BindAction(Action, ETriggerEvent::Started, this, Method);
        return Action;
    };
    auto* Use = Bind(EKeys::E, &ThisClass::BeginUse);
    Input->BindAction(Use, ETriggerEvent::Completed, this, &ThisClass::CancelUse);
    Input->BindAction(Use, ETriggerEvent::Canceled, this, &ThisClass::CancelUse);
    Bind(EKeys::F5, &ThisClass::Save);
    Bind(EKeys::F9, &ThisClass::Load);
    Bind(EKeys::P, &ThisClass::TogglePause)->bTriggerWhenPaused = true;
    InputSubsystem->AddMappingContext(Commands, 1);
}

void ASFVOperator::EndPlay(const EEndPlayReason::Type Reason)
{
    CancelUse();
    if (auto* Local = GetLocalPlayer())
        if (auto* Input = Local->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
            if (Commands) Input->RemoveMappingContext(Commands);
    Super::EndPlay(Reason);
}

bool ASFVOperator::CanAct() const
{
    auto* Run = GetWorld()->GetGameState<ASFVRunState>();
    return Run && Run->Phase == ESFVRunPhase::Playing && GetPawn() && !UGameplayStatics::IsGamePaused(this);
}

ASFVControl* ASFVOperator::Target()
{
    auto* Point = GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(this);
    auto* Control = Point ? Cast<ASFVControl>(Point->GetOwner()) : nullptr;
    return Control && Control->Point == Point ? Control : nullptr;
}

void ASFVOperator::BeginUse()
{
    if (!CanAct()) return;
    auto* Control = Target();
    if (!Control || !Control->IsAvailable()) return;
    if (Control->HoldSeconds <= 0.f)
    {
        Control->Commit(this);
        return;
    }
    HeldSince = GetWorld()->GetTimeSeconds();
    Holding = Control;
}

void ASFVOperator::CancelUse()
{
    Holding.Reset();
}

void ASFVOperator::UpdateCameraManager(float DeltaSeconds)
{
    Super::UpdateCameraManager(DeltaSeconds);
    Focus = CanAct() ? Target() : nullptr;
    if (auto* Control = Holding.Get())
    {
        if (Focus.Get() != Control || !Control->IsAvailable()) CancelUse();
        else if (HoldFraction() >= 1.f)
        {
            CancelUse();
            Control->Commit(this);
        }
    }
}

float ASFVOperator::HoldFraction() const
{
    const auto* Control = Holding.Get();
    return Control ? FMath::Clamp(float(GetWorld()->GetTimeSeconds() - HeldSince)
        / FMath::Max(Control->HoldSeconds, .001f), 0.f, 1.f) : 0.f;
}

FText ASFVOperator::Prompt() const
{
    const auto* Control = Focus.Get();
    if (!Control) return FText::GetEmpty();
    if (!Control->IsAvailable()) return Control->Hint();
    return FText::Format(Control->HoldSeconds > 0.f
        ? LOCTEXT("Hold", "Удерживайте E    {0}") : LOCTEXT("Use", "E    {0}"), Control->Hint());
}

void ASFVOperator::TogglePause()
{
    auto* Run = GetWorld()->GetGameState<ASFVRunState>();
    if (!Run || Run->Phase == ESFVRunPhase::Starting) return;
    CancelUse();
    SetPause(!UGameplayStatics::IsGamePaused(this));
    Run->Phase = UGameplayStatics::IsGamePaused(this) ? ESFVRunPhase::Paused : ESFVRunPhase::Playing;
}

void ASFVOperator::Notify(const FText& Text)
{
    Feedback = Text;
    NoticeUntil = GetWorld()->GetTimeSeconds() + 2.5;
}

FText ASFVOperator::Notice() const
{
    return GetWorld()->GetTimeSeconds() < NoticeUntil ? Feedback : FText::GetEmpty();
}

void ASFVOperator::Save()
{
    if (!CanAct()) return;
    const bool bSaved = !Holding.IsValid() && GetGameInstance()->GetSubsystem<USFVRunSaves>()->Write(TEXT("Quick"));
    Notify(bSaved ? LOCTEXT("Saved", "Контрольная точка записана")
        : LOCTEXT("SaveDenied", "Запись недоступна. Встаньте на пол и завершите действие."));
}

void ASFVOperator::Load()
{
    if (!CanAct()) return;
    CancelUse();
    const bool bLoaded = GetGameInstance()->GetSubsystem<USFVRunSaves>()->Read(TEXT("Quick"));
    Notify(bLoaded ? LOCTEXT("Loaded", "Контрольная точка восстановлена")
        : LOCTEXT("LoadDenied", "Нет доступной контрольной точки"));
}

#undef LOCTEXT_NAMESPACE

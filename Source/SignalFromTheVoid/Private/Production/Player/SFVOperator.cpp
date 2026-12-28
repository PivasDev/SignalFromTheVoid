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
#include "Interaction/SFVUsePoint.h"
#include "Production/Interaction/SFVAction.h"
#include "Production/Save/SFVRunSave.h"
#include "Production/SFVProductionMode.h"

#define LOCTEXT_NAMESPACE "SFVOperator"

namespace
{
    ISFVAction* ActionOwner(const USFVUsePoint* Point)
    {
        return IsValid(Point) ? Cast<ISFVAction>(Point->GetOwner()) : nullptr;
    }
}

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

void ASFVOperator::FlushPressedKeys()
{
    // Enhanced Input evaluates the release later. Stop the timed action before
    // another camera update can commit it in the frame that loses focus.
    CancelUse();
    Super::FlushPressedKeys();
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

USFVUsePoint* ASFVOperator::Target()
{
    return GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(this);
}

void ASFVOperator::BeginUse()
{
    if (!CanAct()) return;
    auto* Point = Target();
    auto* Action = ActionOwner(Point);
    if (!Action || !Action->IsActionAvailable(Point)) return;
    if (Action->ActionHoldSeconds(Point) <= 0.f)
    {
        Action->PerformAction(Point, this);
        return;
    }
    HeldSince = GetWorld()->GetTimeSeconds();
    Holding = Point;
}

void ASFVOperator::CancelUse()
{
    Holding.Reset();
}

void ASFVOperator::UpdateCameraManager(float DeltaSeconds)
{
    Super::UpdateCameraManager(DeltaSeconds);
    Focus = CanAct() ? Target() : nullptr;
    if (auto* Point = Holding.Get())
    {
        auto* Action = ActionOwner(Point);
        if (Focus.Get() != Point || !Action || !Action->IsActionAvailable(Point)) CancelUse();
        else if (HoldFraction() >= 1.f)
        {
            CancelUse();
            Action->PerformAction(Point, this);
        }
    }
}

float ASFVOperator::HoldFraction() const
{
    const auto* Point = Holding.Get();
    const auto* Action = ActionOwner(Point);
    return Action ? FMath::Clamp(float(GetWorld()->GetTimeSeconds() - HeldSince)
        / FMath::Max(Action->ActionHoldSeconds(Point), .001f), 0.f, 1.f) : 0.f;
}

FText ASFVOperator::Prompt() const
{
    const auto* Point = Focus.Get();
    const auto* Action = ActionOwner(Point);
    if (!Action) return FText::GetEmpty();
    const FText Hint = Action->ActionHint(Point);
    if (!Action->IsActionAvailable(Point)) return Hint;
    return FText::Format(Action->ActionHoldSeconds(Point) > 0.f
        ? LOCTEXT("Hold", "Удерживайте E    {0}") : LOCTEXT("Use", "E    {0}"), Hint);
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
    const bool bSaved = GetGameInstance()->GetSubsystem<USFVRunSaves>()->Write(TEXT("Quick"));
    Notify(bSaved ? LOCTEXT("Saved", "Контрольная точка записана")
        : LOCTEXT("SaveDenied", "Запись недоступна. Встаньте на пол и дождитесь завершения действия."));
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

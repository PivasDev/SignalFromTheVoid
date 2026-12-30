#include "SFVChapterLine.h"

#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "SFVChapterLine"

ASFVChapterLine::ASFVChapterLine()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
}

void ASFVChapterLine::Setup()
{
    Selector = NewObject<USFVUsePoint>(this, TEXT("Selector"));
    Selector->SetupAttachment(GetRootComponent());
    Selector->SetRelativeLocation({0,0,-38});
    Selector->Reach = Point->Reach;
    Selector->MinCosine = Point->MinCosine;
    Selector->bEnabled = false;
    Selector->RegisterComponent();
}

void ASFVChapterLine::BeginPlay()
{
    OnChanged.AddDynamic(this, &ThisClass::OnRestoredLine);
    Super::BeginPlay();
}

void ASFVChapterLine::OnRestoredLine(bool bActive, bool bRestoring)
{
    if (!bRestoring) return;
    Route = ESFVLineRoute::Desk;
    Change(ESFVLinePhase::Unplugged, ESFVLineResult::None, true);
}

void ASFVChapterLine::Change(ESFVLinePhase NewPhase, ESFVLineResult NewResult, bool bRestoring)
{
    Phase = NewPhase;
    Result = NewResult;
    if (Phase == ESFVLinePhase::Unplugged) Caller.Reset();
    if (Selector) Selector->bEnabled = Phase != ESFVLinePhase::Unplugged;
    SetActorTickEnabled(Phase != ESFVLinePhase::Unplugged);
    OnLineChanged.Broadcast(Phase, Route, Result, bRestoring);
}

void ASFVChapterLine::SetPowered(bool bValue, bool bRestoring)
{
    bPowered = bValue;
    if (bPowered && Result == ESFVLineResult::NoPower) Result = ESFVLineResult::None;
    if (!bPowered && Phase != ESFVLinePhase::Unplugged)
        Change(ESFVLinePhase::Unplugged, bRestoring ? ESFVLineResult::None : ESFVLineResult::NoPower, bRestoring);
}

bool ASFVChapterLine::IsActionAvailable(const USFVUsePoint* Target) const
{
    if (!Target || !bPowered || !IsAvailable()) return false;
    if (Target == Selector) return Phase != ESFVLinePhase::Unplugged;
    return Target == Point && Phase != ESFVLinePhase::Sending;
}

float ASFVChapterLine::ActionHoldSeconds(const USFVUsePoint* Target) const
{
    // Transmission is the only step the complex can hear, so it takes a deliberate hold.
    return Target == Point && Phase == ESFVLinePhase::Ready ? .65f : 0.f;
}

FText ASFVChapterLine::ActionHint(const USFVUsePoint* Target) const
{
    if (IsActive()) return LOCTEXT("Done", "Вызов ушёл на динамик 17");
    if (!IsAvailable()) return LockedPrompt;
    if (!bPowered) return LOCTEXT("Dead", "Гнездо обесточено. Связь (6) включается на щите 06");
    if (Target == Selector)
    {
        if (Phase == ESFVLinePhase::Sending) return LOCTEXT("Pull", "Выдернуть штекер, отменить вызов");
        return Route == ESFVLineRoute::Desk ? LOCTEXT("ToSpeaker", "Переключить на линию 17, динамик в коридоре")
            : LOCTEXT("ToDesk", "Переключить на линию 10, пост дежурного");
    }
    if (Phase == ESFVLinePhase::Sending) return LOCTEXT("Wait", "Вызов идёт");
    if (Phase == ESFVLinePhase::Unplugged) return Point->Prompt;
    return Route == ESFVLineRoute::Desk ? LOCTEXT("SendDesk", "Вызвать линию 10")
        : LOCTEXT("SendSpeaker", "Вызвать линию 17");
}

FText ASFVChapterLine::Status() const
{
    if (Phase == ESFVLinePhase::Sending)
        return Route == ESFVLineRoute::Desk ? LOCTEXT("SendingDesk", "D-17 LINE 10   /   Вызов идёт. Нижняя кнопка отключает прибор")
            : LOCTEXT("SendingSpeaker", "D-17 LINE 17   /   Вызов идёт. Нижняя кнопка отключает прибор");
    if (Phase == ESFVLinePhase::Ready)
        return Route == ESFVLineRoute::Desk
            ? LOCTEXT("ReadyDesk", "D-17 LINE 10, пост дежурного   /   Передачу заметит контроль. Линия меняется ниже")
            : LOCTEXT("ReadySpeaker", "D-17 LINE 17, динамик в коридоре   /   Передачу заметит контроль. Линия меняется ниже");
    switch (Result)
    {
    case ESFVLineResult::WrongRoute:
        return LOCTEXT("Wrong", "Вызов прозвучал на посту, дежурный остался   /   Подключитесь снова или покажите корешок на A");
    case ESFVLineResult::Cancelled:
        return LOCTEXT("Cancelled", "D-17 отключён, вызов не дошёл   /   Подключитесь снова или покажите корешок на A");
    default: return FText::GetEmpty();
    }
}

bool ASFVChapterLine::PerformAction(USFVUsePoint* Target, APlayerController* User)
{
    if (!IsActionAvailable(Target) || GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(User) != Target)
        return false;
    if (Target == Selector)
    {
        if (Phase == ESFVLinePhase::Sending) Change(ESFVLinePhase::Unplugged, ESFVLineResult::Cancelled);
        else
        {
            Route = Route == ESFVLineRoute::Desk ? ESFVLineRoute::Speaker : ESFVLineRoute::Desk;
            Change(ESFVLinePhase::Ready, ESFVLineResult::None);
        }
    }
    else if (Phase == ESFVLinePhase::Unplugged)
    {
        Caller = User;
        Route = ESFVLineRoute::Desk;
        Change(ESFVLinePhase::Ready, ESFVLineResult::None);
    }
    else
    {
        Remaining = SendSeconds;
        Change(ESFVLinePhase::Sending, ESFVLineResult::None);
    }
    if (IsValid(this) && IsValid(Target)) Target->OnUsed.Broadcast(Target, User);
    return true;
}

void ASFVChapterLine::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Phase == ESFVLinePhase::Unplugged) return;
    const APawn* Pawn = Caller.IsValid() ? Caller->GetPawn() : nullptr;
    // The other admission can be granted while the plug is still in.
    if (!Pawn || !IsAvailable() || FVector::Dist(Pawn->GetActorLocation(), Point->GetComponentLocation()) > CableLength)
    {
        Change(ESFVLinePhase::Unplugged, IsAvailable() ? ESFVLineResult::Cancelled : ESFVLineResult::None);
        return;
    }
    if (Phase != ESFVLinePhase::Sending) return;
    Remaining -= DeltaSeconds;
    if (Remaining <= 0.f) Deliver();
}

void ASFVChapterLine::Deliver()
{
    const bool bDiverted = Route == ESFVLineRoute::Speaker;
    Change(ESFVLinePhase::Unplugged, bDiverted ? ESFVLineResult::None : ESFVLineResult::WrongRoute);
    if (bDiverted && IsValid(this)) Activate();
}

#undef LOCTEXT_NAMESPACE

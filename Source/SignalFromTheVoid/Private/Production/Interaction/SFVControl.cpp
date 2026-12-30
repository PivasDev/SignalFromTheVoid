#include "SFVControl.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

#define LOCTEXT_NAMESPACE "SFVControl"

namespace SFVControl
{
    const FName Active(TEXT("Active"));
}

USFVControlState::USFVControlState()
{
    State.Values.Add(SFVControl::Active, 0);
}

bool USFVControlState::CanApply(const FSFVStateRecord& Record) const
{
    const auto* Value = Record.Values.Find(SFVControl::Active);
    return Record.Values.Num() == 1 && Value && (*Value == 0 || *Value == 1);
}

ASFVControl::ASFVControl(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer)
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Mount")));
    Point = CreateDefaultSubobject<USFVUsePoint>(TEXT("Point"));
    Point->SetupAttachment(GetRootComponent());
    Point->Reach = 200.f;
    Point->MinCosine = .97f;
    Point->Prompt = LOCTEXT("Use", "Включить");
    ReversePrompt = LOCTEXT("Reverse", "Выключить");
    LockedPrompt = LOCTEXT("Locked", "Нет доступа");
    Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
    Body->SetupAttachment(GetRootComponent());
    Body->SetMobility(EComponentMobility::Movable);
    State = CreateDefaultSubobject<USFVControlState>(TEXT("State"));
}

void ASFVControl::BeginPlay()
{
    Super::BeginPlay();
    Rest = Body->GetRelativeTransform();
    State->OnRestored.AddDynamic(this, &ThisClass::RestoreVisuals);
    Refresh(true);
}

bool ASFVControl::IsActive() const
{
    return State->State.Values.FindRef(SFVControl::Active) != 0;
}

bool ASFVControl::IsAvailable() const
{
    if (!Point->bEnabled || State->PersistentId.IsNone() || !State->CanApply(State->State)
        || (bOneShot && IsActive()) || !GetGameInstance()) return false;
    const auto* Facts = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    for (const FName Key : Event.RequiresAll)
        if (!Facts->Has(Key)) return false;
    for (const FName Key : Event.Excludes)
        if (Facts->Has(Key)) return false;
    return true;
}

FText ASFVControl::Hint() const
{
    if (bOneShot && IsActive()) return LOCTEXT("Done", "Выполнено");
    if (!IsAvailable()) return LockedPrompt;
    return IsActive() ? ReversePrompt : Point->Prompt;
}

bool ASFVControl::PerformAction(USFVUsePoint* Target, APlayerController* User)
{
    if (!IsActionAvailable(Target) || GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(User) != Point)
        return false;

    if (!IsActive())
    {
        if (!Activate()) return false;
    }
    else
    {
        State->State.Values.FindChecked(SFVControl::Active) = 0;
        Refresh(false);
    }
    // A listener can unload or destroy the actor during either notification.
    if (IsValid(this) && IsValid(Point)) Point->OnUsed.Broadcast(Point, User);
    return true;
}

bool ASFVControl::Activate()
{
    if (IsActive() || !IsAvailable()) return false;
    State->State.Values.FindChecked(SFVControl::Active) = 1;
    auto* Facts = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    if (!Event.Id.IsNone() && !Facts->Has(Event.Id) && !Facts->TryPublish(Event))
    {
        State->State.Values.FindChecked(SFVControl::Active) = 0;
        return false;
    }
    if (IsValid(this)) Refresh(false);
    return true;
}

void ASFVControl::RestoreVisuals()
{
    Refresh(true);
}

void ASFVControl::Refresh(bool bRestoring)
{
    FTransform Pose = Rest;
    if (IsActive())
    {
        Pose.AddToTranslation(ActiveOffset);
        Pose.SetRotation(ActiveRotation.Quaternion() * Rest.GetRotation());
    }
    Body->SetRelativeTransform(Pose);
    OnChanged.Broadcast(IsActive(), bRestoring);
}

#undef LOCTEXT_NAMESPACE

#include "SFVChapterPickup.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

#define LOCTEXT_NAMESPACE "SFVChapterPickup"

bool USFVChapterItemState::CanApply(const FSFVStateRecord& Record) const
{
    const auto* Source = Cast<ASFVChapterPickup>(GetOwner());
    const auto& V = Record.Values;
    const int32* Active = V.Find(TEXT("Active"));
    return Source && V.Num() == 4 && Active && (*Active == 0 || *Active == 1)
        && V.FindRef(TEXT("Kind"), -1) == static_cast<int32>(Source->Item)
        && V.FindRef(TEXT("Serial"), -1) == Source->GetSerial()
        && V.FindRef(TEXT("Chip"), -1) == (Source->IsChipped() ? 1 : 0);
}

ASFVChapterPickup::ASFVChapterPickup(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer.SetDefaultSubobjectClass<USFVChapterItemState>(TEXT("State")))
{
    bOneShot = true;
}

void ASFVChapterPickup::Configure(ESFVChapterItem Kind)
{
    Item = Kind;
    auto& V = State->State.Values;
    V.Add(TEXT("Kind"), static_cast<int32>(Item));
    V.Add(TEXT("Serial"), GetSerial());
    V.Add(TEXT("Chip"), IsChipped() ? 1 : 0);
}

void ASFVChapterPickup::BeginPlay()
{
    Configure(Item);
    OnChanged.AddDynamic(this, &ThisClass::PresentItem);
    Super::BeginPlay();
}

int32 ASFVChapterPickup::GetSerial() const
{
    return Item == ESFVChapterItem::Decoder ? 17 : PassNumber;
}

void ASFVChapterPickup::PresentItem(bool bActive, bool bRestoring)
{
    // The printer has a permanent button, the reader and cradle release the visible prop.
    if (Item != ESFVChapterItem::Receipt) Body->SetVisibility(!bActive, true);
    OnItemChanged.Broadcast(Item, GetSerial(), bActive, bRestoring);
}

bool ASFVChapterIntercom::IsActionAvailable(const USFVUsePoint* Target) const
{
    return IsActive() ? Target == Point && Point->bEnabled : Super::IsActionAvailable(Target);
}

FText ASFVChapterIntercom::ActionHint(const USFVUsePoint* Target) const
{
    return IsActive() && Target == Point ? LOCTEXT("Replay", "Повторить ответ по заявке 214") : Super::ActionHint(Target);
}

bool ASFVChapterIntercom::PerformAction(USFVUsePoint* Target, APlayerController* User)
{
    if (!IsActive()) return Super::PerformAction(Target, User);
    if (!IsActionAvailable(Target) || GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(User) != Point)
        return false;
    Point->OnUsed.Broadcast(Point, User);
    return true;
}

#undef LOCTEXT_NAMESPACE

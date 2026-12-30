#include "SFVChapterTray.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "SFVChapterMode.h"

#define LOCTEXT_NAMESPACE "SFVChapterTray"

bool ASFVChapterTray::IsActionAvailable(const USFVUsePoint* Target) const
{
    if (!IsActive()) return Super::IsActionAvailable(Target);
    if (!GetGameInstance() || Target != Point || !Point->bEnabled) return false;
    const auto* Story = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    return Story->Has(SFVChapter::Reader) && !Story->Has(SFVChapter::Duplicate);
}

FText ASFVChapterTray::ActionHint(const USFVUsePoint* Target) const
{
    if (!IsActive()) return Super::ActionHint(Target);
    const auto* Story = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    if (Story->Has(SFVChapter::Duplicate)) return LOCTEXT("Seen", "За стеклом второй пропуск, без скола");
    if (Story->Has(SFVChapter::Reader)) return LOCTEXT("Compare", "Сравнить пропуск за стеклом со своим");
    return LOCTEXT("Sealed", "Пломба цела. Ячейка пуста");
}

bool ASFVChapterTray::PerformAction(USFVUsePoint* Target, APlayerController* User)
{
    if (!IsActive()) return Super::PerformAction(Target, User);
    if (!IsActionAvailable(Target) || GetWorld()->GetSubsystem<USFVInteractionSubsystem>()->Resolve(User) != Point)
        return false;
    FSFVNarrativeEvent Observation;
    Observation.Id = SFVChapter::Duplicate;
    Observation.RequiresAll = {SFVChapter::ReturnBox, SFVChapter::Reader};
    if (!GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()->TryPublish(Observation)) return false;
    if (IsValid(this) && IsValid(Point)) Point->OnUsed.Broadcast(Point, User);
    return true;
}

#undef LOCTEXT_NAMESPACE

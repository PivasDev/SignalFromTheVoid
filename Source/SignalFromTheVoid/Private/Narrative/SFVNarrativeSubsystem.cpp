#include "SFVNarrativeSubsystem.h"

bool USFVNarrativeSubsystem::TryPublish(const FSFVNarrativeEvent& Event)
{
    if (Event.Id.IsNone() || Has(Event.Id)) return false;
    for (const FName Key : Event.RequiresAll)
        if (!Has(Key)) return false;
    for (const FName Key : Event.Excludes)
        if (Has(Key)) return false;
    Facts.Add(Event.Id);
    OnEvent.Broadcast(Event.Id, Event.Caption);
    return true;
}

void USFVNarrativeSubsystem::Restore(const TArray<FName>& SavedFacts)
{
    Facts.Reset();
    for (const FName Id : SavedFacts)
        if (!Id.IsNone()) Facts.Add(Id);
}

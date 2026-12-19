#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SFVNarrativeSubsystem.generated.h"

USTRUCT(BlueprintType)
struct FSFVNarrativeEvent
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Narrative")
    FName Id;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Narrative")
    TArray<FName> RequiresAll;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Narrative")
    TArray<FName> Excludes;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Narrative")
    FText Caption;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FSFVOnStoryEvent, FName, Id, const FText&, Caption);

// Facts survive map loads, but not a new game instance. Apply state before notifying listeners.
UCLASS()
class USFVNarrativeSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintPure, Category="SFV|Narrative")
    bool Has(FName Id) const { return Facts.Contains(Id); }

    UFUNCTION(BlueprintCallable, Category="SFV|Narrative")
    bool TryPublish(const FSFVNarrativeEvent& Event);

    UPROPERTY(BlueprintAssignable, Category="SFV|Narrative")
    FSFVOnStoryEvent OnEvent;

    TArray<FName> Snapshot() const { return Facts.Array(); }
    void Restore(const TArray<FName>& SavedFacts);

private:
    TSet<FName> Facts;
};

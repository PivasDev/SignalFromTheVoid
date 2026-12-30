#pragma once

#include "CoreMinimal.h"
#include "Production/Interaction/SFVControl.h"
#include "SFVChapterPickup.generated.h"

UENUM(BlueprintType)
enum class ESFVChapterItem : uint8 { Pass, Decoder, Receipt };

UCLASS()
class USFVChapterItemState : public USFVControlState
{
    GENERATED_BODY()

public:
    virtual bool CanApply(const FSFVStateRecord& Record) const override;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FSFVItemChanged, ESFVChapterItem, Item, int32, Serial,
    bool, bCarried, bool, bRestoring);

// The fixed source owns the only copy of the item. Its Active bit means "in the technician's possession".
UCLASS()
class ASFVChapterPickup : public ASFVControl
{
    GENERATED_BODY()

public:
    ASFVChapterPickup(const FObjectInitializer& ObjectInitializer);
    virtual void BeginPlay() override;
    void Configure(ESFVChapterItem Kind);
    static constexpr int32 PassNumber = 471;

    UFUNCTION(BlueprintPure, Category="SFV|Item")
    int32 GetSerial() const;

    UFUNCTION(BlueprintPure, Category="SFV|Item")
    bool IsCarried() const { return IsActive(); }

    UFUNCTION(BlueprintPure, Category="SFV|Item")
    bool IsChipped() const { return Item == ESFVChapterItem::Pass; }

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="SFV|Item")
    ESFVChapterItem Item = ESFVChapterItem::Pass;

    UPROPERTY(BlueprintAssignable, Category="SFV|Item")
    FSFVItemChanged OnItemChanged;

private:
    UFUNCTION()
    void PresentItem(bool bActive, bool bRestoring);
};

// Replaying a recorded response is separate from accepting the work order.
UCLASS()
class ASFVChapterIntercom : public ASFVControl
{
    GENERATED_BODY()

public:
    virtual bool IsActionAvailable(const USFVUsePoint* Target) const override;
    virtual FText ActionHint(const USFVUsePoint* Target) const override;
    virtual bool PerformAction(USFVUsePoint* Target, APlayerController* User) override;
};

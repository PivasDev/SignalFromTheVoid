#pragma once

#include "CoreMinimal.h"
#include "Production/Interaction/SFVControl.h"
#include "SFVChapterLine.generated.h"

class UStaticMeshComponent;

UENUM(BlueprintType)
enum class ESFVLinePhase : uint8 { Unplugged, Ready, Sending };

UENUM(BlueprintType)
enum class ESFVLineRoute : uint8 { Desk, Speaker };

// Why the last session ended without a diversion. Shown until the next attempt.
UENUM(BlueprintType)
enum class ESFVLineResult : uint8 { None, WrongRoute, Cancelled, NoPower };

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FSFVLineChanged, ESFVLinePhase, Phase, ESFVLineRoute, Route,
    ESFVLineResult, Result, bool, bRestoring);

// The one service socket. A connection is transient: only the finished diversion is persistent,
// so Quick never resumes a half-sent call and the record keeps the layout of a plain control.
UCLASS()
class ASFVChapterLine : public ASFVControl
{
    GENERATED_BODY()

public:
    ASFVChapterLine();
    void Setup();
    void SetPowered(bool bValue, bool bRestoring);
    virtual void Tick(float DeltaSeconds) override;
    virtual bool IsActionAvailable(const USFVUsePoint* Target) const override;
    virtual FText ActionHint(const USFVUsePoint* Target) const override;
    virtual float ActionHoldSeconds(const USFVUsePoint* Target) const override;
    virtual bool PerformAction(USFVUsePoint* Target, APlayerController* User) override;

    // What the device display says while the line matters. Empty when there is nothing to add.
    FText Status() const;

    UFUNCTION(BlueprintPure, Category="SFV|Line")
    ESFVLinePhase GetPhase() const { return Phase; }

    UFUNCTION(BlueprintPure, Category="SFV|Line")
    ESFVLineRoute GetRoute() const { return Route; }

    UFUNCTION(BlueprintPure, Category="SFV|Line")
    ESFVLineResult GetResult() const { return Result; }

    UPROPERTY(BlueprintAssignable, Category="SFV|Line")
    FSFVLineChanged OnLineChanged;

    // Selects the route while connected and pulls the plug while a call is going out.
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Transient, Category="SFV|Line")
    TObjectPtr<USFVUsePoint> Selector;

    static constexpr float SendSeconds = 2.5f;
    static constexpr float CableLength = 260.f;

protected:
    virtual void BeginPlay() override;

private:
    UFUNCTION()
    void OnRestoredLine(bool bActive, bool bRestoring);

    void Change(ESFVLinePhase NewPhase, ESFVLineResult NewResult, bool bRestoring = false);
    void Deliver();

    TWeakObjectPtr<APlayerController> Caller;
    ESFVLinePhase Phase = ESFVLinePhase::Unplugged;
    ESFVLineRoute Route = ESFVLineRoute::Desk;
    ESFVLineResult Result = ESFVLineResult::None;
    float Remaining = 0.f;
    bool bPowered = false;
};

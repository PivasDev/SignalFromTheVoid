#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "SFVOperator.generated.h"

class USFVUsePoint;
class UInputMappingContext;

UCLASS()
class ASFVOperator : public APlayerController
{
    GENERATED_BODY()

public:
    virtual void SetupInputComponent() override;
    virtual void FlushPressedKeys() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void UpdateCameraManager(float DeltaSeconds) override;

    FText Prompt() const;
    FText Notice() const;
    float HoldFraction() const;
    bool IsHoldingUse() const { return Holding.IsValid(); }
    void CancelUse();

private:
    UPROPERTY(Transient)
    TObjectPtr<UInputMappingContext> Commands;

    TWeakObjectPtr<USFVUsePoint> Focus;
    TWeakObjectPtr<USFVUsePoint> Holding;
    double HeldSince = 0.;
    double NoticeUntil = 0.;
    FText Feedback;

    bool CanAct() const;
    USFVUsePoint* Target();
    void BeginUse();
    void TogglePause();
    void Save();
    void Load();
    void Notify(const FText& Text);
};

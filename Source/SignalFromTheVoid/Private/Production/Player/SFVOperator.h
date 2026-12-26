#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "SFVOperator.generated.h"

class ASFVControl;
class UInputMappingContext;

UCLASS()
class ASFVOperator : public APlayerController
{
    GENERATED_BODY()

public:
    virtual void SetupInputComponent() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void UpdateCameraManager(float DeltaSeconds) override;

    FText Prompt() const;
    FText Notice() const;
    float HoldFraction() const;

private:
    UPROPERTY(Transient)
    TObjectPtr<UInputMappingContext> Commands;

    TWeakObjectPtr<ASFVControl> Focus;
    TWeakObjectPtr<ASFVControl> Holding;
    double HeldSince = 0.;
    double NoticeUntil = 0.;
    FText Feedback;

    bool CanAct() const;
    ASFVControl* Target();
    void BeginUse();
    void CancelUse();
    void TogglePause();
    void Save();
    void Load();
    void Notify(const FText& Text);
};

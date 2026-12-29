#pragma once

#include "CoreMinimal.h"
#include "Production/SFVProductionMode.h"
#include "Production/UI/SFVProductionHUD.h"
#include "SFVChapterMode.generated.h"

class APlayerStart;
class ASFVControl;
class UMaterialInterface;
class UStaticMesh;

namespace SFVChapter
{
    inline const FName Lift(TEXT("Ch01.Lift.Doors"));
    inline const FName Latch(TEXT("Ch01.Reception.Latch"));
    inline const FName Dock(TEXT("Ch01.Security.Dock"));
}

// An isolated, generated Entry fixture. Never use as the mode of the authored L_Descent map.
UCLASS()
class ASFVChapterMode : public ASFVProductionMode
{
    GENERATED_BODY()

public:
    ASFVChapterMode();
    virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

    ASFVControl* FindControl(FName Id) const;
    FText Objective() const;

private:
    UPROPERTY()
    TObjectPtr<UStaticMesh> Cube;

    UPROPERTY()
    TObjectPtr<UMaterialInterface> Surface;

    UPROPERTY(Transient)
    TObjectPtr<APlayerStart> Entrance;

    UPROPERTY(Transient)
    TMap<FName, TObjectPtr<ASFVControl>> Controls;
};

UCLASS()
class ASFVChapterHUD : public ASFVProductionHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
};

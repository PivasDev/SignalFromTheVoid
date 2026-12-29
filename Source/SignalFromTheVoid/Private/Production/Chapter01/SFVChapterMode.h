#pragma once

#include "CoreMinimal.h"
#include "Production/SFVProductionMode.h"
#include "Production/UI/SFVProductionHUD.h"
#include "SFVChapterMode.generated.h"

class APlayerStart;
class ASFVControl;
class ASFVDoor;
class ASFVPowerPanel;
class UPointLightComponent;
class UMaterialInterface;
class UStaticMesh;

namespace SFVChapter
{
    inline const FName Lift(TEXT("Ch01.Lift.Doors"));
    inline const FName Latch(TEXT("Ch01.Reception.Latch"));
    inline const FName Dock(TEXT("Ch01.Security.Dock"));
    inline const FName ReturnBox(TEXT("Ch01.Security.ReturnBox"));
    inline const FName Lamp(TEXT("Ch01.Security.Lamp"));
    inline const FName CCTV(TEXT("Ch01.Security.CCTV"));
    inline const FName Transit(TEXT("Ch01.Transit.Gate"));
    inline const FName Speaker(TEXT("Ch01.Transit.Speaker"));
    inline const FName Feeder(TEXT("Ch01.Power.Feeder"));
    inline const FName Reader(TEXT("Ch01.Comms.Reader"));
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

    UPROPERTY(Transient)
    TObjectPtr<ASFVDoor> Corridor;

    UPROPERTY(Transient)
    TObjectPtr<ASFVPowerPanel> Panel;

private:
    UFUNCTION()
    void RefreshControl(bool bActive, bool bRestoring);

    UFUNCTION()
    void RefreshPower(bool bRestoring);

    UPROPERTY(Transient)
    TArray<TObjectPtr<UStaticMeshComponent>> Switches;

    UPROPERTY(Transient)
    TObjectPtr<UPointLightComponent> PostLight;

    UPROPERTY(Transient)
    TObjectPtr<UPointLightComponent> WorkLight;

    UPROPERTY(Transient)
    TObjectPtr<UPointLightComponent> CommsLight;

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

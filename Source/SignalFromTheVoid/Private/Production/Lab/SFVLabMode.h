#pragma once

#include "CoreMinimal.h"
#include "Production/SFVProductionMode.h"
#include "Production/UI/SFVProductionHUD.h"
#include "SFVLabMode.generated.h"

class APlayerStart;
class ASFVDoor;
class ASFVPowerPanel;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class ASFVLabMode : public ASFVProductionMode
{
    GENERATED_BODY()

public:
    ASFVLabMode();
    virtual void UpgradeCheckpoint(USFVRunSave& Save) const override;
    virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

    UPROPERTY(Transient)
    TObjectPtr<ASFVPowerPanel> Panel;

    UPROPERTY(Transient)
    TObjectPtr<ASFVDoor> Door;

private:
    UFUNCTION()
    void RefreshPower(bool bRestoring);

    UPROPERTY(Transient)
    TArray<TObjectPtr<UStaticMeshComponent>> Switches;

    UPROPERTY(Transient)
    TArray<TObjectPtr<UStaticMeshComponent>> Indicators;

    UPROPERTY(Transient)
    TObjectPtr<UPointLightComponent> RouteLamp;

    UPROPERTY(Transient)
    TObjectPtr<UPointLightComponent> CommsLamp;

    UPROPERTY()
    TObjectPtr<UStaticMesh> Cube;

    UPROPERTY()
    TObjectPtr<UMaterialInterface> Surface;

    UPROPERTY(Transient)
    TObjectPtr<APlayerStart> Entrance;
};

UCLASS()
class ASFVLabHUD : public ASFVProductionHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
};

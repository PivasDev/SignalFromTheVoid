#pragma once

#include "CoreMinimal.h"
#include "Production/SFVProductionMode.h"
#include "Production/UI/SFVProductionHUD.h"
#include "SFVLabMode.generated.h"

class APlayerStart;
class UMaterialInterface;
class UStaticMesh;

UCLASS()
class ASFVLabMode : public ASFVProductionMode
{
    GENERATED_BODY()

public:
    ASFVLabMode();
    virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

private:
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

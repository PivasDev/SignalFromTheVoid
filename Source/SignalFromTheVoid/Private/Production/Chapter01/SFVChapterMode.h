#pragma once

#include "CoreMinimal.h"
#include "Production/Chapter01/SFVChapterLine.h"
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
class USFVUsePoint;

namespace SFVChapter
{
    inline const FName Lift(TEXT("Ch01.Lift.Doors"));
    inline const FName Intercom(TEXT("Ch01.Lift.Intercom"));
    inline const FName Card(TEXT("Ch01.Reception.CardReader"));
    inline const FName Latch(TEXT("Ch01.Reception.Latch"));
    inline const FName Dock(TEXT("Ch01.Security.Dock"));
    inline const FName ReturnBox(TEXT("Ch01.Security.ReturnBox"));
    inline const FName Lamp(TEXT("Ch01.Security.Lamp"));
    inline const FName CCTV(TEXT("Ch01.Security.CCTV"));
    inline const FName Transit(TEXT("Ch01.Transit.Gate"));
    inline const FName Speaker(TEXT("Ch01.Transit.Speaker"));
    inline const FName Feeder(TEXT("Ch01.Power.Feeder"));
    inline const FName Reader(TEXT("Ch01.Comms.Reader"));
    inline const FName Loop(TEXT("Ch01.Comms.Return"));
    inline const FName Duplicate(TEXT("Ch01.Security.Duplicate"));
    inline const FName Staff(TEXT("Ch01.Staff.Operator"));
    inline const FName Socket(TEXT("Ch01.Comms.Socket"));
    inline const FName Gate(TEXT("Ch01.Housing.Gate"));
    inline const FName Exit(TEXT("Ch01.Housing.Exit"));
}

// An isolated, generated Entry fixture. Never use as the mode of the authored L_Descent map.
UCLASS()
class ASFVChapterMode : public ASFVProductionMode
{
    GENERATED_BODY()

public:
    ASFVChapterMode();
    virtual void StartPlay() override;
    virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
    virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
    virtual uint32 CheckpointSchema() const override { return 2; }
    virtual bool ValidateCheckpoint(const USFVRunSave& Save) const override;

    ASFVControl* FindControl(FName Id) const;
    FText Objective() const;
    bool IsFinished() const { return bFinished; }
    bool IsAnswering() const;

    UPROPERTY(Transient)
    TObjectPtr<ASFVDoor> Corridor;

    UPROPERTY(Transient)
    TObjectPtr<ASFVPowerPanel> Panel;

    UPROPERTY(Transient)
    TObjectPtr<ASFVDoor> Bypass;

    UPROPERTY(Transient)
    TObjectPtr<ASFVChapterLine> Line;

private:
    void RestartFromLift();
    bool bFinished = false;
    double AnswerUntil = 0.;

    UFUNCTION()
    void OnCall(USFVUsePoint* Point, APlayerController* User);

    UPROPERTY(Transient)
    TObjectPtr<UStaticMeshComponent> Seal;

    UPROPERTY(Transient)
    TObjectPtr<UStaticMeshComponent> SecondCard;

    // Lit marks under the numbers of lines 10 and 17 on the selector.
    UPROPERTY(Transient)
    TObjectPtr<UStaticMeshComponent> DeskMark;

    UPROPERTY(Transient)
    TObjectPtr<UStaticMeshComponent> SpeakerMark;

    void RefreshLine();
    UFUNCTION()
    void OnLine(ESFVLinePhase Phase, ESFVLineRoute Route, ESFVLineResult Result, bool bRestoring);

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

private:
    void DrawDocuments(float Scale, int32 Serial, bool bReport, bool bSigned);
};

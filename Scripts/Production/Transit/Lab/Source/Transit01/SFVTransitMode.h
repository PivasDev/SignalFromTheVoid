#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Character.h"
#include "SFVTransitMode.generated.h"

UCLASS()
class ASFVTransitMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ASFVTransitMode();
};

UCLASS()
class ASFVTransitWalker : public ACharacter
{
    GENERATED_BODY()
public:
    ASFVTransitWalker();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

    UPROPERTY() TObjectPtr<class UCameraComponent> Eye;
    UPROPERTY() TObjectPtr<class UCanvasRenderTarget2D> Letters;
    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> Print;
    UPROPERTY() TObjectPtr<class UMaterialInterface> White;
    UPROPERTY() TObjectPtr<class UMaterialInterface> Off;
    UPROPERTY() TObjectPtr<class UMaterialInterface> Red;
    UPROPERTY() TObjectPtr<class UMaterialInterface> Dim;
    UFUNCTION() void DrawSigns(class UCanvas* Canvas, int32 Width, int32 Height);

    void SetSupply(bool bNight);
    void Visit(int32 Index);
    void Look(FVector Position, FVector Target, bool bLow=false);
    void Hinge(float Degrees);
    void WalkTest();
    void Probe();
    void Capture();
    void Benchmark();
    bool bReserve=false;
    bool bRoute=false;
    bool bRun=false;
    bool bLong=false;
    bool bOpen=true;
    bool bDone=false;
    FString Mode;
    FString Samples;
    int32 Step=0;
    int32 LetterTick=0;
    int32 Count=0;
    int32 Checks=0;
    int32 Errors=0;
    float Opening=90;
    double Start=0;
    double Last=0;
    double PreviousSample=-1;
    double Phase=0;
    double VRAM=0;
    double Budget=0;
    double RSS=0;
    double Tex=0;
    double Nonstream=0;
    double Pool=0;
    double PeakRSS=0;
    double Required=0;
    double OverBudget=0;
};

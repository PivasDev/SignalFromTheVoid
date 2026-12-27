#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Character.h"
#include "GameFramework/HUD.h"
#include "SFVAction.h"
#include "SFVArrivalMode.generated.h"

UCLASS()
class ASFVArrivalMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ASFVArrivalMode();
};

UCLASS()
class ASFVArrivalHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
};

UCLASS()
class ASFVArrivalControls : public AActor, public ISFVAction
{
    GENERATED_BODY()
public:
    ASFVArrivalControls();
    virtual void BeginPlay() override;
    virtual bool IsActionAvailable(const USFVUsePoint* Point) const override;
    virtual FText ActionHint(const USFVUsePoint* Point) const override;
    virtual bool PerformAction(USFVUsePoint* Point, APlayerController* User) override;
    UPROPERTY() TObjectPtr<USFVUsePoint> Open;
    UPROPERTY() TObjectPtr<USFVUsePoint> Stop;
    UPROPERTY() TObjectPtr<USFVUsePoint> Radio;
    UPROPERTY() TObjectPtr<USFVUsePoint> Latch;
    UPROPERTY() TMap<FName,TObjectPtr<class AStaticMeshActor>> Parts;
    TMap<FName,FTransform> Rest;
    void Pose(float Fraction,float Slide);
    void Advance(float Dt);
    bool Occupied() const;
    bool bWantOpen=false, bStopped=false, bUnlocked=false;
    float Opening=0, Release=0, Button=0, Call=0;
};

UCLASS()
class ASFVArrivalWalker : public ACharacter
{
    GENERATED_BODY()
public:
    ASFVArrivalWalker();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    UPROPERTY() TObjectPtr<class UCameraComponent> Eye;
    UPROPERTY() TObjectPtr<class USpotLightComponent> Torch;
    UPROPERTY() TObjectPtr<class UCanvasRenderTarget2D> Letters;
    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> Print;
    UPROPERTY() TObjectPtr<ASFVArrivalControls> Machine;
    UPROPERTY() TMap<FName,TObjectPtr<class UMaterialInterface>> Lit;
    UFUNCTION() void DrawSigns(class UCanvas* Canvas,int32 Width,int32 Height);
    void SetSupply(int32 ModeId);
    void Visit(int32 Index);
    void Look(FVector Position,FVector Target,bool bLow=false);
    void WalkTest();
    void Capture();
    void Benchmark();
    int32 Power=-1;
    bool bReserve=false,bRoute=false,bRun=false,bLong=false,bDone=false;
    FString Mode,Samples;
    int32 Step=0,LetterTick=0,Count=0,Checks=0,Errors=0;
    double Start=0,Last=0,PreviousSample=-1,Phase=0;
    double VRAM=0,Budget=0,RSS=0,Tex=0,Nonstream=0,Pool=0,PeakRSS=0,Required=0,OverBudget=0;
};

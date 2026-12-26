#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Character.h"
#include "SFVPostMode.generated.h"

UCLASS()
class ASFVPostMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ASFVPostMode();
};

UCLASS()
class ASFVInspector : public ACharacter
{
    GENERATED_BODY()
public:
    ASFVInspector();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    UPROPERTY() TObjectPtr<class UCameraComponent> Eye;
    void Reserve(bool Enabled);
    void SetView(int32 Index);
    int32 Step = 0;
    int32 Count = 0;
    bool bAuto = false;
    bool bRun = false;
    bool bReserve = false;
    FString Samples;
    double Last = 0;
    double Start = 0;
    void Probe();
    void Route(APlayerController* PC);
    void TestControls(APlayerController* PC);
    void Inspect(APlayerController* PC);
    void Drive(float Forward, float Right);
    bool bRoute = false;
    bool bFilm = false;
    bool bKeys = false;
    bool bInspect = false;
    bool bTest = false;
    bool bLong = false;
    bool bSaved = false;
    int32 Checks = 0;
    int32 Blocked = 0;
};

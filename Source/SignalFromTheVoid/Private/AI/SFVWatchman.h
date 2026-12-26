#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SFVWatchman.generated.h"

class USFVEnemyComponent;
class USFVCheckpointPart;
class USFVUsePoint;
class USFVReceiverComponent;

UCLASS()
class ASFVWatchman : public AActor
{
    GENERATED_BODY()
public:
    ASFVWatchman();
    virtual void BeginPlay() override;
    virtual void Tick(float Delta) override;
    static ASFVWatchman* Find(UWorld* World);
    static bool CanTransmit(APlayerController* User);
    float LureCooldown() const { return Cooldown; }
    FText Objective() const;
    FText Threat() const;

private:
    UFUNCTION()
    void Switch(USFVUsePoint* Point, APlayerController* User);
    void Sound(int32 Index, FVector At);
    bool Clear(FVector To) const;
    int32 Power() const;
    UPROPERTY()
    TObjectPtr<USFVEnemyComponent> Brain;
    UPROPERTY()
    TObjectPtr<USFVCheckpointPart> Circuit;
    UPROPERTY()
    TArray<TObjectPtr<USFVUsePoint>> Panels;
    UPROPERTY()
    TArray<TObjectPtr<UStaticMeshComponent>> Parts;
    UPROPERTY()
    TArray<TObjectPtr<class USoundBase>> Effects;
    float Cooldown=0.f, Breath=0.f, Gait=0.f, Grace=0.f;
    bool bChasing=false;
    int32 Patrol=0;
};

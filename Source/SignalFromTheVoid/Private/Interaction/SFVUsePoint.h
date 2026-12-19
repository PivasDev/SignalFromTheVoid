#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Subsystems/WorldSubsystem.h"
#include "SFVUsePoint.generated.h"

class USFVUsePoint;
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FSFVOnUsed, USFVUsePoint*, Point, APlayerController*, User);

// Place on the accessible surface. Local +X faces the player.
UCLASS(ClassGroup=(SFV), meta=(BlueprintSpawnableComponent))
class USFVUsePoint : public USceneComponent
{
    GENERATED_BODY()

public:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Interaction")
    FText Prompt;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Interaction", meta=(ClampMin="1"))
    float Reach = 185.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Interaction", meta=(ClampMin="0", ClampMax="1"))
    float MinCosine = .90f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Interaction")
    bool bTwoSided = false;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Interaction")
    bool bEnabled = true;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Interaction")
    bool bDimFlashlight = false;

    UPROPERTY(BlueprintAssignable, Category="Interaction")
    FSFVOnUsed OnUsed;

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
};

UCLASS()
class USFVInteractionSubsystem : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintPure, Category="SFV|Interaction")
    USFVUsePoint* Resolve(APlayerController* User) const;

    UFUNCTION(BlueprintCallable, Category="SFV|Interaction")
    bool Use(APlayerController* User);

private:
    friend class USFVUsePoint;
    TArray<TWeakObjectPtr<USFVUsePoint>> Points;
};

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Subsystems/WorldSubsystem.h"
#include "SFVEnemyComponent.generated.h"

UENUM(BlueprintType)
enum class ESFVIntent : uint8 { Duty, Investigate, Intercept, Search };

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FSFVOnDecision, ESFVIntent, Intent, FVector, Destination);
DECLARE_MULTICAST_DELEGATE_ThreeParams(FSFVNoise, FVector, float, const AActor*);

UCLASS()
class USFVNoiseSubsystem : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category="SFV|AI")
    void ReportNoise(FVector Location, float Loudness, AActor* Source);
    FSFVNoise OnNoise;
};

// Attach to an NPC. Only observed violations enable pursuit. Noise is a clue, not proof.
UCLASS(ClassGroup=(SFV), meta=(BlueprintSpawnableComponent))
class USFVEnemyComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    USFVEnemyComponent();
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Senses", meta=(ClampMin="0"))
    float SightRange = 1400.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Senses", meta=(ClampMin="0", ClampMax="180"))
    float HalfAngle = 55.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Senses", meta=(ClampMin="0"))
    float HearingRange = 900.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Senses", meta=(ClampMin="0"))
    float MemorySeconds = 6.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rules")
    bool bViolation = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rules")
    bool bNavigate = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Rules", meta=(ClampMin="1"))
    float AcceptanceRadius = 70.f;
    UPROPERTY(BlueprintReadOnly, Category="Rules")
    ESFVIntent Intent = ESFVIntent::Duty;
    UPROPERTY(BlueprintReadOnly, Category="Rules")
    FVector Destination = FVector::ZeroVector;
    UPROPERTY(BlueprintAssignable, Category="Rules")
    FSFVOnDecision OnDecision;

    void Evaluate(const AActor* Subject, float Delta);
    virtual void TickComponent(float Delta, ELevelTick TickType, FActorComponentTickFunction* TickFunction) override;
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
    void Hear(FVector Location, float Loudness, const AActor* Source);
    void Decide(ESFVIntent Next, FVector Goal);
    bool Sees(const AActor* Subject) const;
    float Memory = 0.f;
    FVector Home = FVector::ZeroVector;
};

#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Subsystems/WorldSubsystem.h"
#include "SFVSignalField.generated.h"

// A value snapshot. It remains meaningful after its emitter has unloaded.
USTRUCT(BlueprintType)
struct FSFVSignalReading
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category="Signal")
    FName SourceId;
    UPROPERTY(BlueprintReadOnly, Category="Signal")
    FName Payload;
    UPROPERTY(BlueprintReadOnly, Category="Signal")
    int32 Frequency = 0;
    UPROPERTY(BlueprintReadOnly, Category="Signal")
    float Strength = 0.f;
    UPROPERTY(BlueprintReadOnly, Category="Signal")
    float Bearing = 0.f;
};

UCLASS(ClassGroup=(SFV), meta=(BlueprintSpawnableComponent))
class USFVSignalEmitter : public USceneComponent
{
    GENERATED_BODY()

public:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Signal")
    FName SourceId;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Signal")
    FName Payload;
    // Tenths of a MHz. No floating point equality on the dial.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Signal", meta=(ClampMin="1"))
    int32 Frequency = 840;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Signal", meta=(ClampMin="1"))
    float Range = 4000.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Signal", meta=(ClampMin="0"))
    float Power = 1.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Signal")
    bool bTransmitting = true;

protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
};

UCLASS()
class USFVSignalField : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintPure, Category="SFV|Signal")
    FSFVSignalReading Scan(FVector Listener, float ListenerYaw, int32 Frequency) const;

private:
    friend class USFVSignalEmitter;
    TArray<TWeakObjectPtr<USFVSignalEmitter>> Emitters;
};

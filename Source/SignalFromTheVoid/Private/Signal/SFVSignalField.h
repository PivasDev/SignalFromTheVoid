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
    // Archived receiver: tenths of a MHz. D-17: fictional channel 1..99.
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

    // D-17 only. Rank up to eight strongest in-range sources again after Visibility
    // attenuation. Give each source a unique ID and place it outside its housing.
    FSFVSignalReading ScanLocal(FVector Listener, float ListenerYaw, int32 Frequency,
        const AActor* ListenerActor = nullptr) const;

private:
    friend class USFVSignalEmitter;
    TArray<TWeakObjectPtr<USFVSignalEmitter>> Emitters;
};

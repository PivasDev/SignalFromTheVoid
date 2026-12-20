#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "SFVAudioSubsystem.generated.h"

class USoundBase;
class USoundAttenuation;

USTRUCT(BlueprintType)
struct FSFVSoundEvent
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio")
    FName Key;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio")
    TObjectPtr<USoundBase> Clip = nullptr;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio")
    bool bPersonal = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio")
    TObjectPtr<USoundAttenuation> Attenuation = nullptr;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio", meta=(ClampMin="0"))
    float Gain = 1.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio", meta=(ClampMin="0"))
    float Cooldown = 0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio", meta=(ClampMin="0"))
    float NoiseLevel = 0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio")
    FText Caption;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio", meta=(ClampMin="0"))
    float CaptionRange = 1400.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Audio", meta=(ClampMin="0"))
    float CaptionSeconds = 1.8f;
};

UCLASS()
class USFVAudioSubsystem : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    // Accepted logical events are independent of device availability and player volume.
    UFUNCTION(BlueprintCallable, Category="SFV|Audio")
    bool Emit(const FSFVSoundEvent& Event, FVector Location, AActor* Source);
    UFUNCTION(BlueprintPure, Category="SFV|Audio")
    FText CurrentCaption() const;

private:
    TMap<FName, double> NextAllowed;
    FText Caption;
    double CaptionUntil = 0.;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> DefaultFalloff;
};

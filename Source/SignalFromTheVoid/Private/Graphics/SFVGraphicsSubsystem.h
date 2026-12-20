#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Scalability.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SFVGraphicsSubsystem.generated.h"

UENUM(BlueprintType)
enum class ESFVGraphicsPreset : uint8 { Economy, Balanced, High };

USTRUCT(BlueprintType)
struct FSFVGraphicsProfile
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="50", ClampMax="100"))
    float ResolutionPercent = 100.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="0", ClampMax="3"))
    int32 Shadows = 1;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="0", ClampMax="3"))
    int32 Textures = 1;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="0", ClampMax="3"))
    int32 Reflections = 1;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="0", ClampMax="3"))
    int32 Effects = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="0", ClampMax="3"))
    int32 PostProcess = 2;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="0", ClampMax="3"))
    int32 AntiAliasing = 2;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Graphics", meta=(ClampMin="0", ClampMax="3"))
    int32 ViewDistance = 1;
};

UCLASS()
class USFVGraphicsSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintPure, Category="SFV|Graphics")
    static FSFVGraphicsProfile Preset(ESFVGraphicsPreset Name);
    UFUNCTION(BlueprintCallable, Category="SFV|Graphics")
    bool Preview(FSFVGraphicsProfile Profile, float Seconds = 15.f);
    UFUNCTION(BlueprintCallable, Category="SFV|Graphics")
    void Confirm();
    UFUNCTION(BlueprintCallable, Category="SFV|Graphics")
    void Revert();
    UFUNCTION(BlueprintPure, Category="SFV|Graphics")
    bool IsPreviewing() const { return Original.IsSet(); }

    virtual void Deinitialize() override;

private:
    TOptional<Scalability::FQualityLevels> Original;
    FTSTicker::FDelegateHandle Timeout;
    bool Expire(float Delta);
};

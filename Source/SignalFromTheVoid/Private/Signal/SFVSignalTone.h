#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "SFVSignalTone.generated.h"

class UWorld;

UCLASS(Transient)
class USFVSignalTone : public UObject
{
    GENERATED_BODY()

public:
    void Play(UWorld* World, bool bLongPulse);

private:
    TArray<int16> ShortPulse;
    TArray<int16> LongPulse;
};

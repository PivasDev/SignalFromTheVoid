#pragma once

#include "CoreMinimal.h"
#include "SFVDecoderSample.generated.h"

UENUM(BlueprintType)
enum class ESFVDecoderMode : uint8
{
    Scan, Trace, Line
};

UENUM(BlueprintType)
enum class ESFVDecoderPose : uint8
{
    Off, Lowered, Raised
};

// Observable cues only. A matching sequence is not a verdict about the speaker.
UENUM(BlueprintType, meta=(Bitflags, UseEnumValuesAsMaskValuesInEditor="true"))
enum class ESFVDecoderCue : uint8
{
    None = 0 UMETA(Hidden),
    FanBeat = 1,
    RelayClick = 2,
    CarrierGap = 4
};
ENUM_CLASS_FLAGS(ESFVDecoderCue)

// Each display gets its own value. There is deliberately no reference to a sound or an actor.
USTRUCT(BlueprintType)
struct FSFVDecoderSample
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category="SFV|Decoder")
    FName SourceId;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category="SFV|Decoder", meta=(ClampMin="1", ClampMax="99"))
    int32 Channel = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category="SFV|Decoder")
    FName SequenceId;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category="SFV|Decoder", meta=(ClampMin="0", Units="ms"))
    int32 SessionTimeMs = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category="SFV|Decoder",
        meta=(Bitmask, BitmaskEnum="/Script/SignalFromTheVoid.ESFVDecoderCue"))
    int32 ObservedFlags = 0;

    // Onsets relative to clip start. Preserve pauses and the order heard, including in silent play.
    UPROPERTY(EditAnywhere, BlueprintReadWrite, SaveGame, Category="SFV|Decoder")
    TArray<int32> PulseOffsetsMs;

    bool IsValid() const
    {
        constexpr int32 Known = int32(ESFVDecoderCue::FanBeat | ESFVDecoderCue::RelayClick | ESFVDecoderCue::CarrierGap);
        if (SourceId.IsNone() || SequenceId.IsNone() || Channel < 1 || Channel > 99
            || SessionTimeMs < 0 || (ObservedFlags & ~Known) != 0 || PulseOffsetsMs.IsEmpty())
            return false;
        int32 Last = -1;
        for (const int32 Offset : PulseOffsetsMs)
        {
            if (Offset <= Last) return false;
            Last = Offset;
        }
        return true;
    }
};

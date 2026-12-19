#pragma once

#include "CoreMinimal.h"

enum class ESFVPost : uint8 { None, Intake, Archive };
enum class ESFVRhythm : uint8 { Silence, ShortShortLong, LongShortShort };
enum class ESFVPhase : uint8 { Seal, Record, Transmit, Pending, Compare, Silence, Complete };
enum class ESFVAction : uint8 { None, Seal, Record, Transmit, Submit };

// One local visit to R-17. All times are in game seconds, tuning in tenths of MHz.
struct FSFVRelaySession
{
    static constexpr int32 MinFrequency = 838;
    static constexpr int32 MaxFrequency = 846;
    static constexpr int32 IntakeFrequency = 840;
    static constexpr int32 ArchiveFrequency = 844;
    static constexpr int32 IdleFrequency = (IntakeFrequency + ArchiveFrequency) / 2;
    static constexpr float ShiftDelay = 1.5f;
    static constexpr float SilenceWindow = 8.f;

    ESFVPhase GetPhase() const { return Phase; }
    bool IsOn() const { return bOn; }
    int32 GetFrequency() const { return Frequency; }
    ESFVPost GetSource() const;
    ESFVRhythm Live() const;
    ESFVRhythm Recorded() const { return Sample; }
    ESFVRhythm Seal() const { return Imprint; }
    ESFVRhythm Lever() const { return Position; }
    float Remaining() const { return Countdown; }
    bool TimedOut() const { return bTimedOut; }

    void Toggle() { bOn = !bOn; Received = ESFVPost::None; }
    void Receive(ESFVPost Post) { Received = Post; }
    void Tune(int32 Step);
    ESFVAction ActionAt(ESFVPost Focus) const;
    bool Perform(ESFVPost Focus, bool bRecordKey);
    void Advance(float Delta, bool bMayShift, bool bLightOn);

private:
    ESFVPost Received = ESFVPost::None;
    ESFVPhase Phase = ESFVPhase::Seal;
    ESFVRhythm Position = ESFVRhythm::ShortShortLong;
    ESFVRhythm Imprint = ESFVRhythm::Silence;
    ESFVRhythm Sample = ESFVRhythm::Silence;
    int32 Frequency = IdleFrequency;
    float Unseen = 0.f;
    float Countdown = 0.f;
    bool bOn = false;
    bool bTimedOut = false;
};

#include "SFVRelaySession.h"

ESFVPost FSFVRelaySession::GetSource() const
{
    if (bOn && Received == ESFVPost::Intake && Frequency == IntakeFrequency) return Received;
    if (bOn && Received == ESFVPost::Archive && Frequency == ArchiveFrequency) return Received;
    return ESFVPost::None;
}

ESFVRhythm FSFVRelaySession::Live() const
{
    // The local transmitter keeps reporting the last signed state. The archive leads reality.
    switch (GetSource())
    {
    case ESFVPost::Intake: return Sample == ESFVRhythm::Silence ? Position : Sample;
    case ESFVPost::Archive: return ESFVRhythm::LongShortShort;
    default: return ESFVRhythm::Silence;
    }
}

void FSFVRelaySession::Tune(int32 Step)
{
    if (bOn)
    {
        Received = ESFVPost::None;
        Frequency = FMath::Clamp(Frequency + FMath::Clamp(Step, -1, 1), MinFrequency, MaxFrequency);
    }
}

ESFVAction FSFVRelaySession::ActionAt(ESFVPost Focus) const
{
    if (Focus == ESFVPost::Intake)
    {
        if (Phase == ESFVPhase::Seal) return ESFVAction::Seal;
        if (Phase == ESFVPhase::Record && GetSource() == Focus) return ESFVAction::Record;
        if (Phase == ESFVPhase::Compare && Countdown <= 0.f && GetSource() != ESFVPost::None)
            return ESFVAction::Submit;
    }
    if (Phase == ESFVPhase::Transmit && Focus == ESFVPost::Archive && GetSource() == Focus)
        return ESFVAction::Transmit;
    return ESFVAction::None;
}

bool FSFVRelaySession::Perform(ESFVPost Focus, bool bRecordKey)
{
    const ESFVAction Action = ActionAt(Focus);
    if (bRecordKey != (Action == ESFVAction::Record)) return false;
    switch (Action)
    {
    case ESFVAction::Seal:
        Imprint = Position;
        Phase = ESFVPhase::Record;
        break;
    case ESFVAction::Record:
        Sample = Live();
        Phase = ESFVPhase::Transmit;
        break;
    case ESFVAction::Transmit:
        if (Sample != Imprint || Sample == ESFVRhythm::Silence) return false;
        // Release the uplink. Confirming a report requires an explicit choice of carrier.
        Frequency = IdleFrequency;
        Received = ESFVPost::None;
        Phase = ESFVPhase::Pending;
        break;
    case ESFVAction::Submit:
        bTimedOut = false;
        if (Live() == Position)
        {
            Phase = ESFVPhase::Silence;
            Countdown = SilenceWindow;
        }
        else
        {
            Countdown = 3.f;
        }
        break;
    default:
        return false;
    }
    return true;
}

bool FSFVRelaySession::RestoreStable(int32 PhaseCode, int32 Dial, int32 Power)
{
    if (PhaseCode < 0 || PhaseCode > int32(ESFVPhase::Complete) ||
        Dial < MinFrequency || Dial > MaxFrequency || (Power != 0 && Power != 1)) return false;
    const ESFVPhase Saved = ESFVPhase(PhaseCode);
    if (Saved == ESFVPhase::Pending || Saved == ESFVPhase::Silence) return false;
    *this = FSFVRelaySession{};
    Phase = Saved;
    Frequency = Dial;
    bOn = Power == 1;
    // Schema 1 has a single, immutable trace. Derive the physical state without replaying events.
    if (Saved != ESFVPhase::Seal) Imprint = ESFVRhythm::ShortShortLong;
    if (Saved != ESFVPhase::Seal && Saved != ESFVPhase::Record) Sample = Imprint;
    if (Saved == ESFVPhase::Compare || Saved == ESFVPhase::Complete)
        Position = ESFVRhythm::LongShortShort;
    return true;
}

bool FSFVRelaySession::TryShift()
{
    if (Phase != ESFVPhase::Pending) return false;
    Position = ESFVRhythm::LongShortShort;
    Phase = ESFVPhase::Compare;
    return true;
}

void FSFVRelaySession::Advance(float Delta, bool bLightOn)
{
    if (Phase == ESFVPhase::Silence)
    {
        Countdown -= Delta;
        if (Countdown <= 0.f)
        {
            Phase = ESFVPhase::Compare;
            bTimedOut = true;
            Countdown = 3.f;
        }
        else if (!bOn && !bLightOn)
        {
            Phase = ESFVPhase::Complete;
            Countdown = 0.f;
        }
    }
    else if (Phase == ESFVPhase::Compare)
    {
        Countdown = FMath::Max(0.f, Countdown - Delta);
    }
}

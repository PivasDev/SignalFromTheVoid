#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Signal/SFVRelaySession.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVRelaySessionTest, "SFV.Prototype.Session",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVRelaySessionTest::RunTest(const FString& Parameters)
{
    FSFVRelaySession Session;
    constexpr auto Intake = ESFVPost::Intake;
    constexpr auto Archive = ESFVPost::Archive;
    const auto TuneTo = [&Session](int32 Frequency)
    {
        const int32 Steps = Frequency - Session.GetFrequency();
        for (int32 Index = 0; Index < FMath::Abs(Steps); ++Index)
            Session.Tune(FMath::Sign(Steps));
        if (Frequency == FSFVRelaySession::IntakeFrequency) Session.Receive(ESFVPost::Intake);
        if (Frequency == FSFVRelaySession::ArchiveFrequency) Session.Receive(ESFVPost::Archive);
    };
    const auto LookAway = [&Session](int32 Frames)
    {
        for (int32 Index = 0; Index < Frames; ++Index)
            Session.Advance(.125f, true, true);
    };

    const int32 Start = Session.GetFrequency();
    Session.Tune(1);
    TestEqual(TEXT("Closed receiver ignores tuning"), Session.GetFrequency(), Start);
    Session.Toggle();
    TuneTo(FSFVRelaySession::MaxFrequency + 1);
    TestEqual(TEXT("Upper stop"), Session.GetFrequency(), FSFVRelaySession::MaxFrequency);
    TuneTo(FSFVRelaySession::MinFrequency - 1);
    TestEqual(TEXT("Lower stop"), Session.GetFrequency(), FSFVRelaySession::MinFrequency);
    TestTrue(TEXT("No carrier between stations"), Session.Live() == ESFVRhythm::Silence);
    TestFalse(TEXT("No remote seal"), Session.Perform(ESFVPost::None, false));
    TestFalse(TEXT("Wrong terminal"), Session.Perform(Archive, false));
    TestTrue(TEXT("Seal applied"), Session.Perform(Intake, false));
    TestFalse(TEXT("Only one seal"), Session.Perform(Intake, false));
    TestFalse(TEXT("Cannot record silence"), Session.Perform(Intake, true));

    TuneTo(FSFVRelaySession::IntakeFrequency);
    TestFalse(TEXT("Use cannot record"), Session.Perform(Intake, false));
    TestTrue(TEXT("Record local signal"), Session.Perform(Intake, true));
    TestFalse(TEXT("Cannot overwrite evidence"), Session.Perform(Intake, true));
    TestFalse(TEXT("Wrong carrier for archive"), Session.Perform(Archive, false));
    const ESFVRhythm Original = Session.Recorded();
    TuneTo(FSFVRelaySession::ArchiveFrequency);
    const ESFVRhythm Prediction = Session.Live();
    LookAway(16);
    TestTrue(TEXT("No change before transmission"), Original != Prediction && Session.Lever() == Original);
    TestTrue(TEXT("Transmit once"), Session.Perform(Archive, false));
    TestFalse(TEXT("Cannot rearm"), Session.Perform(Archive, false));

    LookAway(10);
    Session.Advance(.125f, false, true);
    LookAway(10);
    TestTrue(TEXT("A glance resets elapsed time"), Session.Lever() == Original);
    Session.Advance(2.f, true, true);
    TestTrue(TEXT("A hitch cannot skip the interval"), Session.Lever() == Original);
    LookAway(1);
    TestTrue(TEXT("Continuous absence changes lever at 1.5 s"), Session.Lever() == Prediction);
    LookAway(16);
    TestTrue(TEXT("Single shift, evidence unchanged"), Session.Lever() == Prediction
        && Session.Seal() == Original && Session.Recorded() == Original);
    TestFalse(TEXT("Uplink cannot auto-submit a report"), Session.Perform(Intake, false));

    TuneTo(FSFVRelaySession::IntakeFrequency);
    TestTrue(TEXT("Intake still broadcasts old state"), Session.Live() == Original);
    TestTrue(TEXT("Submit stale evidence"), Session.Perform(Intake, false));
    TuneTo(FSFVRelaySession::ArchiveFrequency);
    TestFalse(TEXT("Retry locked after mismatch"), Session.Perform(Intake, false));
    Session.Advance(3.f, false, true);
    TestTrue(TEXT("Submit matching carrier"), Session.Perform(Intake, false));
    Session.Advance(.125f, false, false);
    TestTrue(TEXT("Light off alone is insufficient"), Session.GetPhase() == ESFVPhase::Silence);
    Session.Toggle();
    Session.Advance(.125f, false, true);
    TestTrue(TEXT("Receiver off alone is insufficient"), Session.GetPhase() == ESFVPhase::Silence);
    Session.Advance(FSFVRelaySession::SilenceWindow - .25f, false, true);
    TestTrue(TEXT("Deadline returns to comparison"), Session.TimedOut() && Session.GetPhase() == ESFVPhase::Compare);
    Session.Toggle();
    Session.Receive(ESFVPost::Archive);
    TestFalse(TEXT("Retry locked after timeout"), Session.Perform(Intake, false));
    Session.Advance(3.f, false, true);
    TestTrue(TEXT("Retry without replacing seal"), Session.Perform(Intake, false) && !Session.TimedOut());
    Session.Toggle();
    Session.Advance(.125f, false, false);
    TestTrue(TEXT("Both off finish the episode"), Session.GetPhase() == ESFVPhase::Complete);
    TestFalse(TEXT("Completion cannot restart the episode"), Session.Perform(Intake, false));
    return true;
}

#endif

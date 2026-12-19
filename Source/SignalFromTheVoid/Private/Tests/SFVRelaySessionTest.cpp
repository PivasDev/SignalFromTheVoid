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
    TestFalse(TEXT("Inactive gate"), Session.TryShift());
    TestTrue(TEXT("No change before transmission"), Original != Prediction && Session.Lever() == Original);
    TestTrue(TEXT("Transmit once"), Session.Perform(Archive, false));
    TestFalse(TEXT("Cannot rearm"), Session.Perform(Archive, false));

    TestTrue(TEXT("Observation gate releases pending shift"), Session.TryShift());
    TestFalse(TEXT("Cannot change a second time"), Session.TryShift());
    TestTrue(TEXT("Single shift, evidence unchanged"), Session.Lever() == Prediction
        && Session.Seal() == Original && Session.Recorded() == Original);
    TestFalse(TEXT("Uplink cannot auto-submit a report"), Session.Perform(Intake, false));

    TuneTo(FSFVRelaySession::IntakeFrequency);
    TestTrue(TEXT("Intake still broadcasts old state"), Session.Live() == Original);
    TestTrue(TEXT("Submit stale evidence"), Session.Perform(Intake, false));
    TuneTo(FSFVRelaySession::ArchiveFrequency);
    TestFalse(TEXT("Retry locked after mismatch"), Session.Perform(Intake, false));
    Session.Advance(3.f, true);
    TestTrue(TEXT("Submit matching carrier"), Session.Perform(Intake, false));
    Session.Advance(.125f, false);
    TestTrue(TEXT("Light off alone is insufficient"), Session.GetPhase() == ESFVPhase::Silence);
    Session.Toggle();
    Session.Advance(.125f, true);
    TestTrue(TEXT("Receiver off alone is insufficient"), Session.GetPhase() == ESFVPhase::Silence);
    Session.Advance(FSFVRelaySession::SilenceWindow - .25f, true);
    TestTrue(TEXT("Deadline returns to comparison"), Session.TimedOut() && Session.GetPhase() == ESFVPhase::Compare);
    Session.Toggle();
    Session.Receive(ESFVPost::Archive);
    TestFalse(TEXT("Retry locked after timeout"), Session.Perform(Intake, false));
    Session.Advance(3.f, true);
    TestTrue(TEXT("Retry without replacing seal"), Session.Perform(Intake, false) && !Session.TimedOut());
    Session.Toggle();
    Session.Advance(.125f, false);
    TestTrue(TEXT("Both off finish the episode"), Session.GetPhase() == ESFVPhase::Complete);
    TestFalse(TEXT("Completion cannot restart the episode"), Session.Perform(Intake, false));
    return true;
}

#endif

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "Misc/ScopeExit.h"
#include "Production/Decoder/SFVDecoderSample.h"
#include "Production/Tests/SFVLabTestWorld.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "Serialization/ObjectAndNameAsStringProxyArchive.h"
#include "Signal/SFVSignalField.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVDecoderContractTest, "SFV.Production.DecoderContract",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSFVDecoderContractTest::RunTest(const FString& Parameters)
{
    return SFVLabTest::QueueContract(*this, [this](UWorld* World)
    {
        // Two physical sources in empty space outside the lab. Only the test treats these integers
        // as fictional channels. The archived receiver and its actual frequency scale stay untouched.
        auto* Field = World->GetSubsystem<USFVSignalField>();
        auto* Rig = World->SpawnActor<AActor>();
        if (!TestNotNull(TEXT("Test rig"), Rig)) return;
        ON_SCOPE_EXIT { if (IsValid(Rig)) Rig->Destroy(); };
        if (!TestNotNull(TEXT("Signal geometry"), Field)) return;
        const FVector Eye(0, 3000, 160);
        const auto Source = [Rig, Eye](FName Id, FVector Offset)
        {
            auto* Emitter = NewObject<USFVSignalEmitter>(Rig);
            Emitter->SetWorldLocation(Eye + Offset);
            Emitter->SourceId = Id;
            Emitter->Payload = TEXT("Test.Dispatch.214");
            Emitter->Range = 400.f;
            Emitter->Frequency = 17;
            Emitter->RegisterComponent();
            return Emitter;
        };
        auto* Relay = Source(TEXT("Test.Relay"), FVector(0, 100, 0));
        auto* Call = Source(TEXT("Test.Call"), FVector(100, 0, 0));
        const auto First = Field->Scan(Eye, 0.f, 17);
        TestTrue(TEXT("Equal gain resolves by source ID even in reverse registration order"),
            First.SourceId == Call->SourceId && First.Strength == .75f && First.Bearing == 0.f);
        TestTrue(TEXT("Approaching the other source changes the leader"),
            Field->Scan(Eye + FVector(0, 70, 0), 0.f, 17).SourceId == Relay->SourceId);
        Relay->Frequency = 23;
        const auto Second = Field->Scan(Eye, 0.f, 23);
        TestTrue(TEXT("Fictional channels and relative bearing"),
            Second.SourceId == Relay->SourceId && Second.Bearing == 90.f
            && Field->Scan(Eye, 90.f, 23).Bearing == 0.f && Field->Scan(Eye, 90.f, 17).Bearing == -90.f);
        TestTrue(TEXT("Empty channel and exact range boundary give no source"),
            Field->Scan(Eye, 0.f, 22).SourceId.IsNone()
            && Field->Scan(Eye - FVector(300, 0, 0), 0.f, 17).SourceId.IsNone());
        Call->bTransmitting = false;
        TestTrue(TEXT("Switching off one source leaves the other live"),
            Field->Scan(Eye, 0.f, 17).SourceId.IsNone() && Field->Scan(Eye, 0.f, 23).SourceId == Second.SourceId);
        Call->bTransmitting = true;

        // Establish a real obstruction for G07. The legacy field supplies geometric gain only.
        auto* Wall = NewObject<UBoxComponent>(Rig);
        Wall->InitBoxExtent(FVector(4, 25, 100));
        Wall->SetWorldLocation(Eye + FVector(50, 0, 0));
        Wall->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Wall->SetCollisionResponseToAllChannels(ECR_Ignore);
        Wall->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
        Wall->RegisterComponent();
        FHitResult Hit;
        TestTrue(TEXT("Only the forward ray meets the test wall"),
            World->LineTraceSingleByChannel(Hit, Eye, Call->GetComponentLocation(), ECC_Visibility)
            && Hit.GetComponent() == Wall
            && !World->LineTraceTestByChannel(Eye, Relay->GetComponentLocation(), ECC_Visibility));
        Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        TestFalse(TEXT("Removing the wall clears the same ray"),
            World->LineTraceTestByChannel(Eye, Call->GetComponentLocation(), ECC_Visibility));
        Rig->Destroy();
        TestTrue(TEXT("EndPlay removes both entries"),
            Field->Scan(Eye, 0.f, 17).SourceId.IsNone() && Field->Scan(Eye, 0.f, 23).SourceId.IsNone());

        // TRACE mock: equal rhythm and cue marks can occur on different lines and at different times.
        FSFVDecoderSample Recorded;
        Recorded.SourceId = First.SourceId;
        Recorded.Channel = First.Frequency;
        Recorded.SequenceId = First.Payload;
        Recorded.SessionTimeMs = 12000;
        Recorded.ObservedFlags = int32(ESFVDecoderCue::FanBeat | ESFVDecoderCue::RelayClick | ESFVDecoderCue::CarrierGap);
        Recorded.PulseOffsetsMs = {0, 240, 480, 1280, 1520};
        FSFVDecoderSample Current = Recorded;
        Current.SourceId = Second.SourceId;
        Current.Channel = Second.Frequency;
        Current.SequenceId = Second.Payload;
        Current.SessionTimeMs += 40000;
        TestTrue(TEXT("Two silent displays share rhythm but identify different captures"),
            Recorded.IsValid() && Current.IsValid() && Recorded.SourceId != Current.SourceId
            && Recorded.Channel != Current.Channel && Current.SessionTimeMs - Recorded.SessionTimeMs == 40000
            && Recorded.SequenceId == Current.SequenceId && Recorded.PulseOffsetsMs == Current.PulseOffsetsMs);
        Current.PulseOffsetsMs[3] = 1000;
        TestTrue(TEXT("Live changes do not replace the first recording"),
            Current.IsValid() && Recorded.PulseOffsetsMs[3] == 1280);

        // Exercise tagged SaveGame fields without putting a new payload into the v1 Quick format.
        TArray<uint8> Bytes;
        FMemoryWriter Writer(Bytes, true);
        FObjectAndNameAsStringProxyArchive WriteArchive(Writer, false);
        WriteArchive.ArIsSaveGame = true;
        FSFVDecoderSample::StaticStruct()->SerializeItem(WriteArchive, &Recorded, nullptr);
        if (!TestTrue(TEXT("Sample serialized"), !WriteArchive.IsError() && !Bytes.IsEmpty())) return;
        FMemoryReader Reader(Bytes, true);
        FObjectAndNameAsStringProxyArchive ReadArchive(Reader, false);
        ReadArchive.ArIsSaveGame = true;
        FSFVDecoderSample Restored;
        FSFVDecoderSample::StaticStruct()->SerializeItem(ReadArchive, &Restored, nullptr);
        TestTrue(TEXT("Value round trip without a live source"),
            !ReadArchive.IsError() && Reader.AtEnd() && Restored.IsValid()
            && Restored.SourceId == Recorded.SourceId && Restored.Channel == Recorded.Channel
            && Restored.SequenceId == Recorded.SequenceId && Restored.SessionTimeMs == Recorded.SessionTimeMs
            && Restored.ObservedFlags == Recorded.ObservedFlags && Restored.PulseOffsetsMs == Recorded.PulseOffsetsMs);

        const auto Reject = [this, Recorded](const TCHAR* Label, auto Mutate)
        {
            auto Invalid = Recorded;
            Mutate(Invalid);
            TestFalse(Label, Invalid.IsValid());
        };
        Reject(TEXT("Missing source"), [](auto& S) { S.SourceId = NAME_None; });
        Reject(TEXT("Missing clip"), [](auto& S) { S.SequenceId = NAME_None; });
        Reject(TEXT("Unset channel"), [](auto& S) { S.Channel = 0; });
        Reject(TEXT("Channel outside dial"), [](auto& S) { S.Channel = 100; });
        Reject(TEXT("Unknown cue"), [](auto& S) { S.ObservedFlags |= 8; });
        Reject(TEXT("Negative time"), [](auto& S) { S.SessionTimeMs = -1; });
        Reject(TEXT("Missing rhythm"), [](auto& S) { S.PulseOffsetsMs.Reset(); });
        Reject(TEXT("Negative onset"), [](auto& S) { S.PulseOffsetsMs[0] = -1; });
        Reject(TEXT("Duplicate onset"), [](auto& S) { S.PulseOffsetsMs[1] = 0; });
        Reject(TEXT("Reversed rhythm"), [](auto& S) { S.PulseOffsetsMs[2] = 230; });
    });
}

#endif

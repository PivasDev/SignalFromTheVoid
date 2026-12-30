#pragma once

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Misc/AutomationTest.h"
#include "Misc/ScopeExit.h"
#include "Signal/SFVSignalField.h"

#include <limits>

namespace SFVChapterTest
{
    inline void CheckScan(FAutomationTestBase& Test, UWorld* World)
    {
        auto* Field = World ? World->GetSubsystem<USFVSignalField>() : nullptr;
        if (!Test.TestNotNull(TEXT("D-17 signal field"), Field)) return;
        auto* Rig = World->SpawnActor<AActor>();
        if (!Test.TestNotNull(TEXT("D-17 temporary rig"), Rig)) return;
        ON_SCOPE_EXIT { if (IsValid(Rig)) Rig->Destroy(); };

        const FVector Eye(0, 50000, 160);
        const auto Source = [Rig, Eye](FName Id, FVector Offset)
        {
            auto* Emitter = NewObject<USFVSignalEmitter>(Rig);
            Emitter->SetWorldLocation(Eye + Offset);
            Emitter->SourceId = Id;
            Emitter->Payload = TEXT("Test.Dispatch.214");
            Emitter->Frequency = 99;
            Emitter->Range = 400.f;
            Emitter->RegisterComponent();
            return Emitter;
        };
        const auto Read = [Field, Eye]() { return Field->ScanLocal(Eye, 0.f, 99); };
        auto* Relay = Source(TEXT("Test.Relay"), FVector(100, 0, 0));
        auto* Call = Source(TEXT("Test.Call"), FVector(0, 100, 0));
        const auto First = Read();
        Test.TestTrue(TEXT("D-17 equal gain uses ID, independent of registration order"),
            First.SourceId == Call->SourceId && First.Frequency == 99 && First.Payload == Call->Payload
            && First.Strength == .75f && First.Bearing == 90.f);
        Test.TestTrue(TEXT("D-17 turn, angle wrap and approach"),
            Field->ScanLocal(Eye, 90.f, 99).Bearing == 0.f
            && Field->ScanLocal(Eye, -180.f, 99).Bearing == -90.f
            && Field->ScanLocal(Eye + FVector(75, 0, 0), 0.f, 99).SourceId == Relay->SourceId);
        Call->Frequency = 1;
        Test.TestTrue(TEXT("D-17 channels are independent, exact range is silent"),
            Field->ScanLocal(Eye, 0.f, 1).SourceId == Call->SourceId && Read().SourceId == Relay->SourceId
            && Field->ScanLocal(Eye - FVector(300, 0, 0), 0.f, 99).SourceId.IsNone());
        Call->Frequency = 100;
        Test.TestTrue(TEXT("D-17 rejects channels outside the dial"),
            Field->ScanLocal(Eye, 0.f, 100).SourceId.IsNone() && Field->ScanLocal(Eye, 0.f, 0).SourceId.IsNone());

        auto* Wall = NewObject<UBoxComponent>(Rig);
        Wall->InitBoxExtent(FVector(4, 25, 100));
        Wall->SetWorldLocation(Eye + FVector(50, 0, 0));
        Wall->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Wall->SetCollisionResponseToAllChannels(ECR_Ignore);
        Wall->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
        Wall->RegisterComponent();
        const auto Behind = Read();
        Test.TestTrue(TEXT("D-17 wall attenuates, legacy geometry and ignored listener stay clear"),
            Behind.SourceId == Relay->SourceId && Behind.Strength == .1875f
            && Field->Scan(Eye, 0.f, 99).Strength == .75f && Field->ScanLocal(Eye, 0.f, 99, Rig).Strength == .75f);
        Call->Frequency = 99;
        Call->Power = .5f;
        Test.TestTrue(TEXT("D-17 weaker visible source beats stronger obstructed source"),
            Read().SourceId == Call->SourceId && Field->Scan(Eye, 0.f, 99).SourceId == Relay->SourceId);
        Call->Power = .25f;
        Test.TestTrue(TEXT("D-17 tie after attenuation still uses ID"), Read().SourceId == Call->SourceId);
        Call->bTransmitting = false;
        Test.TestTrue(TEXT("D-17 power off restores the other source"), Read().SourceId == Relay->SourceId);
        Relay->Range = std::numeric_limits<float>::infinity();
        Test.TestTrue(TEXT("D-17 rejects unbounded range"), Read().SourceId.IsNone());
        Relay->Range = 400.f;
        Relay->Power = std::numeric_limits<float>::quiet_NaN();
        Test.TestTrue(TEXT("D-17 rejects malformed power"), Read().SourceId.IsNone());
        Relay->Power = 1.f;
        Test.TestTrue(TEXT("D-17 rejects malformed yaw"),
            Field->ScanLocal(Eye, std::numeric_limits<float>::quiet_NaN(), 99).SourceId.IsNone());

        // Load stronger blocked sources last. The clear source must be tested at #8 and dropped at #9.
        Call->Power = .5f;
        Call->bTransmitting = true;
        for (int32 Index = 0; Index < 6; ++Index)
            Source(FName(*FString::Printf(TEXT("Test.Wall%d"), Index)), FVector(120, 0, 0));
        Test.TestTrue(TEXT("D-17 reaches the eighth candidate"), Read().SourceId == Call->SourceId);
        Source(TEXT("Test.Wall6"), FVector(120, 0, 0));
        Test.TestTrue(TEXT("D-17 bounds the shortlist independently of load order"), Read().SourceId == Relay->SourceId);
        Rig->Destroy();
        Test.TestTrue(TEXT("D-17 EndPlay clears live sources and preserves snapshots"),
            Read().SourceId.IsNone() && First.SourceId == TEXT("Test.Call") && First.Payload == TEXT("Test.Dispatch.214"));
    }
}

#endif
